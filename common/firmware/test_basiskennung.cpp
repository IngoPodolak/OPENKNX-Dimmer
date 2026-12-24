// Rechnertest der gemeinsamen Prüfung der Basis-Kennung (common/firmware/BasisKennung.h)
//   g++ -std=c++17 -Icommon/firmware common/firmware/test_basiskennung.cpp -o t && ./t
#include "BasisKennung.h"
#include <cassert>
#include <cmath>
#include <cstdio>
#include <random>
using namespace BasisKennung;

static std::mt19937 rng(1);

// eine Runde mit Rauschen (sigma) und gelegentlichen Ausreißern (Anteil p)
static void runde(Pruefung &p, float volt, float sigma = 0.01f, float ausreisser = 0.0f)
{
    std::normal_distribution<float> n(0, sigma);
    std::uniform_real_distribution<float> u(0, 1), w(0, 3.3f);
    float v[Pruefung::MESSUNGEN];
    for (float &x : v) x = u(rng) < ausreisser ? w(rng) : volt + n(rng);
    p.runde(v, Pruefung::MESSUNGEN);
}

// Spannung am Eingang für Basis-Widerstand r (Ohm), Pull-up 10 kΩ, mit Toleranzen
static float teiler(float r, float tolR, float tolPull, float adcFehler)
{
    const float rr = r * (1 + tolR), rp = 10000 * (1 + tolPull);
    return 3.3f * rr / (rr + rp) + adcFehler;
}

int main()
{
    // 1. Einordnung der Sollwerte
    assert(einordnen(0.0f) == Basis::Schaltaktor);
    assert(einordnen(1.055f) == Basis::Dimmer);
    assert(einordnen(1.65f) == Basis::Heizungsaktor);
    assert(einordnen(3.3f) == Basis::Offen);
    assert(einordnen(1.36f) == Basis::Unbekannt && einordnen(2.4f) == Basis::Unbekannt && einordnen(0.6f) == Basis::Unbekannt);

    // 2. ungünstigste Bauteiltoleranzen: Widerstände ±1 %, ADC ±60 mV -> bleibt im richtigen Fenster
    for (float tr : {-0.01f, 0.01f})
        for (float tp : {-0.01f, 0.01f})
            for (float ad : {-0.06f, 0.06f})
            {
                assert(einordnen(teiler(0.05f, tr, tp, ad)) == Basis::Schaltaktor);   // 0 Ω plus Leitung
                assert(einordnen(teiler(4700, tr, tp, ad)) == Basis::Dimmer);
                assert(einordnen(teiler(10000, tr, tp, ad)) == Basis::Heizungsaktor);
                assert(einordnen(3.3f + ad) == Basis::Offen);
            }

    // 3. Median: 7 von 16 Einzelwerten gestört -> Ergebnis bleibt richtig
    {
        float v[16];
        for (int i = 0; i < 16; i++) v[i] = i < 7 ? 3.3f : 1.65f;
        assert(fabsf(median(v, 16) - 1.65f) < 1e-6f);
    }

    // 4. richtige Basis: frei nach genau 3 Runden, vorher gesperrt
    for (Basis soll : {Basis::Schaltaktor, Basis::Dimmer, Basis::Heizungsaktor})
    {
        const float u = soll == Basis::Schaltaktor ? 0.0f : soll == Basis::Dimmer ? 1.055f : 1.65f;
        Pruefung p(soll);
        runde(p, u); assert(!p.freigegeben() && !p.fehler());
        runde(p, u); assert(!p.freigegeben());
        runde(p, u); assert(p.freigegeben() && !p.fehler() && p.erkannt() == soll);
    }

    // 5. jede falsche Basis (und keine Basis) sperrt und meldet den Fehler – alle Kombinationen
    const Basis alle[] = {Basis::Schaltaktor, Basis::Dimmer, Basis::Heizungsaktor, Basis::Offen};
    const float spannung[] = {0.0f, 1.055f, 1.65f, 3.3f};
    for (int s = 0; s < 3; s++)
        for (int i = 0; i < 4; i++)
        {
            if (alle[i] == alle[s]) continue;
            Pruefung p(alle[s]);
            for (int k = 0; k < 50; k++) runde(p, spannung[i], 0.02f, 0.2f);
            assert(!p.freigegeben() && p.fehler() && p.erkannt() == alle[i]);
        }

    // 6. Störung: einzelne Runde völlig daneben (z. B. Einschwingen) -> richtige Basis wird trotzdem frei
    {
        Pruefung p(Basis::Dimmer);
        runde(p, 3.3f); runde(p, 1.055f); runde(p, 1.055f); assert(!p.freigegeben());
        runde(p, 1.055f); assert(p.freigegeben());
    }

    // 7. Erste Entscheidung falsch (z. B. Versorgung noch nicht oben), danach richtig -> wird frei
    {
        Pruefung p(Basis::Heizungsaktor);
        for (int k = 0; k < 3; k++) runde(p, 3.3f);
        assert(p.fehler() && !p.freigegeben());
        for (int k = 0; k < 3; k++) runde(p, 1.65f);
        assert(p.freigegeben() && !p.fehler());
    }

    // 8. Wert in der Lücke zwischen Dimmer und Heizungsaktor: nie frei, Fehler nach 3 gleichen Runden
    {
        Pruefung p(Basis::Heizungsaktor);
        for (int k = 0; k < 3; k++) runde(p, 1.36f, 0.002f);
        assert(!p.freigegeben() && p.fehler() && p.erkannt() == Basis::Unbekannt);
    }
    // 8b. Werte springen zwischen den Fenstern (Wackelkontakt): keine Entscheidung, nach 10 Runden Fehler
    {
        Pruefung p(Basis::Heizungsaktor);
        for (int k = 0; k < 9; k++) runde(p, k & 1 ? 1.65f : 3.3f, 0.002f);
        assert(!p.freigegeben() && !p.fehler());
        runde(p, 3.3f, 0.002f);
        assert(!p.freigegeben() && p.fehler());
    }

    // 9. Dauertest: richtige Basis mit starkem Rauschen und 30 % Ausreißern wird in höchstens 10 Runden frei,
    //    falsche Basis mit denselben Störungen nie
    int maxRunden = 0;
    for (int k = 0; k < 2000; k++)
    {
        Pruefung p(Basis::Dimmer);
        int n = 0;
        while (!p.freigegeben() && n < 50) { runde(p, 1.055f, 0.03f, 0.3f); n++; }
        assert(p.freigegeben());
        if (n > maxRunden) maxRunden = n;
        Pruefung q(Basis::Dimmer);
        for (int j = 0; j < 50; j++) runde(q, 1.65f, 0.03f, 0.3f);
        assert(!q.freigegeben());
    }
    assert(maxRunden <= 10);
    printf("BasisKennung: alle Tests bestanden (richtige Basis spaetestens nach %d Runden frei)\n", maxRunden);
    return 0;
}
