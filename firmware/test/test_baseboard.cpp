// PC test of the interface between controller front and base controller:
//   g++ -std=c++17 -I<OFM-LedModule>/src/HWDimmer test_baseboard.cpp -o test_baseboard && ./test_baseboard
// Checks the frame format, the PWM timing calculation used by the base firmware, the conversions of the measured
// values and the firmware update against a model of the STM32 boot loader (SPI protocol of ST AN4286).
#include "BaseBoardProtocol.h"
#include "BasisFirmware.h"
#include <cstdio>
#include <vector>
using namespace BaseBoard;

static int failures = 0;
#define CHECK(cond, ...) do { if (!(cond)) { failures++; printf("FAIL %s:%d: ", __FILE__, __LINE__); printf(__VA_ARGS__); printf("\n"); } } while (0)

// ---- model of the boot loader: byte by byte as described in AN4286
struct LoaderModel : FlashPort
{
    enum Phase { SYNC, CMD, ADDR, WRITE_N, WRITE_DATA, READ_N, READ_OUT, ERASE_N, ERASE_PAGES };
    std::vector<uint8_t> mem = std::vector<uint8_t>(16 * 2048, 0x00); // not erased: programming must erase first
    Phase phase = SYNC;
    std::vector<uint8_t> rx;
    size_t need = 1;
    uint8_t command = 0;
    uint32_t address = 0;
    int ackStep = 0; // 0 none, 1 waiting for the dummy, 2 answer is polled, 3 waiting for the confirmation
    uint8_t ackValue = 0;
    int busyPolls = 0;
    size_t readLeft = 0;
    bool readDummy = false;
    uint32_t goAddress = 0;
    uint32_t now = 0;
    int corruptWriteBlock = -1; // this write stores a wrong byte (verify must find it)
    int writes = 0;
    int minGapViolations = 0;

    uint32_t millisNow() override { return now++; }

    void answer(bool ok, Phase next, size_t nextNeed, int busy = 0)
    {
        ackStep = 1;
        ackValue = ok ? BL_ACK : BL_NACK;
        busyPolls = busy;
        phase = ok ? next : CMD;
        need = ok ? nextNeed : 3;
        rx.clear();
    }

    uint8_t transfer(uint8_t out) override
    {
        if (ackStep == 1) { ackStep = 2; return 0xA5; }
        if (ackStep == 2)
        {
            if (busyPolls > 0) { busyPolls--; return 0xA5; }
            ackStep = 3;
            return ackValue;
        }
        if (ackStep == 3) { ackStep = 0; if (out != BL_ACK) minGapViolations++; return 0xA5; }

        if (phase == READ_OUT)
        {
            if (readDummy) { readDummy = false; return 0xA5; }
            uint8_t v = mem[address++ - BL_FLASH_BASE];
            if (--readLeft == 0) { phase = CMD; need = 3; rx.clear(); }
            return v;
        }

        rx.push_back(out);
        if (rx.size() < need)
            return 0xA5;

        switch (phase)
        {
            case SYNC:
                answer(rx[0] == BL_SYNC, CMD, 3);
                break;
            case CMD:
            {
                bool ok = rx[0] == BL_SYNC && (uint8_t)(rx[1] ^ rx[2]) == 0xFF;
                command = rx[1];
                if (ok && (command == 0x31 || command == 0x11 || command == 0x21)) answer(true, ADDR, 5);
                else if (ok && command == 0x44) answer(true, ERASE_N, 3);
                else answer(false, CMD, 3);
                break;
            }
            case ADDR:
            {
                bool ok = (uint8_t)(rx[0] ^ rx[1] ^ rx[2] ^ rx[3]) == rx[4];
                address = ((uint32_t)rx[0] << 24) | ((uint32_t)rx[1] << 16) | ((uint32_t)rx[2] << 8) | rx[3];
                ok = ok && address >= BL_FLASH_BASE && address < BL_FLASH_BASE + mem.size();
                if (command == 0x31) answer(ok, WRITE_N, 1);
                else if (command == 0x11) answer(ok, READ_N, 2);
                else { if (ok) goAddress = address; answer(ok, CMD, 3); }
                break;
            }
            case WRITE_N:
                phase = WRITE_DATA;
                need = 1 + (size_t)rx[0] + 1 + 1;
                break;
            case WRITE_DATA:
            {
                size_t n = (size_t)rx[0] + 1;
                uint8_t sum = 0;
                for (size_t i = 0; i < n + 1; i++) sum ^= rx[i];
                bool ok = sum == rx[n + 1] && (n % 2) == 0 && (address % 2) == 0;
                for (size_t i = 0; ok && i < n; i++) ok = mem[address - BL_FLASH_BASE + i] == 0xFF; // only erased cells
                if (ok)
                {
                    for (size_t i = 0; i < n; i++) mem[address - BL_FLASH_BASE + i] = rx[1 + i];
                    if (writes == corruptWriteBlock) mem[address - BL_FLASH_BASE + 7] ^= 0x10;
                    writes++;
                }
                answer(ok, CMD, 3, 5);
                break;
            }
            case READ_N:
            {
                bool ok = (uint8_t)(rx[0] ^ rx[1]) == 0xFF;
                size_t n = (size_t)rx[0] + 1;
                answer(ok, READ_OUT, 0);
                if (ok) { readLeft = n; readDummy = true; }
                break;
            }
            case ERASE_N:
            {
                bool ok = (uint8_t)(rx[0] ^ rx[1]) == rx[2];
                size_t pages = (((size_t)rx[0] << 8) | rx[1]) + 1;
                answer(ok, ERASE_PAGES, 2 * pages + 1);
                break;
            }
            case ERASE_PAGES:
            {
                uint8_t sum = 0;
                for (size_t i = 0; i + 1 < rx.size(); i++) sum ^= rx[i];
                bool ok = sum == rx.back();
                for (size_t i = 0; ok && i + 1 < rx.size(); i += 2)
                {
                    size_t page = ((size_t)rx[i] << 8) | rx[i + 1];
                    ok = (page + 1) * BL_PAGE_BYTES <= mem.size();
                    if (ok) std::fill(mem.begin() + page * BL_PAGE_BYTES, mem.begin() + (page + 1) * BL_PAGE_BYTES, 0xFF);
                }
                answer(ok, CMD, 3, 40);
                break;
            }
            default:
                break;
        }
        return 0xA5;
    }
};

static bool programAll(LoaderModel &m)
{
    if (!blDetect(m)) return false;
    if (!blErasePages(m, 0, blPageCount(basisFirmwareSize))) return false;
    for (uint16_t b = 0; b < blBlockCount(basisFirmwareSize); b++)
        if (!blProgramBlock(m, basisFirmware, basisFirmwareSize, b)) return false;
    return blGo(m, BL_FLASH_BASE);
}

int main()
{
    // ---- frames
    CHECK(sizeof(BasisCommand) == 48 && sizeof(BasisStatus) == 48, "frame size");
    CHECK(basisCrc16((const uint8_t *)"123456789", 9) == 0x29B1, "CRC-16/CCITT-FALSE check value");
    {
        BasisCommand c;
        memset(&c, 0, sizeof(c));
        c.flags = BASIS_CMD_ENABLE;
        c.pwmFrequency = 600;
        for (int i = 0; i < 12; i++) c.level[i] = (uint16_t)(1000 * i + 7);
        basisSealCommand(&c);
        CHECK(basisCommandValid(&c), "sealed command must be valid");
        uint8_t raw[48];
        for (int bit = 0; bit < 48 * 8; bit++) // every single bit error is found
        {
            memcpy(raw, &c, 48);
            raw[bit / 8] ^= (uint8_t)(1 << (bit % 8));
            CHECK(!basisCommandValid((const BasisCommand *)raw), "bit error %d not detected", bit);
        }
        memset(raw, 0x00, 48);
        CHECK(!basisCommandValid((const BasisCommand *)raw), "all zero (base without supply) must be invalid");
        memset(raw, 0xFF, 48);
        CHECK(!basisCommandValid((const BasisCommand *)raw) && !basisStatusValid((const BasisStatus *)raw), "all ones must be invalid");
        memset(raw, 0x00, 48);
        CHECK(!basisStatusValid((const BasisStatus *)raw), "all zero status must be invalid");
        CHECK(!basisStatusValid((const BasisStatus *)&c), "a command is not a status");

        BasisStatus s;
        memset(&s, 0, sizeof(s));
        s.fuseOpen = 0x0805;
        basisSealStatus(&s);
        CHECK(basisStatusValid(&s) && s.protocolVersion == BASIS_PROTOCOL_VERSION, "sealed status must be valid");
    }

    // ---- PWM timing of the base (64 MHz timer clock)
    for (uint16_t hz = 100; hz <= 2000; hz += 50)
    {
        BasisPwmTiming t = basisPwmTiming(hz);
        double real = 64e6 / (t.prescaler + 1.0) / t.period;
        CHECK(t.period <= 65535 && t.period >= 20000, "%u Hz: period %u", hz, (unsigned)t.period);
        CHECK(fabs(real - hz) / hz < 0.001, "%u Hz: real %.2f Hz", hz, real);
        CHECK(t.actualHz == hz, "%u Hz reported as %u", hz, t.actualHz);
        CHECK(basisPwmCompare(0, t.period) == 0, "%u Hz: off must be 0", hz);
        CHECK(basisPwmCompare(65535, t.period) == t.period, "%u Hz: full on must be the whole period", hz);
        CHECK(basisPwmCompare(1, t.period) <= 1, "%u Hz: smallest step", hz);
        uint32_t last = 0;
        for (uint32_t l = 0; l <= 65535; l += 5)
        {
            uint32_t c = basisPwmCompare((uint16_t)l, t.period);
            CHECK(c >= last && c <= t.period, "%u Hz: not monotonic at %u", hz, (unsigned)l);
            last = c;
        }
        // 0.1 % brightness: pulse length within 3 % of the ideal value
        double pulse = basisPwmCompare(66, t.period) * (t.prescaler + 1.0) / 64e6;
        CHECK(fabs(pulse - 66.0 / 65535.0 / hz) < 0.03 * 66.0 / 65535.0 / hz, "%u Hz: 0.1 %% pulse is %.0f ns", hz, pulse * 1e9);
    }
    CHECK(basisPwmTiming(10).actualHz == 100 && basisPwmTiming(60000).actualHz == 2000, "frequency limits");

    // ---- conversions (16 bit left aligned averages)
    {
        CHECK(fabsf(countsToAmp(16.0f * 328.0f) - 1.0f) < 0.01f, "1 A reads %.3f", countsToAmp(16.0f * 328.0f));
        CHECK(fabsf(countsToAmp(16.0f * 3277.0f) - 10.0f) < 0.02f, "10 A reads %.3f", countsToAmp(16.0f * 3277.0f));
        CHECK(countsToAmp(-20.0f) == 0.0f, "negative current is 0");
        float v = countsToV24(16 * 3523);
        CHECK(fabsf(v - 24.0f) < 0.05f, "24 V reads %.2f", v);
        CHECK(countsToV24(0) == 0.0f, "0 V");
        CHECK(fabsf(countsToV12(16 * 3545) - 12.0f) < 0.02f, "12 V reads %.2f", countsToV12(16 * 3545));
        CHECK(fabsf(countsToCelsius(32768) - 25.0f) < 0.1f, "25 C reads %.2f", countsToCelsius(32768));
        CHECK(fabsf(countsToCelsius(16 * 1203) - 50.0f) < 0.5f, "50 C reads %.2f", countsToCelsius(16 * 1203));
        CHECK(countsToCelsius(65520) < -500.0f && countsToCelsius(0) < -500.0f, "sensor fault");
    }

    // ---- total current limit: 12 x 10 A load, currents filtered like in the driver (50 ms), check every 50 ms
    {
        float scale = 1.0f, measured = 0.0f, worst = 0.0f, lowest = 1000.0f;
        for (int ms = 0; ms < 20000; ms += 5)
        {
            float real = 120.0f * scale;
            measured += (real - measured) * 0.1f;
            if (ms % 50 == 0)
                scale = nextTotalScale(scale, measured, 40.0f);
            if (ms > 1500 && real > worst)
                worst = real;
            if (ms > 8000 && real < lowest)
                lowest = real;
        }
        CHECK(worst < 42.0f, "total current settles at %.1f A", worst);
        CHECK(lowest > 34.0f, "limit does not dim too far: %.1f A", lowest);
        for (int i = 0; i < 2000; i++) // load removed
            scale = nextTotalScale(scale, 20.0f * scale, 40.0f);
        CHECK(scale == 1.0f, "full brightness again: %.3f", scale);
        CHECK(nextTotalScale(1.0f, 39.9f, 40.0f) == 1.0f, "nothing happens below the limit");
    }

    // ---- firmware update of the base
    {
        CHECK(basisFirmwareSize > 1000 && (basisFirmwareSize % 2) == 0 && basisFirmwareSize == sizeof(basisFirmware), "image size %u", (unsigned)basisFirmwareSize);
        uint32_t sp = basisFirmware[0] | (basisFirmware[1] << 8) | (basisFirmware[2] << 16) | ((uint32_t)basisFirmware[3] << 24);
        uint32_t pc = basisFirmware[4] | (basisFirmware[5] << 8) | (basisFirmware[6] << 16) | ((uint32_t)basisFirmware[7] << 24);
        CHECK(sp == 0x20024000UL, "initial stack pointer 0x%08X", (unsigned)sp);
        CHECK(pc > BL_FLASH_BASE && pc < BL_FLASH_BASE + basisFirmwareSize && (pc & 1), "reset vector 0x%08X", (unsigned)pc);

        LoaderModel m;
        CHECK(programAll(m), "programming failed");
        bool same = true;
        for (uint32_t i = 0; i < basisFirmwareSize; i++) same = same && m.mem[i] == basisFirmware[i];
        CHECK(same, "memory differs from the image");
        size_t firstFree = (size_t)blPageCount(basisFirmwareSize) * BL_PAGE_BYTES;
        CHECK(m.mem[firstFree] == 0x00 && m.mem.back() == 0x00, "pages behind the image must stay untouched");
        CHECK(m.goAddress == BL_FLASH_BASE, "firmware must be started");
        CHECK(m.minGapViolations == 0, "every answer must be confirmed with 0x79");

        LoaderModel bad;
        bad.corruptWriteBlock = 3;
        CHECK(!programAll(bad) && bad.goAddress == 0, "a wrong byte in the memory must stop the update");

        // nothing to do if the memory already holds the image; a boot loader that was synchronised before is found too
        LoaderModel again = m;
        again.goAddress = 0;
        CHECK(blDetect(again), "a boot loader that is already synchronised must be detected");
        bool allSame = true;
        for (uint16_t blk = 0; blk < blBlockCount(basisFirmwareSize); blk++)
        {
            bool same = false;
            CHECK(blVerifyBlock(again, basisFirmware, basisFirmwareSize, blk, same), "reading block %u", blk);
            allSame = allSame && same;
        }
        CHECK(allSame && blGo(again, BL_FLASH_BASE) && again.goAddress == BL_FLASH_BASE, "verify and start without writing");
        LoaderModel empty;
        std::fill(empty.mem.begin(), empty.mem.end(), 0xFF);
        bool emptySame = true;
        CHECK(blDetect(empty) && blVerifyBlock(empty, basisFirmware, basisFirmwareSize, 0, emptySame) && !emptySame, "empty memory must differ");

        LoaderModel noErase;
        CHECK(blDetect(noErase) && !blProgramBlock(noErase, basisFirmware, basisFirmwareSize, 0), "writing without erasing must fail");

        struct Dead : FlashPort
        {
            uint32_t now = 0;
            uint8_t transfer(uint8_t) override { return 0x00; }
            uint32_t millisNow() override { return now++; }
        } dead;
        CHECK(!blDetect(dead), "no boot loader (no supply): must not be detected");
        struct High : Dead
        {
            uint8_t transfer(uint8_t) override { return 0xFF; }
        } high;
        CHECK(!blDetect(high), "open line: must not be detected");
    }

    // ---- front keys
    {
        for (int key = 0; key <= 12; key++) // 0 = HAND
        {
            uint16_t raw = (uint16_t)(1u << key);
            uint8_t b0 = (uint8_t)~(raw & 0xFF);
            uint8_t b1 = (uint8_t)(~(raw >> 8) & 0x1F) | 0xE0;
            FrontKeys k = parseFrontKeys(b0, b1);
            CHECK(k.valid, "key %d: frame valid", key);
            CHECK(k.hand == (key == 0), "key %d: HAND", key);
            CHECK(k.keys == (key == 0 ? 0 : (1u << (key - 1))), "key %d: mask 0x%03X", key, k.keys);
        }
        CHECK(!parseFrontKeys(0x00, 0x00).valid, "missing key register must be detected");
        CHECK(parseFrontKeys(0xFF, 0xFF).valid && parseFrontKeys(0xFF, 0xFF).keys == 0, "no key pressed");
    }

    printf(failures ? "%d FAILURES\n" : "all tests passed\n", failures);
    return failures ? 1 : 0;
}
