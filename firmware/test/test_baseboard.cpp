// PC test of the base board protocol against simple models of the chips, built from the schematic:
//   g++ -std=c++17 -I<OFM-LedModule>/src/HWDimmer test_baseboard.cpp -o test_baseboard && ./test_baseboard
#include "BaseBoardProtocol.h"
#include <cassert>
#include <cstdio>
#include <vector>
using namespace BaseBoard;

static int failures = 0;
#define CHECK(cond, ...) do { if (!(cond)) { failures++; printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

// ---- TLC59711: 224-bit shift register, latched only with the write command in the top 6 bits
struct TlcModel
{
    std::vector<bool> shift = std::vector<bool>(224, false);
    uint16_t gs[12] = {0}; // index 0 = OUTR0 (pin 3) ... 11 = OUTB3 (pin 18)
    bool blank = true, dsprpt = false, tmgrst = false, extgck = false;
    uint8_t bc[3] = {0};
    bool latched = false;
    void clock(bool sdti) { shift.erase(shift.begin()); shift.push_back(sdti); } // MSB first: index 0 = bit 223
    uint32_t bits(int msb, int n) { uint32_t v = 0; for (int i = 0; i < n; i++) v = (v << 1) | shift[223 - msb + i]; return v; }
    void idle()
    {
        latched = false;
        if (bits(223, 6) != 0x25) return;
        extgck = bits(216, 1); tmgrst = bits(215, 1); dsprpt = bits(214, 1); blank = bits(213, 1);
        bc[2] = bits(212, 7); bc[1] = bits(205, 7); bc[0] = bits(198, 7);
        // GS: OUTB3 at 191..176, ..., OUTR0 at 15..0
        for (int o = 0; o < 12; o++) gs[o] = bits(15 + 16 * o, 16);
        latched = true;
    }
};

// ---- 2 x 74HC165 as wired on the base: U24 A..H = CHS1..8, U25 A..D = CHS9..12, E..H = GND, U25.QH -> U24.SER
struct FuseChainModel
{
    bool u24[8], u25[8]; // index 0 = A ... 7 = H
    void load(uint16_t chsHigh)
    {
        for (int i = 0; i < 8; i++) u24[i] = (chsHigh >> i) & 1;
        for (int i = 0; i < 4; i++) u25[i] = (chsHigh >> (8 + i)) & 1;
        for (int i = 4; i < 8; i++) u25[i] = false;
    }
    bool qh() { return u24[7]; }
    void clock()
    {
        bool ser24 = u25[7];
        for (int i = 7; i > 0; i--) u24[i] = u24[i - 1];
        u24[0] = ser24;
        for (int i = 7; i > 0; i--) u25[i] = u25[i - 1];
        u25[0] = false; // SER of U25 = GND
    }
};

// one SPI mode 0 transfer with CS high: MOSI -> TLC, 165 chain -> MISO (sampled before the rising edge shifts)
static void registerTransfer(TlcModel &tlc, FuseChainModel &fuses, uint8_t *buf, int len)
{
    for (int b = 0; b < len; b++)
    {
        uint8_t in = 0;
        for (int i = 7; i >= 0; i--)
        {
            bool mosi = (buf[b] >> i) & 1;
            in = (in << 1) | (fuses.qh() ? 1 : 0);
            tlc.clock(mosi);
            fuses.clock();
        }
        buf[b] = in;
    }
    tlc.idle();
}

// ---- ADS7953: manual mode, answer of the channel selected two frames earlier, GPIO0 as output
struct AdcModel
{
    uint16_t input[16] = {0};
    uint8_t pipeline[2] = {0, 0}; // channel converted in the next / the frame after
    bool gpio0Output = false, gpio0Level = false;
    uint16_t transfer(uint16_t frame)
    {
        uint16_t answer = (uint16_t)(pipeline[0] << 12) | (input[pipeline[0]] & 0x0FFF);
        pipeline[0] = pipeline[1];
        uint8_t mode = frame >> 12;
        if (mode == 0x1 && (frame & 0x0800)) // manual mode with programming enabled
        {
            pipeline[1] = (frame >> 7) & 0x0F;
            assert(((frame >> 6) & 1) == 0); // range 1
            assert(((frame >> 5) & 1) == 0); // no power down
            assert(((frame >> 4) & 1) == 0); // channel address in the answer
            if (gpio0Output) gpio0Level = frame & 1;
        }
        else if (mode == 0x4)
        {
            assert((frame & 0x0E00) == 0);        // reserved bits and no device reset
            assert((frame & 0x01F0) == 0);        // no power-down/range/alarm functions on the GPIOs
            gpio0Output = frame & 0x0001;
            assert((frame & 0x000E) == 0);        // GPIO1..3 stay inputs
        }
        return answer;
    }
};

int main()
{
    // ------------------------------------------------ TLC frame and channel wiring
    {
        TlcModel tlc; FuseChainModel fuses; fuses.load(0);
        uint16_t levels[12];
        for (int i = 0; i < 12; i++) levels[i] = 1000 + 100 * i; // channel i+1
        uint8_t buf[TLC_FRAME_BYTES];
        buildTlcFrame(levels, false, buf);
        registerTransfer(tlc, fuses, buf, TLC_FRAME_BYTES);
        CHECK(tlc.latched, "frame not accepted by the TLC59711 (write command)");
        CHECK(!tlc.blank && tlc.dsprpt && !tlc.tmgrst && !tlc.extgck, "function control bits");
        CHECK(tlc.bc[0] == 127 && tlc.bc[1] == 127 && tlc.bc[2] == 127, "global brightness");
        // schematic: PW1..PW6 on pins 3..8 (OUTR0..OUTB1), PW7..PW12 on pins 13..18 (OUTR2..OUTB3)
        for (int ch = 0; ch < 12; ch++)
            CHECK(tlc.gs[ch] == levels[ch], "channel %d: TLC output %d has %u instead of %u", ch + 1, ch, tlc.gs[ch], levels[ch]);

        // a second frame without TLC reset must give the same result (shift register keeps old data)
        levels[4] = 65535; levels[11] = 1;
        buildTlcFrame(levels, false, buf);
        registerTransfer(tlc, fuses, buf, TLC_FRAME_BYTES);
        CHECK(tlc.latched && tlc.gs[4] == 65535 && tlc.gs[11] == 1 && tlc.gs[0] == 1000, "second frame");

        buildTlcFrame(levels, true, buf);
        registerTransfer(tlc, fuses, buf, TLC_FRAME_BYTES);
        CHECK(tlc.latched && tlc.blank, "blank bit");
        for (int ch = 0; ch < 12; ch++) CHECK(tlc.gs[ch] == 0, "blank frame carries zero levels");
    }

    // ------------------------------------------------ fuse inputs, every single channel and combinations
    for (int pattern = 0; pattern < 4096; pattern++)
    {
        TlcModel tlc; FuseChainModel fuses; fuses.load(pattern);
        uint16_t levels[12] = {0};
        uint8_t buf[TLC_FRAME_BYTES];
        buildTlcFrame(levels, false, buf);
        registerTransfer(tlc, fuses, buf, TLC_FRAME_BYTES);
        FuseStatus s = parseFuseStatus(buf[0], buf[1]);
        CHECK(s.valid && s.open == pattern, "fuse pattern 0x%03X read as 0x%03X (valid %d)", pattern, s.open, s.valid);
        if (failures > 5) break;
    }
    {
        FuseStatus s = parseFuseStatus(0xFF, 0xFF); // isolator output idles high without supply on the base
        CHECK(!s.valid, "unpowered base must be detected");
    }

    // ------------------------------------------------ ADC sequence as used by the driver
    {
        AdcModel adc;
        for (int i = 0; i < 16; i++) adc.input[i] = 100 + 7 * i;
        adc.transfer(ADC_FRAME_GPIO_PROGRAM);
        CHECK(adc.gpio0Output, "GPIO0 must be an output");
        int seen[16] = {0};
        uint8_t next = 0;
        for (int n = 0; n < 40; n++)
        {
            bool resetHigh = !(n == 10 || n == 11);
            uint16_t a = adc.transfer(adcManualFrame(next, resetHigh));
            next = (next + 1) % 16;
            CHECK(adc.gpio0Level == resetHigh, "OC_RESET level in frame %d", n);
            if (n < 4) continue;
            uint8_t ch = adcAnswerChannel(a);
            CHECK(adcAnswerValue(a) == adc.input[ch], "ADC value of channel %u", ch);
            seen[ch]++;
        }
        for (int i = 0; i < 16; i++) CHECK(seen[i] >= 2, "ADC channel %d read %d times", i, seen[i]);
    }

    // ------------------------------------------------ conversions
    {
        // 10 A * 2 mOhm * 100 = 2.0 V -> 2.0 / 2.5 * 4096 = 3277 counts
        float a = countsToAmp(3277);
        CHECK(fabsf(a - 10.0f) < 0.01f, "10 A reads %.3f", a);
        CHECK(countsToAmp(-5) == 0.0f, "negative counts");
        // 24.0 V at the terminals -> 23.65 V after the diode -> /11 = 2.15 V -> 3523 counts
        float v = countsToV24(3523);
        CHECK(fabsf(v - 24.0f) < 0.05f, "24 V reads %.2f", v);
        CHECK(countsToV24(0) == 0.0f, "0 V");
        // 12 V * 22/122 = 2.164 V -> 3545 counts
        CHECK(fabsf(countsToV12(3545) - 12.0f) < 0.02f, "12 V reads %.2f", countsToV12(3545));
        CHECK(fabsf(countsToCelsius(2048) - 25.0f) < 0.1f, "25 C reads %.2f", countsToCelsius(2048));
        // NCP15XH103: about 4.16 kOhm at 50 C (B25/50 = 3380) -> 4160 / 14160 * 4096 = 1203
        CHECK(fabsf(countsToCelsius(1203) - 50.0f) < 0.5f, "50 C reads %.2f", countsToCelsius(1203));
        CHECK(countsToCelsius(4095) < -500.0f && countsToCelsius(0) < -500.0f, "sensor fault");
    }

    // ------------------------------------------------ front keys: U107 A..H = HAND, key 1..7; U108 A..E = key 8..12, F..H = +3V3
    for (int key = -1; key < 13; key++) // -1 = nothing pressed, 0 = HAND, 1..12 = channel keys
    {
        bool in[16];
        for (int i = 0; i < 16; i++) in[i] = true; // pull-ups / +3V3
        if (key >= 0) in[key] = false;
        // shift order: U107 H..A, then U108 H..A
        uint8_t b0 = 0, b1 = 0;
        for (int i = 7; i >= 0; i--) b0 = (b0 << 1) | in[i];
        for (int i = 15; i >= 8; i--) b1 = (b1 << 1) | in[i];
        FrontKeys k = parseFrontKeys(b0, b1);
        CHECK(k.valid, "front keys valid");
        CHECK(k.hand == (key == 0), "HAND key (case %d)", key);
        CHECK(k.keys == (key >= 1 ? (1u << (key - 1)) : 0u), "key %d read as 0x%03X", key, k.keys);
    }
    CHECK(!parseFrontKeys(0x00, 0x00).valid, "missing key register must be detected");

    printf(failures ? "%d FAILED\n" : "all tests passed\n", failures);
    return failures ? 1 : 0;
}
