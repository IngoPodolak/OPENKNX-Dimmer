#pragma once
// Nachbildung von OpenKNX für test_dimmer.cpp: Parameterspeicher, Gruppenobjekte, Uhr, Pins und SPI.
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <functional>
#include <map>
#include <string>
#include <vector>
using std::max; using std::min;
typedef unsigned int uint;
#define HIGH 1
#define LOW 0
#define OUTPUT 1
#define INPUT 0
#define INPUT_PULLUP 2
#define FALLING 2
#define MIN(a, b) ((a) < (b) ? (a) : (b))
#define MAX(a, b) ((a) > (b) ? (a) : (b))
#define constrain(x, a, b) ((x) < (a) ? (a) : ((x) > (b) ? (b) : (x)))
extern uint32_t simMs; extern bool simLog;
inline uint32_t millis() { return simMs; }
inline void delay(uint32_t d) { simMs += d; }
inline uint32_t delayTimerInit() { return simMs ? simMs : 1; }
#define delayCheck(last, d) (simMs - (last) >= (uint32_t)(d))
#define delayCheckMillis delayCheck
#define LOG_(...) do { if (simLog) { printf("  [%8.2f s] ", simMs / 1000.0); printf(__VA_ARGS__); printf("\n"); } } while (0)
#define logInfoP LOG_
#define logErrorP LOG_
#define logDebugP(...) do {} while (0)
#define logTraceP logDebugP
#define logIndentUp()
#define logIndentDown()
#define logInfo(...) do {} while (0)
#define bitRead(v, b) (((v) >> (b)) & 1)
#define bitWrite(v, b, x) ((x) ? ((v) |= (1UL << (b))) : ((v) &= ~(1UL << (b))))
#define MSBFIRST 1
#define SPI_MODE0 0
struct SPISettings { SPISettings(int, int, int) {} };
struct SpiMock { void setRX(int) {} void setTX(int) {} void setSCK(int) {} void begin() {} void end() {} void beginTransaction(SPISettings) {} void endTransaction() {} uint8_t transfer(uint8_t); void transfer(uint8_t *, int); }; extern SpiMock SPI;
void pinMode(int, int); void digitalWrite(int, int); int digitalRead(int); int analogRead(int); inline void analogReadResolution(int) {} inline void delayMicroseconds(int us) { static int rest = 0; rest += us; simMs += rest / 1000; rest %= 1000; }
inline long map(long x, long a, long b, long c, long d) { return (x - a) * (d - c) / (b - a) + c; }
inline long random(long a, long b) { return b > a ? a + rand() % (b - a) : a; }
inline long random(long b) { return random(0L, b); }
#define logHexInfoP(...) do {} while (0)
#define logHexDebugP(...) do {} while (0)
struct Dpt { int m = 0, s = 0, i = 0; Dpt(int a = 0, int b = 0, int c = 0) : m(a), s(b), i(c) {} };
struct KNXValue { double v = 0; KNXValue() {} template <class T, class = std::enable_if_t<std::is_arithmetic<T>::value>> KNXValue(T x) : v((double)x) {} KNXValue(const char *) {} KNXValue(const std::string &) {}
  operator bool() const { return v != 0; } operator float() const { return (float)v; } operator double() const { return v; } operator uint8_t() const { return (uint8_t)v; } operator uint16_t() const { return (uint16_t)(int)v; } operator int() const { return (int)v; } operator uint32_t() const { return (uint32_t)v; } };
enum ComFlag { Updated, ReadRequest, WriteRequest, Transmitting, Ok, Error, Uninitialized };
struct GroupObject { uint16_t n = 0; double v = 0; int sent = 0; bool init = false; uint8_t raw[16] = {};
  uint16_t asap() const { return n; } KNXValue value(const Dpt &) const { return KNXValue(v); }
  void valueNoSend(const KNXValue &x, const Dpt &) { v = x.v; init = true; } void value(const KNXValue &x, const Dpt &) { v = x.v; init = true; sent++; }
  bool valueCompare(const KNXValue &x, const Dpt &d) { if (init && x.v == v) return false; value(x, d); return true; }
  bool valueNoSendCompare(const KNXValue &x, const Dpt &) { const bool c = !init || x.v != v; v = x.v; init = true; return c; }
  bool initialized() const { return init; } void commFlag(ComFlag) {} ComFlag commFlag() const { return init ? Ok : Uninitialized; } uint8_t *valueRef() { return raw; } void requestObjectRead() {} void objectWritten() { sent++; } };
enum ParamFloatEncodings { Float_Enc_DPT9, Float_Enc_IEEE754Single, Float_Enc_IEEE754Double };
struct Knx { std::vector<uint8_t> par = std::vector<uint8_t>(200000); std::map<int, GroupObject> go;
  bool configured() { return true; } uint8_t paramByte(int i) { return par.at(i); } uint8_t *paramData(int i) { return &par.at(i); } uint16_t paramWord(int i) { return par.at(i) << 8 | par.at(i + 1); }
  uint32_t paramInt(int i) { return (uint32_t)paramWord(i) << 16 | paramWord(i + 2); } bool paramBit(int i, int b) { return par.at(i) & (0x80 >> b); } int8_t paramSignedByte(int i) { return (int8_t)par.at(i); }
  float paramFloat(int i, int) { const uint32_t u = paramInt(i); float f; memcpy(&f, &u, 4); return f; } GroupObject &getGroupObject(int n) { auto &g = go[n]; g.n = n; return g; } };
extern Knx knx;
namespace OpenKNX {
  struct Base { virtual const std::string name() = 0; virtual const std::string logPrefix() { return name(); } virtual ~Base() {} };
  struct Module : Base { virtual const std::string version() = 0; virtual void setup(bool) {} virtual void setup() {} virtual void loop(bool) { loop(); } virtual void loop() {} virtual void processInputKo(GroupObject &) {}
    virtual void processAfterStartupDelay() {} virtual void savePower() {} virtual bool restorePower() { return true; } virtual uint16_t flashSize() { return 0; } virtual void writeFlash() {} virtual void readFlash(const uint8_t *, const uint16_t) {}
    virtual void showHelp() {} virtual bool processCommand(const std::string, bool) { return false; } virtual void processBeforeRestart() {} virtual void processBeforeTablesUnload() {} };
  struct Channel : Base { uint8_t _channelIndex = 0; virtual void setup(bool) {} virtual void loop() {} virtual void processInputKo(GroupObject &) {} uint8_t channelIndex() { return _channelIndex; } };
}
struct FlashMock { std::vector<uint8_t> d; size_t r = 0; void writeByte(uint8_t b) { d.push_back(b); } void writeWord(uint16_t w) { writeByte(w >> 8); writeByte(w); } void writeInt(uint32_t w) { writeWord(w >> 16); writeWord(w); } void writeFloat(float f) { uint32_t u; memcpy(&u, &f, 4); writeInt(u); }
  uint8_t readByte() { return d.at(r++); } uint16_t readWord() { uint16_t a = readByte(); return a << 8 | readByte(); } uint32_t readInt() { uint32_t a = readWord(); return a << 16 | readWord(); } float readFloat() { uint32_t u = readInt(); float f; memcpy(&f, &u, 4); return f; } void save(bool = false) {} };
struct GpioMock { void pinMode(int p, int, bool preset = false, int s = 0) { if (preset) digitalWrite(p, s); } void digitalWrite(int p, int v); int digitalRead(int p); };
struct OpenknxMock { FlashMock flash; GpioMock gpio; struct { void printHelpLine(const char *, const char *) {} void writeDiagenoseKo(const char *, ...) {} } console; bool afterStartupDelay() { return true; } struct { void deactivate() {} } watchdog; };
namespace OpenKNX { namespace Flash { struct Driver {}; } }
extern OpenknxMock openknx;
#include "dpt_auswahl.h"
#include "knxprod.h"
#include "hardware.h"
