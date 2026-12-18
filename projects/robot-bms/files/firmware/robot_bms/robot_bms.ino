// Robot BMS supervisor firmware - ATtiny1614 (megaTinyCore), talks to a TI BQ7692003 AFE over I2C.
//
// Board: Robot_BMS rev A (see ../../hardware). 3S Li-ion/LiPo, low-side back-to-back MOSFET protection.
// Status: AI-assisted design for a portfolio project. Written for megaTinyCore but not yet compiled for
//         the target or tested on hardware; the pure math in bms_math.h is unit-tested on a PC (../test).
//
// Pin map (ATtiny1614, SOIC-14)
//   PB0 SCL, PB1 SDA         -> BQ76920 I2C (10k pull-ups to REGOUT 3.3 V)
//   PA1 ALERT                -> BQ76920 ALERT (fault / CC-ready flag)
//   PA2 NTC_FET              -> 10k NTC on the MOSFET copper (10k pull-up)
//   PA3 BUZ                  -> 2N7002 gate, 12 V buzzer
//   PA4 LED_G, PA5 LED_R     -> status LEDs
//   PA6 AUX                  -> header pin 5; jumper to GND selects MATCH mode
//   PA7 VDIV                 -> pack voltage / 6 (100k / 20k) for an independent cross-check
//   PB2 TXD, PB3 RXD         -> telemetry UART 115200 8N1 on the UPDI/UART header
#include <Wire.h>
#include "bms_math.h"
using namespace bms;

// ---------------- hardware constants ----------------
static const uint8_t BQ_ADDR = 0x08;          // BQ7692003: 7-bit address 0x08, CRC enabled, 3.3 V REGOUT
static const float   RSENSE_mOHM = 1.0f;      // RS1, WSLP2512R0010FEA
static const float   BETA_PACK = 3435.0f;     // Semitec 103AT on the pack (J3)
static const float   BETA_FET  = 3380.0f;     // Murata NCP21XH103 on the board (RT1)
static const float   VDIV_RATIO = (100.0f + 20.0f) / 20.0f;
static const uint8_t PIN_ALERT = PIN_PA1, PIN_NTC = PIN_PA2, PIN_BUZ = PIN_PA3, PIN_LEDG = PIN_PA4, PIN_LEDR = PIN_PA5,
                     PIN_AUX = PIN_PA6, PIN_VDIV = PIN_PA7;

// ---------------- BQ76920 registers ----------------
enum : uint8_t {
    SYS_STAT = 0x00, CELLBAL1 = 0x01, SYS_CTRL1 = 0x04, SYS_CTRL2 = 0x05, PROTECT1 = 0x06, PROTECT2 = 0x07,
    PROTECT3 = 0x08, OV_TRIP = 0x09, UV_TRIP = 0x0A, CC_CFG = 0x0B, VC1_HI = 0x0C, BAT_HI = 0x2A, TS1_HI = 0x2C,
    CC_HI = 0x32, ADCGAIN1 = 0x50, ADCOFFSET = 0x51, ADCGAIN2 = 0x59
};
enum : uint8_t { STAT_CC_READY = 0x80, STAT_XREADY = 0x20, STAT_OVRD = 0x10, STAT_UV = 0x08, STAT_OV = 0x04, STAT_SCD = 0x02, STAT_OCD = 0x01 };
// 3S wiring: cells on VC1-VC0, VC2-VC1, VC5-VC4 (VC4 = VC3 = VC2 shorted)
static const uint8_t CELL_REG[3] = {VC1_HI, VC1_HI + 2, VC1_HI + 8};

static uint16_t gGain = 380; static int8_t gOffset = 0;
static Limits gLim; static Mode gMode = MODE_PIT;
static uint16_t gFaults = 0, gLatched = 0;
static float gPackTprev = NAN; static uint32_t gTprevMs = 0; static float gDtdt = 0;
static bool gFetsOn = false;

// ---------------- I2C with CRC ----------------
static bool bqWrite(uint8_t reg, uint8_t val) {
    uint8_t b[3] = {(uint8_t)(BQ_ADDR << 1), reg, val};
    Wire.beginTransmission(BQ_ADDR);
    Wire.write(reg); Wire.write(val); Wire.write(crc8(b, 3));
    return Wire.endTransmission() == 0;
}
static bool bqRead(uint8_t reg, uint8_t *dst, uint8_t n) {
    Wire.beginTransmission(BQ_ADDR); Wire.write(reg);
    if (Wire.endTransmission(false) != 0) return false;
    if (Wire.requestFrom(BQ_ADDR, (uint8_t)(n * 2)) != n * 2) return false;
    for (uint8_t i = 0; i < n; i++) {
        uint8_t d = Wire.read(), c = Wire.read(), crc;
        if (i == 0) { uint8_t b[2] = {(uint8_t)((BQ_ADDR << 1) | 1), d}; crc = crc8(b, 2); }
        else crc = crc8(&d, 1);
        if (crc != c) return false;
        dst[i] = d;
    }
    return true;
}
static bool bqRead16(uint8_t reg, uint16_t &v) {
    uint8_t b[2]; if (!bqRead(reg, b, 2)) return false;
    v = ((uint16_t)b[0] << 8) | b[1]; return true;
}

// ---------------- protection configuration ----------------
static bool bqConfigure(Mode m) {
    bool ok = true;
    // RSNS = 1 (upper threshold range). PIT: SCD 89 mV (89 A) 100 us, OCD 56 mV (56 A) 320 ms.
    // MATCH: SCD 133 mV (133 A) 100 us, OCD 100 mV (100 A) 1280 ms so weapon spin-up never trips.
    ok &= bqWrite(PROTECT1, m == MODE_MATCH ? (0x80 | (1 << 3) | 0x04) : (0x80 | (1 << 3) | 0x02));
    ok &= bqWrite(PROTECT2, m == MODE_MATCH ? ((0x7 << 4) | 0x0F) : ((0x5 << 4) | 0x07));
    // UV delay 16 s / OV delay 2 s in MATCH, 4 s / 1 s in PIT.
    ok &= bqWrite(PROTECT3, m == MODE_MATCH ? ((0x3 << 6) | (0x1 << 4)) : ((0x1 << 6) | (0x0 << 4)));
    ok &= bqWrite(OV_TRIP, ovTripReg(4250, gGain, gOffset));
    // Hardware UV: 2.80 V in MATCH (last-ditch only), 3.00 V in PIT.
    ok &= bqWrite(UV_TRIP, uvTripReg(m == MODE_MATCH ? 2800 : 3000, gGain, gOffset));
    return ok;
}
static bool bqInit() {
    uint8_t g1, g2, off;
    if (!bqRead(ADCGAIN1, &g1, 1) || !bqRead(ADCGAIN2, &g2, 1) || !bqRead(ADCOFFSET, &off, 1)) return false;
    gGain = adcGain_uV(g1, g2); gOffset = (int8_t)off;
    bool ok = bqWrite(CC_CFG, 0x19);                    // required value per datasheet
    ok &= bqWrite(SYS_CTRL1, 0x18);                     // ADC_EN | TEMP_SEL (external thermistor)
    ok &= bqWrite(SYS_CTRL2, 0x40);                     // CC_EN (continuous), FETs off until checks pass
    ok &= bqWrite(SYS_STAT, 0xFF);                      // clear flags
    ok &= bqConfigure(gMode);
    return ok;
}
static void setFets(bool on) {
    uint8_t v = 0x40 | (on ? 0x03 : 0x00);              // keep CC_EN, set DSG_ON | CHG_ON
    if (bqWrite(SYS_CTRL2, v)) gFetsOn = on;
}

// ---------------- measurement ----------------
static float readFetC() {
    analogReference(VDD);
    uint16_t a = analogRead(PIN_NTC);                   // 10-bit, ratiometric
    if (a >= 1022) return -273.15f;
    float r = 10000.0f * a / (1023.0f - a);
    return ntc_C(r, BETA_FET);
}
static int32_t readPackAdc_mV() {
    analogReference(INTERNAL2V5);
    uint32_t a = analogRead(PIN_VDIV);
    return (int32_t)(a * 2500UL / 1023UL * VDIV_RATIO);
}
static bool sample(Sample &s) {
    uint8_t stat = 0; bool ok = bqRead(SYS_STAT, &stat, 1);
    for (uint8_t i = 0; i < 3 && ok; i++) { uint16_t r; ok &= bqRead16(CELL_REG[i], r); s.cell_mV[i] = cell_mV(r, gGain, gOffset); }
    uint16_t b = 0, t = 0, c = 0;
    ok = ok && bqRead16(BAT_HI, b) && bqRead16(TS1_HI, t) && bqRead16(CC_HI, c);
    s.afeOk = ok;
    s.pack_mV = ok ? pack_mV(b, gGain, gOffset, 3) : 0;
    s.current_mA = ok ? current_mA((int16_t)c, RSENSE_mOHM) : 0;
    float rts = ts_resistance_ohm(t);
    s.ntcOpen = ok && rts > 400000.0f;
    s.packT_C = ok ? ntc_C(rts, BETA_PACK) : NAN;
    s.fetT_C = readFetC();
    s.packAdc_mV = readPackAdc_mV();
    s.afeScd = ok && (stat & STAT_SCD); s.afeOcd = ok && (stat & STAT_OCD);
    // dT/dt on the pack thermistor, smoothed (thermal-runaway precursor)
    uint32_t now = millis();
    if (ok && !isnan(gPackTprev) && now - gTprevMs >= 1000) {
        float d = (s.packT_C - gPackTprev) * 1000.0f / (now - gTprevMs);
        gDtdt = 0.7f * gDtdt + 0.3f * d; gPackTprev = s.packT_C; gTprevMs = now;
    } else if (ok && isnan(gPackTprev)) { gPackTprev = s.packT_C; gTprevMs = now; }
    s.dTdt_Cps = gDtdt;
    if (ok && (stat & 0x3F)) bqWrite(SYS_STAT, stat & 0x3F);   // clear handled flags
    return ok;
}

// ---------------- alarms ----------------
static void indicate(uint16_t faults, bool cut) {
    uint32_t t = millis();
    bool warn = faults & ~(uint16_t)F_NONE;
    digitalWrite(PIN_LEDG, !warn && ((t / 1000) % 2 == 0 || gMode == MODE_MATCH));
    digitalWrite(PIN_LEDR, cut ? 1 : (warn ? (t / 250) % 2 : 0));
    // Buzzer: continuous on a cut, 4 Hz chirp on warnings. In MATCH mode only chirp on hard faults.
    bool buz = cut || (warn && gMode == MODE_PIT && (t / 125) % 2 == 0);
    digitalWrite(PIN_BUZ, buz);
}
static void telemetry(const Sample &s, uint16_t faults) {
    Serial.print(millis()); Serial.print(',');
    for (uint8_t i = 0; i < 3; i++) { Serial.print(s.cell_mV[i]); Serial.print(','); }
    Serial.print(s.pack_mV); Serial.print(','); Serial.print(s.packAdc_mV); Serial.print(',');
    Serial.print(s.current_mA); Serial.print(','); Serial.print(s.packT_C, 1); Serial.print(',');
    Serial.print(s.fetT_C, 1); Serial.print(','); Serial.print(s.dTdt_Cps, 2); Serial.print(',');
    Serial.print(gMode == MODE_MATCH ? "MATCH" : "PIT"); Serial.print(','); Serial.print(gFetsOn); Serial.print(",0x");
    Serial.println(faults, HEX);
}

void setup() {
    pinMode(PIN_BUZ, OUTPUT); pinMode(PIN_LEDG, OUTPUT); pinMode(PIN_LEDR, OUTPUT);
    pinMode(PIN_AUX, INPUT_PULLUP); pinMode(PIN_ALERT, INPUT);
    Serial.begin(115200);
    Wire.begin(); Wire.setClock(100000);
    delay(20);                                          // AFE ready ~10 ms after boot
    gMode = digitalRead(PIN_AUX) ? MODE_PIT : MODE_MATCH;
    bool ok = bqInit();
    Serial.println(F("# Robot BMS rev A  t_ms,c1_mV,c2_mV,c3_mV,pack_mV,packadc_mV,I_mA,Tpack_C,Tfet_C,dTdt,mode,fets,faults"));
    if (!ok) Serial.println(F("# AFE init failed"));
    digitalWrite(PIN_BUZ, 1); delay(60); digitalWrite(PIN_BUZ, 0);   // power-on chirp
}

void loop() {
    static uint32_t last = 0;
    if (millis() - last < 100) return;                  // 10 Hz
    last = millis();
    Mode m = digitalRead(PIN_AUX) ? MODE_PIT : MODE_MATCH;
    if (m != gMode) { gMode = m; bqConfigure(gMode); }
    Sample s; sample(s);
    gFaults = evaluate(s, gLim);
    // Cuts latch until the pack has recovered AND the WAKE button / power cycle resets the MCU,
    // so a robot never re-energises by itself after a fire precursor or short circuit.
    if (shouldCut(gFaults, gMode)) gLatched |= gFaults & (gMode == MODE_MATCH ? CUT_ALWAYS : CUT_PIT);
    bool cut = gLatched != 0;
    if (cut && gFetsOn) setFets(false);
    if (!cut && !gFetsOn && s.afeOk && !s.afeScd) setFets(true);
    indicate(gFaults | gLatched, cut);
    telemetry(s, gFaults | gLatched);
}
