// bms_math.h - pure conversion / decision helpers for the Robot BMS supervisor.
// Kept free of Arduino headers so they can be unit-tested on a PC (see ../test).
#pragma once
#include <stdint.h>
#include <math.h>

namespace bms {

// ---------------- BQ76920 conversions (datasheet SLUSBK2) ----------------
// Gain in uV/LSB: 365 + ADCGAIN<4:0>, where ADCGAIN<4:3> = ADCGAIN1<3:2>, ADCGAIN<2:0> = ADCGAIN2<7:5>
inline uint16_t adcGain_uV(uint8_t adcgain1, uint8_t adcgain2) {
    return 365 + (((adcgain1 & 0x0C) << 1) | ((adcgain2 & 0xE0) >> 5));
}
// Cell voltage in mV from a 14-bit VCx reading.
inline int32_t cell_mV(uint16_t adc14, uint16_t gain_uV, int8_t offset_mV) {
    return (int32_t)(((uint32_t)(adc14 & 0x3FFF) * gain_uV) / 1000) + offset_mV;
}
// Battery (BAT pin) voltage in mV: V = 4 * GAIN * ADC + (#cells * OFFSET)
inline int32_t pack_mV(uint16_t adc16, uint16_t gain_uV, int8_t offset_mV, uint8_t cells) {
    return (int32_t)((4UL * gain_uV * adc16) / 1000UL) + (int32_t)cells * offset_mV;
}
// Coulomb counter: 8.44 uV/LSB across the shunt. Returns mA (positive = charging).
inline int32_t current_mA(int16_t cc, float rsense_mOhm) {
    return (int32_t)lroundf((float)cc * 8.44f / rsense_mOhm);
}
// TS1 external thermistor: 382 uV/LSB, internal 10k pull-up to 3.3 V.
inline float ts_resistance_ohm(uint16_t adc14) {
    float v = (adc14 & 0x3FFF) * 382e-6f;
    if (v >= 3.29f) return 1e9f;             // open thermistor
    return 10000.0f * v / (3.3f - v);
}
// Beta-model NTC: 10k @ 25 C. B = 3435 (Semitec 103AT pack NTC), 3380 (Murata NCP21XH103 board NTC)
inline float ntc_C(float r_ohm, float beta) {
    if (r_ohm <= 0 || r_ohm > 1e8f) return -273.15f;
    float invT = 1.0f / 298.15f + logf(r_ohm / 10000.0f) / beta;
    return 1.0f / invT - 273.15f;
}
// OV_TRIP / UV_TRIP register values. The protection comparators use the 14-bit
// ADC code: OV = 10-XXXXXXXX-1000, UV = 01-XXXXXXXX-0000. The register holds bits 11:4.
inline uint8_t ovTripReg(uint16_t ov_mV, uint16_t gain_uV, int8_t offset_mV) {
    int32_t code = ((int32_t)ov_mV - offset_mV) * 1000L / gain_uV;
    return (uint8_t)((code >> 4) & 0xFF);
}
inline uint8_t uvTripReg(uint16_t uv_mV, uint16_t gain_uV, int8_t offset_mV) {
    int32_t code = ((int32_t)uv_mV - offset_mV) * 1000L / gain_uV;
    return (uint8_t)((code >> 4) & 0xFF);
}
// SMBus-style CRC-8, polynomial x^8 + x^2 + x + 1 (0x07), init 0 (BQ7692003 has CRC enabled).
inline uint8_t crc8(const uint8_t *p, uint8_t n, uint8_t crc = 0) {
    while (n--) {
        crc ^= *p++;
        for (uint8_t i = 0; i < 8; i++) crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x07) : (uint8_t)(crc << 1);
    }
    return crc;
}

// ---------------- fault policy ----------------
// MATCH mode: during a fight a brown-out or a cut on a slightly low cell loses the match,
// so soft limits only alarm. Hard limits (short circuit, fire precursors) always cut.
enum Mode : uint8_t { MODE_PIT = 0, MODE_MATCH = 1 };
enum Fault : uint16_t {
    F_NONE = 0, F_CELL_OV = 1 << 0, F_CELL_UV = 1 << 1, F_CELL_UV_CRIT = 1 << 2, F_PACK_HOT = 1 << 3,
    F_PACK_CRIT = 1 << 4, F_FET_HOT = 1 << 5, F_DTDT = 1 << 6, F_SCD = 1 << 7, F_OCD = 1 << 8,
    F_IMBALANCE = 1 << 9, F_NTC_OPEN = 1 << 10, F_AFE_COMM = 1 << 11, F_PACK_MISMATCH = 1 << 12,
};
struct Limits {
    int16_t cellOv_mV = 4250, cellUv_mV = 3300, cellUvCrit_mV = 3000, imbalance_mV = 150;
    float packHot_C = 55.0f, packCrit_C = 65.0f, fetHot_C = 100.0f, dTdt_Cps = 1.0f;
    int16_t packMismatch_mV = 600;
};
struct Sample {
    int16_t cell_mV[3]; int32_t pack_mV; int32_t packAdc_mV; int32_t current_mA;
    float packT_C, fetT_C, dTdt_Cps; bool afeScd, afeOcd, afeOk, ntcOpen;
};
inline uint16_t evaluate(const Sample &s, const Limits &L) {
    uint16_t f = F_NONE; int16_t mn = 32767, mx = -32768;
    for (uint8_t i = 0; i < 3; i++) {
        if (s.cell_mV[i] > L.cellOv_mV) f |= F_CELL_OV;
        if (s.cell_mV[i] < L.cellUv_mV) f |= F_CELL_UV;
        if (s.cell_mV[i] < L.cellUvCrit_mV) f |= F_CELL_UV_CRIT;
        if (s.cell_mV[i] < mn) mn = s.cell_mV[i];
        if (s.cell_mV[i] > mx) mx = s.cell_mV[i];
    }
    if (mx - mn > L.imbalance_mV) f |= F_IMBALANCE;
    if (s.packT_C > L.packHot_C) f |= F_PACK_HOT;
    if (s.packT_C > L.packCrit_C) f |= F_PACK_CRIT;
    if (s.fetT_C > L.fetHot_C) f |= F_FET_HOT;
    if (s.dTdt_Cps > L.dTdt_Cps) f |= F_DTDT;
    if (s.afeScd) f |= F_SCD;
    if (s.afeOcd) f |= F_OCD;
    if (s.ntcOpen) f |= F_NTC_OPEN;
    if (!s.afeOk) f |= F_AFE_COMM;
    if (labs(s.pack_mV - s.packAdc_mV) > L.packMismatch_mV) f |= F_PACK_MISMATCH;
    return f;
}
// Faults that open the discharge FETs in each mode.
// (Loss of I2C is never a cut condition: the AFE keeps enforcing its own hardware limits.)
constexpr uint16_t CUT_ALWAYS = F_SCD | F_PACK_CRIT | F_DTDT;
constexpr uint16_t CUT_PIT    = CUT_ALWAYS | F_OCD | F_CELL_OV | F_CELL_UV_CRIT | F_PACK_HOT | F_FET_HOT | F_NTC_OPEN;
inline bool shouldCut(uint16_t faults, Mode m) {
    return faults & (m == MODE_MATCH ? CUT_ALWAYS : CUT_PIT);
}

} // namespace bms
