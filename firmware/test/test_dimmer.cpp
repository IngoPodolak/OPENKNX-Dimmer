// Probelauf des LED-Dimmers: echter Code des LED-Moduls (gepatcht), des Basis-Treibers und der Zusatzmodule mit den
// Standardwerten der ETS-Applikation an einer nachgebildeten Grundplatine (Protokoll, Überstromverriegelung, Lasten).
//   Aufruf: test_dimmer <param.bin>   (param.bin mit param_abbild.py aus LedDimmerCV12.xml)
#include "DimmerBaseModule.h"
#include "DimmerHclModule.h"
#include "HCL/LightManagerApi.h"
#include "LightManagerModule.h"
#include "LedModule.h"
#include <cassert>
#include <fstream>
#include <iterator>
uint32_t simMs = 1; bool simLog = false; Knx knx; OpenknxMock openknx; SpiMock SPI; Adafruit_NeoPixel *Adafruit_NeoPixel::last;
void GpioMock::digitalWrite(int, int) {} int GpioMock::digitalRead(int) { return 1; }
static struct Base { // Grundplatine
  bool power = true, badCrc = false; float volt = 24, load[12]; uint16_t fuse = 0, tripped = 0, lvl[12] = {}; uint8_t flags = 0, seq = 0, ocr = 0; uint32_t last = 0; float peak = 0; int frames = 0;
  float amp(int i) const { return !power || !(flags & 1) || (tripped >> i & 1) || (fuse >> i & 1) ? 0 : load[i] * lvl[i] / 65535.f; }
  float sum() const { float s = 0; for (int i = 0; i < 12; i++) s += amp(i); return s; }
  void frame(uint8_t *b) {
    if (!power) { memset(b, 0xFF, 48); return; }
    BasisStatus s; memset(&s, 0, sizeof s); s.flags = (flags & 1) | BASIS_ST_ADC_VALID; s.sequence = seq; s.firmwareVersion = BASIS_FIRMWARE_VERSION; s.fuseOpen = fuse; s.pwmFrequency = 500;
    for (int i = 0; i < 12; i++) s.adc[i] = 60 + (uint16_t)std::min(65000.f, amp(i) / BaseBoard::AMP_PER_COUNT); // 60 = Nullpunktfehler
    s.adc[BASIS_ADC_V24] = (volt - 0.35f) / 11 / 2.5f * 65536; s.adc[BASIS_ADC_V12] = 12 / 5.545f / 2.5f * 65536; s.adc[BASIS_ADC_NTC] = 32768; basisSealStatus(&s); if (badCrc) s.crc ^= 1;
    BasisCommand c; memcpy(&c, b, 48); assert(basisCommandValid(&c)); memcpy(b, &s, 48); frames++; last = simMs; seq = c.sequence; flags = c.flags; memcpy(lvl, c.level, 24);
    if (c.ocResetCounter != ocr) { ocr = c.ocResetCounter; tripped = 0; } if (flags & BASIS_CMD_OC_TRANSPARENT) tripped = 0; else for (int i = 0; i < 12; i++) if (lvl[i] && load[i] > 12) tripped |= 1 << i; // Komparator 12 A
    peak = std::max(peak, sum()); }
  void tick() { if ((flags & 1) && simMs - last > 1000) flags = 0; }
} base;
uint8_t SpiMock::transfer(uint8_t) { return 0xFF; } void SpiMock::transfer(uint8_t *b, int n) { assert(n == 48); base.frame(b); }
uint16_t hclKelvin = 0xFFFF; uint8_t hclBright = 0; bool hcl = false; LightManagerModule openknxLightManagerModule; namespace HCL { MasterManager masterManager; }
static uint16_t keys = 0; static int bitNo; // Tastenkette: Bit 0 HAND, 1..12 Kanäle
static int idRaw = 1309; static bool latch = false; // Basis-Kennung X1.14 (ADC-Rohwert, 4,7 kOhm -> 1,05 V), LATCH (Reset der Basis)
int analogRead(int p) { assert(p == 28); static unsigned r = 1; r = r * 1103515245 + 12345; return std::max(0, std::min(4095, idRaw + (int)(r >> 16) % 9 - 4)); }
void pinMode(int, int) {} void digitalWrite(int p, int v) { if (p == 12 && !v) bitNo = 0; if (p == 11 && v) bitNo++; if (p == 15) latch = v; }
int digitalRead(int p) { if (p != 13) return 1; const int i = bitNo; if (i < 8) return !(keys >> (7 - i) & 1); return i < 11 ? 1 : !(keys >> (8 + 15 - i) & 1); }
static HWDimmerBaseMCU *hw() { return static_cast<HWDimmerBaseMCU *>(openknxLedModule.getDimmer()); }
static void run(double s) { for (const uint32_t e = simMs + (uint32_t)(s * 1000); (int32_t)(simMs - e) < 0; simMs += simMs % 3 ? 1 : 2) { base.tick(); for (int k = 0; k < 3; k++) openknxLedModule.loop(true); openknxDimmerBaseModule.loop(true); openknxDimmerHclModule.loop(true); } }
static void bus(int ko, double v, uint8_t r0 = 0, uint8_t r1 = 0, uint8_t r2 = 0) { auto &g = knx.getGroupObject(ko); g.v = v; g.raw[0] = r0 ? r0 : (uint8_t)v; g.raw[1] = r1; g.raw[2] = r2; g.init = true; openknxLedModule.processInputKo(g); openknxDimmerBaseModule.processInputKo(g); openknxDimmerHclModule.processInputKo(g); }
static std::vector<uint8_t> image;
static void chan(int c, int o, int v) { knx.par[LED_ParamBlockOffset + c * LED_ParamBlockSize + o] = v; }
static void bits(int off, uint8_t m, int sh, int v) { knx.par[off] = (knx.par[off] & ~m) | (v << sh & m); }
static void start(std::function<void()> cfg) { openknxLedModule.~LedModule(); new (&openknxLedModule) LedModule(); openknxDimmerBaseModule.~DimmerBaseModule(); new (&openknxDimmerBaseModule) DimmerBaseModule(); openknxDimmerHclModule.~DimmerHclModule(); new (&openknxDimmerHclModule) DimmerHclModule();
  std::copy(image.begin(), image.end(), knx.par.begin()); knx.go.clear(); base = Base(); std::fill(base.load, base.load + 12, 2.f); keys = 0; for (int c = 0; c < 16; c++) { chan(c, LED_CH_Lighttype, 0); }
  cfg(); openknxLedModule.setup(true); openknxDimmerHclModule.setup(true); openknxDimmerBaseModule.processAfterStartupDelay(); run(2); }
#define P(T, l, o) (LED_##T##_ParamBlockOffset + (l) * LED_##T##_ParamBlockSize + (o))
static void word(int off, int v) { knx.par[off] = v >> 8; knx.par[off + 1] = v; }
static int sc(int l, int k) { return LED_SC_KoBlockOffset + l * LED_SC_KoBlockSize + k; }
static void single() { for (int l = 0; l < 16; l++) { knx.par[P(SC, l, LED_SC_ChStatusOnOffSend)] |= LED_SC_ChStatusOnOffSendMask; knx.par[P(SC, l, LED_SC_ChDeviceProtConstCurrent)] = 10; } for (int c = 0; c < 12; c++) { chan(c, LED_CH_Lighttype, LedModule::Single); chan(c, LED_CH_SC_Light, c + 1); } }
int main(int, char **a) {
  setvbuf(stdout, nullptr, _IONBF, 0); std::ifstream f(a[1], std::ios::binary); image.assign(std::istreambuf_iterator<char>(f), {}); assert(image.size() > 10000);
  puts("0 Falsche Grundplatine (Kennung X1.14): Basis bleibt im Reset, kein SPI, Ausgaenge gesperrt, NETZ blinkt rot");
  for (int raw : {0, 2048, 4095, 1690}) { // Schaltaktor 0 V, Heizungsaktor 1,65 V, keine Basis 3,3 V, Wert in der Luecke 1,36 V
    idRaw = raw; start(single); bus(sc(0, LED_SC_KoChSwitch), 1); keys = 1; run(0.2); keys = 0; run(0.2); keys = 1 << 1; run(0.2); keys = 0; // Bus und Handbetrieb
    bool rot = false, aus = false; for (int i = 0; i < 40; i++) { run(0.05); const uint32_t c0 = Adafruit_NeoPixel::last->c[0]; if (c0 >> 16 && !(c0 & 0xFFFF)) rot = true; if (!c0) aus = true; assert(!latch && base.frames == 0 && !hw()->baseOnline()); }
    assert(rot && aus); }
  idRaw = 1309; run(6); assert(latch && hw()->baseOnline()); puts("   richtige Kennung (1,05 V): freigegeben");
  puts("0b Licht-Nummer 0 (ETS-Vorgabe), zu gross oder negativ bei jeder Lichtart: nicht zugeordnet, kein Absturz");
  { const int typ[] = {LedModule::Single, LedModule::TunableWhite, LedModule::RGB, LedModule::RGBW, LedModule::RGBTW, LedModule::CentralObject};
    const int par[] = {LED_CH_SC_Light, LED_CH_TW_Light, LED_CH_RGB_Light, LED_CH_RGBW_Light, LED_CH_RGBTW_Light, LED_CH_CO_Light};
    const int anz[] = {LED_SC_ChannelCount, LED_TW_ChannelCount, LED_RGB_ChannelCount, LED_RGBW_ChannelCount, LED_RGBTW_ChannelCount, LED_CO_ChannelCount};
    const char *name[] = {"Einzelkanal", "TW", "RGB", "RGBW", "RGBTW", "Zentralobjekt"};
    for (int t = 0; t < 6; t++) for (int falsch : {0, anz[t] + 1, 127, -1}) {
      static int T, F; T = typ[t]; F = falsch;
      start([] { const int pp[] = {LED_CH_SC_Light, LED_CH_TW_Light, LED_CH_RGB_Light, LED_CH_RGBW_Light, LED_CH_RGBTW_Light, LED_CH_CO_Light};
                 for (int c = 0; c < 16; c++) { chan(c, LED_CH_Lighttype, T); for (int o : pp) chan(c, o, (uint8_t)F); for (int o : {LED_CH_TW_Function, LED_CH_RGB_Function, LED_CH_RGBW_Function, LED_CH_RGBTW_Function}) chan(c, o, (c % 5 + 1) << 5); } });
      assert(hw() != nullptr); run(2); assert(hw()->baseOnline() && base.sum() == 0); }
    printf("   alle 6 Lichtarten mit Nummer 0, Anzahl+1, 127 und -1: gestartet, kein Ausgang zugeordnet\n"); (void)par; (void)name;
    start([] { single(); for (int c = 1; c < 16; c++) chan(c, LED_CH_SC_Light, 0); }); bus(sc(0, LED_SC_KoChSwitch), 1); run(4);
    assert(base.lvl[0] > 0); for (int c = 1; c < 12; c++) assert(base.lvl[c] == 0); puts("   gueltige Nummer neben ungueltigen: nur dieser Ausgang schaltet"); }
  puts("1 Zwoelf einzelne Kanaele: schalten, dimmen, Status");
  start(single); assert(hw()->baseOnline() && hw()->measurementValid() && base.sum() == 0);
  for (int c = 0; c < 12; c++) { bus(sc(c, LED_SC_KoChSwitch), 1); run(4); for (int i = 0; i < 12; i++) assert((base.lvl[i] > 0) == (i <= c)); assert(knx.go[sc(c, LED_SC_KoChStateOnOff)].v == 1); }
  printf("   alle ein: %.1f A, gemessen %.1f A, %.1f V\n", base.sum(), hw()->getTotalCurrent(), hw()->getVoltage(0)); assert(fabs(hw()->getTotalCurrent() - base.sum()) < 0.5 && fabs(hw()->getVoltage(0) - 24) < 0.1);
  bus(sc(3, LED_SC_KoChBrightness), 50); run(4); assert(base.lvl[3] > 500 && base.lvl[3] < 40000 && fabs(knx.go[sc(3, LED_SC_KoChBrightnessStatus)].v - 50) <= 1);
  for (int c = 0; c < 12; c++) bus(sc(c, LED_SC_KoChSwitch), 0); run(5); assert(base.sum() == 0);
  puts("2 Fronttasten: Handbetrieb"); keys = 1 << 5; for (int i = 0; i < 40; i++) { run(0.005); assert(hw()->overcurrentMask() == 0); } keys = 0; for (int i = 0; i < 200; i++) { run(0.005); assert(hw()->overcurrentMask() == 0); } assert(base.lvl[4] > 0 && base.lvl[3] == 0 && base.lvl[5] == 0); keys = 1; run(0.2); keys = 0; run(1); assert(base.sum() == 0); keys = 1 << 12; run(0.2); keys = 0; run(1); assert(base.lvl[11] > 0); keys = 1; run(.2); keys = 0; run(1); assert(base.lvl[11] == 0);
  for (int n = 0; n < 12; n++) { simMs += n; keys = 1 << 5; for (int i = 0; i < 240; i++) { if (i == 40) keys = 0; run(0.005); assert(hw()->overcurrentMask() == 0 && hw()->noLoadMask() == 0); } keys = 1; run(0.2); keys = 0; run(1); } // Einschalten ohne Fehlalarm
  puts("3 Sicherung, Kurzschluss, fehlende Lampe"); start(single); base.fuse = 4; base.load[5] = 40; base.load[7] = 0; for (int c = 0; c < 9; c++) bus(sc(c, LED_SC_KoChSwitch), 1); run(8);
  assert(hw()->fuseOpenMask() == 4 && hw()->overcurrentMask() == 1 << 5 && (hw()->noLoadMask() & (1 << 7)) && base.amp(5) == 0); assert(knx.go[DBM_KoFuseAlarm].v == 1); base.load[5] = 2; base.fuse = 0; base.load[7] = 1; run(25); assert(!hw()->overcurrentMask() && !hw()->noLoadMask() && !hw()->fuseOpenMask() && base.amp(5) > 1 && knx.go[DBM_KoFuseAlarm].v == 0);
  puts("4 Summenstrom: Begrenzung auf 40 A"); start(single); for (float &l : base.load) l = 9; for (int c = 0; c < 12; c++) bus(sc(c, LED_SC_KoChSwitch), 1); run(20); base.peak = 0; run(20); printf("   108 A Last -> %.1f A, hoechstens %.1f A\n", base.sum(), base.peak); assert(base.peak < 40.8 && base.sum() > 36); for (int c = 3; c < 12; c++) bus(sc(c, LED_SC_KoChSwitch), 0); run(60); assert(fabs(base.sum() - 27) < 0.5);
  puts("5 Netzteilschutz aus der ETS: 200 W"); start([] { single(); bits(LED_PowerSupplyProtActive, LED_PowerSupplyProtActiveMask, LED_PowerSupplyProtActiveShift, 1); knx.par[LED_PowerSupplyProtContPower] = 0; knx.par[LED_PowerSupplyProtContPower + 1] = 200; });
  for (int c = 0; c < 5; c++) bus(sc(c, LED_SC_KoChSwitch), 1); run(10); assert(knx.go[LED_KoPowerSupplyProtContCurrent].v == 1 || base.sum() * 24 <= 200); assert(base.sum() * 24 < 210); run(40); printf("   240 W Last -> %.0f W, Alarm %g/%g\n", base.sum() * 24, knx.go[LED_KoPowerSupplyProtContCurrent].v, knx.go[LED_KoPowerSupplyProtOverload].v); assert(base.sum() * 24 <= 203 && knx.go[LED_KoPowerSupplyProtOverload].v == 1);
  bus(sc(0, LED_SC_KoChSwitch), 0); bus(sc(1, LED_SC_KoChSwitch), 0); run(60); assert(fabs(base.sum() - 6) < 0.2 && knx.go[LED_KoPowerSupplyProtOverload].v == 0);
  puts("6 Grundplatine: Ausfall, gestoerte Uebertragung, Wiederkehr"); start(single); bus(sc(0, LED_SC_KoChSwitch), 1); run(4); base.power = false; run(5); assert(!hw()->baseOnline() && hw()->getTotalCurrent() == 0 && knx.go[DBM_KoBaseOnline].v == 0); base.power = true; base.flags = 0; run(12); assert(hw()->baseOnline() && base.amp(0) > 1.5); base.badCrc = true; run(0.03); base.badCrc = false; run(1); assert(hw()->baseOnline());
  puts("7 RGBW: Zuordnung, Weiss, eigene Farbe, Farbtemperatur, Szenen, Sperren"); auto rgbw = [] { for (int l = 0; l < 3; l++) for (int k = 0; k < 4; k++) { const int c = l * 4 + k; chan(c, LED_CH_Lighttype, LedModule::RGBW); chan(c, LED_CH_RGBW_Light, l + 1); chan(c, LED_CH_RGBW_Function, (k + 1) << 5); }
    knx.par[P(RGBW, 1, LED_RGBW_ChColorDay)] = 16 << 3; word(P(RGBW, 1, LED_RGBW_ChColorDayPicker), 0x00FF); knx.par[P(RGBW, 1, LED_RGBW_ChColorDayPicker) + 2] = 0; // Leuchte 2: eigene Farbe gruen
    knx.par[P(RGBW, 2, LED_RGBW_ChColorDay)] = 17 << 3; word(P(RGBW, 2, LED_RGBW_ChColorDayTemp), 3000); // Leuchte 3: Farbtemperatur
    uint8_t *z = &knx.par[P(RGBW, 0, LED_RGBW_ChSceneA_Type)]; LightChannel::SceneConfig q{}; q.funcType = 1; q.valueType = 1; q.sceneNr = 5; q.value[2] = 255; memcpy(z, &q, sizeof q); }; // Szene 5: blau
  start(rgbw); for (int l = 0; l < 3; l++) for (int k = 0; k < 4; k++) assert(openknxLedModule.getRGBWHWChannels()[l][k] == l * 4 + k);
  { auto ko = [](int l, int k) { return LED_RGBW_KoBlockOffset + l * LED_RGBW_KoBlockSize + k; }; bus(ko(0, LED_RGBW_KoChSwitch), 1); run(4); assert(base.lvl[3] > 65000 && base.lvl[0] + base.lvl[1] + base.lvl[2] == 0); // weiss = nur der Weiss-Ausgang
    bus(ko(0, LED_RGBW_KoChScene), 4); run(4); assert(base.lvl[2] > 65000 && base.lvl[0] + base.lvl[1] + base.lvl[3] < 100); bus(ko(0, LED_RGBW_KoChRGB), 0xFF8080); run(4); assert(base.lvl[0] > 1000 && base.lvl[3] > 1000 && base.lvl[1] < 700 && base.lvl[2] < 700); assert(fabs(hw()->getTotalCurrent() - base.sum()) < 0.2);
    bus(ko(1, LED_RGBW_KoChSwitch), 1); run(4); assert(base.lvl[5] > 65000 && base.lvl[4] + base.lvl[6] + base.lvl[7] < 100); bus(ko(2, LED_RGBW_KoChSwitch), 1); run(4); assert(base.lvl[8] > base.lvl[9] && base.lvl[9] > base.lvl[10] && base.lvl[11] > 1000);
    bus(ko(1, LED_RGBW_KoChLocking), 1); assert(knx.go[ko(1, LED_RGBW_KoChStateLocking)].v == 1); bus(ko(1, LED_RGBW_KoChSwitch), 0); run(4); assert(base.lvl[5] > 65000); bus(ko(1, LED_RGBW_KoChLocking), 0); assert(knx.go[ko(1, LED_RGBW_KoChStateLocking)].v == 0); bus(ko(1, LED_RGBW_KoChSwitch), 0); run(4); assert(base.lvl[5] == 0); }
  puts("8 Tunable White, RGB, RGBTW"); auto misch = [] { knx.par[P(RGB, 0, LED_RGB_ChDeviceProtConstCurrent)] = 30; knx.par[P(RGBTW, 0, LED_RGBTW_ChDeviceProtConstCurrent)] = 30; // Standard 4 A je Leuchte
    for (int c = 0; c < 4; c++) { chan(c, LED_CH_Lighttype, LedModule::TunableWhite); chan(c, LED_CH_TW_Light, c / 2 + 1); chan(c, LED_CH_TW_Function, (c % 2 + 1) << 5); }
    for (int c = 4; c < 7; c++) { chan(c, LED_CH_Lighttype, LedModule::RGB); chan(c, LED_CH_RGB_Light, 1); chan(c, LED_CH_RGB_Function, (c - 3) << 5); }
    for (int c = 7; c < 12; c++) { chan(c, LED_CH_Lighttype, LedModule::RGBTW); chan(c, LED_CH_RGBTW_Light, 1); chan(c, LED_CH_RGBTW_Function, (c - 6) << 5); } }; start(misch);
  { auto ko = [](int k) { return LED_TW_KoBlockOffset + k; }; bus(ko(LED_TW_KoChBrightness), 50); int last = 0; for (int i = 0; i < 400; i++) { run(0.01); const int s = base.lvl[0] + base.lvl[1]; if (s < last - 3 || s > 65535) { printf("   FEHLER: Einschalten nicht stetig: %d nach %d\n", s, last); assert(0); } last = s; } assert(last > 1000);
    bus(ko(LED_TW_KoChSwitch), 0); run(4); assert(base.sum() == 0); bus(ko(LED_TW_KoChSwitch), 1); run(4); bus(ko(LED_TW_KoChColorTemperature), 2700); run(4); assert(base.lvl[0] > 65000 && base.lvl[1] == 0); bus(ko(LED_TW_KoChColorTemperature), 6000); run(4); assert(base.lvl[1] > 65000 && base.lvl[0] == 0); bus(ko(LED_TW_KoChColorTemperature), 4000); run(4); assert(abs(base.lvl[0] - base.lvl[1]) < 50);
    bus(ko(LED_TW_KoChSwitchBoost), 1); run(4); assert(base.lvl[0] > 65000 && base.lvl[1] > 65000); assert(fabs(knx.go[ko(LED_TW_KoChPower)].v - 96) < 2 && fabs(knx.go[ko(LED_TW_KoChCurrent)].v - 4) < 0.1); bus(ko(LED_TW_KoChSwitchBoost), 0); bus(ko(LED_TW_KoChSwitch), 0); run(4); assert(base.sum() == 0); }
  bus(LED_RGB_KoBlockOffset, 1); run(4); assert(base.lvl[4] > 65000 && base.lvl[5] > 65000 && base.lvl[6] > 65000); bus(LED_RGB_KoBlockOffset, 0); run(4);
  { auto ko = [](int k) { return LED_RGBTW_KoBlockOffset + k; }; auto is = [](int r, int g, int b, int w, int k) { const int s[5] = {r, g, b, w, k}; for (int i = 0; i < 5; i++) if (abs(base.lvl[7 + i] - s[i]) > 1500) { printf("   FEHLER: %d %d %d %d %d\n", base.lvl[7], base.lvl[8], base.lvl[9], base.lvl[10], base.lvl[11]); return false; } return true; };
    bus(ko(LED_RGBTW_KoChSwitch), 1); run(4); assert(is(0, 0, 0, 0, 65535)); bus(ko(LED_RGBTW_KoChColorTemperature), 2700); run(4); assert(is(0, 0, 0, 65535, 0)); bus(ko(LED_RGBTW_KoChColorTemperature), 4600); run(4); assert(is(0, 0, 0, 32768, 32768));
    bus(ko(LED_RGBTW_KoChRGB), 0x00FF00); run(4); assert(is(0, 65535, 0, 0, 0)); bus(ko(LED_RGBTW_KoChColorTemperature), 6500); run(4); assert(is(0, 0, 0, 0, 65535)); bus(ko(LED_RGBTW_KoChColorTemperatureRel), 1); run(20); assert(is(0, 0, 0, 65535, 0)); bus(ko(LED_RGBTW_KoChHSV), 0x00FFFF); run(4); assert(is(65535, 0, 0, 0, 0)); bus(ko(LED_RGBTW_KoChSwitch), 0); run(4); assert(base.sum() == 0); }
  puts("   Geraeteschutz mit dem Standardwert 4 A"); start([] { single(); for (int l = 0; l < 3; l++) knx.par[P(SC, l, LED_SC_ChDeviceProtConstCurrent)] = 4; }); base.load[0] = 5; base.load[1] = 3.9f; base.load[2] = 4.2f; bus(sc(2, LED_SC_KoChSwitch), 1); bus(sc(0, LED_SC_KoChSwitch), 1); bus(sc(1, LED_SC_KoChSwitch), 1); run(8); assert(base.lvl[0] == 0 && knx.go[sc(0, LED_SC_KoChDeviceProtOverload)].sent > 0 && base.amp(1) > 3.8 && base.amp(2) > 4); run(40); assert(base.lvl[2] == 0 && base.amp(1) > 3.8); // 5 A sofort, 4,2 A nach der eingestellten Zeit, 3,9 A nie
  puts("9 Letzter Wert nach doppeltem AUS"); start([] { single(); knx.par[P(SC, 0, LED_SC_ChStartupBehavior)] |= LED_SC_ChStartupBehaviorMask; }); bus(sc(0, LED_SC_KoChBrightness), 60); run(4); { const int v = base.lvl[0]; for (int i = 0; i < 2; i++) { bus(sc(0, LED_SC_KoChSwitch), 0); run(4); } assert(base.lvl[0] == 0); bus(sc(0, LED_SC_KoChSwitch), 1); run(4); if (base.lvl[0] != v) printf("   FEHLER: %d statt %d\n", base.lvl[0], v); assert(base.lvl[0] == v); }
  puts("10 HCL: Kurve auf TW 1 und RGBTW 1, Pause bei Handbedienung"); start([&] { misch(); for (int r : {0, 8}) { knx.par[HCZ_Row1Master + 2 * r] = 1; knx.par[HCZ_Row1Axes + 2 * r] = 0x80 | 1 << HCZ_Row1PauseShift; } }); hclKelvin = 3000; hclBright = 40; hcl = true; run(3); assert(base.sum() == 0);
  bus(LED_TW_KoBlockOffset, 1); bus(LED_RGBTW_KoBlockOffset, 1); run(6); { const int w = base.lvl[0], h = base.lvl[10]; assert(w > 3000 && w < 40000 && base.lvl[1] == 0 && h > 3000 && base.lvl[7] + base.lvl[8] + base.lvl[9] == 0); hclKelvin = 5000; hclBright = 80; run(6); assert(base.lvl[1] > w && base.lvl[0] == 0 && base.lvl[11] > base.lvl[10]);
    bus(LED_RGBTW_KoBlockOffset + LED_RGBTW_KoChNight, 1); run(6); assert(base.lvl[10] > 0 && base.lvl[7] == 0); bus(LED_RGBTW_KoBlockOffset + LED_RGBTW_KoChNight, 0); bus(LED_TW_KoBlockOffset + LED_TW_KoChColorTemperature, 3000); run(6); assert(base.lvl[1] == 0 && knx.go[HCZ_KoRow1Active].v == 0); hclKelvin = 4900; run(6); assert(base.lvl[1] == 0);
    bus(LED_TW_KoBlockOffset, 0); run(6); assert(knx.go[HCZ_KoRow1Active].v == 1); bus(LED_TW_KoBlockOffset, 1); run(6); assert(base.lvl[1] > base.lvl[0]); } hcl = false;
  puts("11 Speichern der Zaehler"); { openknx.flash = {}; openknxDimmerBaseModule.writeFlash(); auto d = openknx.flash.d; assert(d.size() == openknxDimmerBaseModule.flashSize()); openknxDimmerBaseModule.readFlash(d.data(), d.size()); openknx.flash.d.clear(); openknxDimmerBaseModule.writeFlash(); assert(openknx.flash.d == d); }
  puts("12 Zufallsbedienung"); srand(5); for (int r = 0; r < 25; r++) { start([] { for (int c = 0; c < 12; c++) { chan(c, LED_CH_Lighttype, rand() % 6); chan(c, LED_CH_SC_Light, rand() % 16 + 1); chan(c, LED_CH_TW_Light, rand() % 8 + 1); chan(c, LED_CH_RGB_Light, rand() % 5 + 1); chan(c, LED_CH_RGBW_Light, rand() % 4 + 1); chan(c, LED_CH_RGBTW_Light, rand() % 3 + 1); for (int o : {LED_CH_TW_Function, LED_CH_RGB_Function, LED_CH_RGBW_Function, LED_CH_RGBTW_Function}) chan(c, o, rand() % 6 << 5); } bits(LED_PowerSupplyProtActive, LED_PowerSupplyProtActiveMask, LED_PowerSupplyProtActiveShift, rand() % 2); });
    for (int i = 0; i < 300; i++) { bus(20 + rand() % 2320, rand() % 3 ? rand() % 101 : rand() % 7000, rand(), rand(), rand()); if (rand() % 20 == 0) base.load[rand() % 12] = rand() % 15; if (rand() % 40 == 0) base.fuse ^= 1 << rand() % 12; if (rand() % 60 == 0) base.power = !base.power; keys = rand() % 15 ? 0 : 1 << rand() % 13; run((rand() % 200) / 1000.); assert(base.sum() < 200); } openknxLedModule.processCommand("led info", false); openknxLedModule.processCommand("led base", false); openknxDimmerBaseModule.processCommand("base counters", false); }
  puts("LED-Dimmer: Probelauf bestanden"); }
