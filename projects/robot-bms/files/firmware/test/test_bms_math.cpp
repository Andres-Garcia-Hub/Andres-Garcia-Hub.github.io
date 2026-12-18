// Host-side unit tests for bms_math.h:  g++ -std=c++17 -I../robot_bms test_bms_math.cpp && ./a.out
#include "bms_math.h"
#include <cstdio>
#include <cmath>
using namespace bms;
static int fails = 0;
#define CHECK(c) do { if (!(c)) { printf("FAIL %s:%d  %s\n", __FILE__, __LINE__, #c); fails++; } } while (0)
int main() {
    // gain: ADCGAIN1<3:2>=0b10 -> bits 4:3 = 0b10 (16), ADCGAIN2<7:5>=0b011 (3) -> 365+19 = 384
    CHECK(adcGain_uV(0x08, 0x60) == 384);
    CHECK(adcGain_uV(0x00, 0x00) == 365);
    CHECK(adcGain_uV(0x0C, 0xE0) == 396);
    // 3.70 V cell with 380 uV/LSB, offset +5 mV -> ADC = (3700-5)*1000/380 = 9723
    CHECK(std::abs(cell_mV(9723, 380, 5) - 3699) <= 1);
    // pack: 11.1 V, gain 380, 3 cells offset 0 -> ADC = 11100*1000/(4*380) = 7302
    CHECK(std::abs(pack_mV(7302, 380, 0, 3) - 11099) <= 2);
    // coulomb counter: 40 A through 1 mOhm = 40 mV = 4739 LSB
    CHECK(std::abs(current_mA(4739, 1.0f) - 40000) < 20);
    CHECK(current_mA(-1185, 1.0f) < -9990);
    // 10k NTC at 25 C reads 1.65 V -> 4319 LSB
    float r = ts_resistance_ohm(4319);
    CHECK(std::fabs(r - 10000) < 50);
    CHECK(std::fabs(ntc_C(10000, 3435) - 25.0f) < 0.01f);
    CHECK(std::fabs(ntc_C(3000, 3435) - 59.8f) < 0.1f);       // beta model: 3k -> 59.8 C for B=3435
    CHECK(ts_resistance_ohm(0x3FFF) > 1e8f);                    // open
    // OV trip register: 4.25 V, gain 380, offset 0 -> code 11184 = 0x2BB0 -> bits 11:4 = 0xBB
    CHECK(ovTripReg(4250, 380, 0) == 0xBB);
    CHECK(uvTripReg(3000, 380, 0) == ((3000 * 1000 / 380) >> 4 & 0xFF));
    // CRC-8 (poly 0x07): known vector "123456789" -> 0xF4
    const uint8_t v[] = {'1','2','3','4','5','6','7','8','9'};
    CHECK(crc8(v, 9) == 0xF4);
    // policy
    Limits L; Sample s{};
    s.cell_mV[0] = s.cell_mV[1] = s.cell_mV[2] = 3800; s.pack_mV = s.packAdc_mV = 11400; s.packT_C = 30; s.fetT_C = 35; s.afeOk = true;
    CHECK(evaluate(s, L) == F_NONE);
    s.cell_mV[2] = 3200;                                      // low cell: warn only
    uint16_t f = evaluate(s, L);
    CHECK(f & F_CELL_UV); CHECK(f & F_IMBALANCE); CHECK(!shouldCut(f, MODE_MATCH)); CHECK(!shouldCut(f, MODE_PIT));
    s.cell_mV[2] = 2900; f = evaluate(s, L);
    CHECK(f & F_CELL_UV_CRIT); CHECK(shouldCut(f, MODE_PIT)); CHECK(!shouldCut(f, MODE_MATCH));
    s.cell_mV[2] = 3800; s.dTdt_Cps = 1.5f; f = evaluate(s, L);
    CHECK(shouldCut(f, MODE_MATCH));                          // fire precursor cuts in every mode
    s.dTdt_Cps = 0; s.afeScd = true; f = evaluate(s, L);
    CHECK(shouldCut(f, MODE_MATCH));
    s.afeScd = false; s.afeOk = false; f = evaluate(s, L);
    CHECK(f & F_AFE_COMM); CHECK(!shouldCut(f, MODE_MATCH));
    printf(fails ? "%d test(s) failed\n" : "all tests passed\n", fails);
    return fails != 0;
}
