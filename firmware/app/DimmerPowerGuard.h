#pragma once
// Netzteilschutz (Seite "Netzteilschutz" in der ETS), reine Logik, läuft auch im Rechnertest.
//   Dauerleistung überschritten  -> Alarm "Dauerlast"
//   länger als die Überlastdauer, oder 1 s lang über Dauerleistung + Überlast -> Alarm "Maximallast"
//   mit "Schutzabschaltung" werden dann alle Kanäle gemeinsam bis zur Dauerleistung heruntergedimmt (statt sie
//   auszuschalten); der Alarm endet, wenn wieder ungedimmt Platz ist.
#include <stdint.h>

struct DimmerPowerGuard
{
    bool cont = false, over = false;

    // watt: gemessene Gesamtleistung, scale: aktueller gemeinsamer Dimmfaktor (1 = ungedimmt)
    // Ergebnis: Grenze in W, 0 = keine
    float step(uint32_t now, float watt, float scale, float contW, float overPercent, uint32_t overMs, bool protect)
    {
        if (contW <= 0)
        {
            cont = over = false;
            return 0;
        }
        cont = watt > (cont ? contW * 0.95f : contW);
        if (!_primed || watt <= contW) _contSince = now;
        if (!_primed || watt <= contW * (1.0f + overPercent / 100.0f)) _hardSince = now;
        _primed = true;
        if (!over)
            over = now - _hardSince >= 1000 || (watt > contW && now - _contSince >= overMs);
        else if (protect ? (scale >= 1.0f && watt <= contW) : watt <= contW * 0.95f)
            over = false;
        return over && protect ? contW : 0;
    }

  private:
    uint32_t _contSince = 0, _hardSince = 0;
    bool _primed = false;
};
