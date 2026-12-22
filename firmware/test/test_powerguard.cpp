// Netzteilschutz mit der Regelung der gemeinsamen Dimmung (BaseBoardProtocol.h) im Verbund:
//   g++ -std=c++17 -Iapp -I<OFM-LedModule>/src/HWDimmer test/test_powerguard.cpp -o t && ./t
#include "BaseBoardProtocol.h"
#include "DimmerPowerGuard.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <initializer_list>
int main() {
  for (bool protect : {true, false}) {
    DimmerPowerGuard g; float scale = 1, filtered = 0, limit = 0, load = 90; uint32_t t = 4294960000u; double tOver = -1; float peakAfter = 0;
    auto run = [&](double s) { for (int i = 0; i < s * 20; i++, t += 50) { filtered += 0.6f * (load * scale - filtered); scale = BaseBoard::nextTotalScale(scale, filtered / 24, limit > 0 ? std::fmin(40.0f, limit / 24) : 40.0f);
        if (i % 5 == 0) { const bool was = g.over; limit = g.step(t, filtered, scale, 100, 10, 30000, protect); if (g.over && !was) tOver = i / 20.0; } } };
    run(60); assert(!g.cont && !g.over && scale == 1);                       // 90 W: alles in Ordnung
    load = 105; run(25); assert(g.cont && !g.over && scale == 1);             // 5 % Überlast ist 30 s lang erlaubt
    run(10); assert(g.over); if (protect) { run(20); assert(filtered <= 100.5 && filtered > 90); } else assert(scale == 1);
    load = 60; run(60); assert(!g.over && !g.cont && scale == 1);             // Last weg: Alarm aus, wieder ungedimmt
    load = 200; run(0.6); assert(!g.over); run(1); assert(g.over); run(5); if (protect) assert(filtered <= 100.5); load = 90; run(120); assert(!g.over && scale == 1);
    for (int i = 0; i < 50; i++) { load = 130; run(0.5); load = 50; run(0.5); } assert(!g.over);  // kurze Spitzen zählen nicht
  }
  { DimmerPowerGuard h; assert(h.step(900000, 105, 1, 100, 10, 30000, true) == 0 && !h.over); } // Start mit leichter Überlast
  DimmerPowerGuard g; assert(g.step(1, 500, 1, 0, 10, 1000, true) == 0 && !g.over);
  puts("Netzteilschutz: alle Tests bestanden"); }
