#pragma once
// Kennung der Grundplatine (X1 Pin 14, BASE_ID) – gemeinsam für alle Geräte der Familie, nur Rechenlogik.
//
// Auf der Front zieht ein Pull-up 10 kΩ nach 3,3 V, auf der Basis liegt ein Widerstand nach GND:
//   Schaltaktor 0 Ω → 0 V · Dimmer 4,7 kΩ → 1,05 V · Heizungsaktor 10 kΩ → 1,65 V · keine Basis → 3,3 V
// Der ADC des RP2040 misst gegen dieselbe 3,3-V-Schiene (verhältnisrichtig). Fenster je Basis ±0,25 V und mehr,
// dazwischen Lücken: ein Wert in einer Lücke gilt als "unbekannt", nie als falsche Basis.
//
// Ablauf: Eine "Runde" sind mehrere Einzelmessungen kurz hintereinander; gewertet wird ihr Median (einzelne Ausreißer
// fallen heraus). Erst wenn RUNDEN Runden in Folge dieselbe Basis ergeben, ist entschieden. Bis dahin und solange die
// Basis nicht passt, bleiben alle Ausgänge gesperrt. Ergibt die Prüfung später RUNDEN-mal in Folge die richtige Basis
// (z. B. weil die erste Messung gestört war), wird freigegeben. Einmal freigegeben, bleibt es dabei.
#include <stdint.h>

namespace BasisKennung
{
    enum class Basis : uint8_t
    {
        Schaltaktor,
        Dimmer,
        Heizungsaktor,
        Offen,     // keine Basis gesteckt
        Unbekannt  // Wert zwischen den Fenstern
    };

    struct Fenster
    {
        Basis basis;
        float von, bis; // V
    };
    // Sollwerte 0 / 1,055 / 1,65 / 3,3 V
    static const Fenster FENSTER[] = {
        {Basis::Schaltaktor, -1.0f, 0.45f},
        {Basis::Dimmer, 0.75f, 1.32f},
        {Basis::Heizungsaktor, 1.40f, 1.95f},
        {Basis::Offen, 2.85f, 9.9f},
    };

    inline Basis einordnen(float volt)
    {
        for (const Fenster &f : FENSTER)
            if (volt >= f.von && volt <= f.bis) return f.basis;
        return Basis::Unbekannt;
    }

    inline const char *name(Basis b)
    {
        switch (b)
        {
            case Basis::Schaltaktor: return "Schaltaktor (0 V)";
            case Basis::Dimmer: return "Dimmer (1,05 V)";
            case Basis::Heizungsaktor: return "Heizungsaktor (1,65 V)";
            case Basis::Offen: return "keine Basis (3,3 V)";
            default: return "unbekannt";
        }
    }

    // Median ohne Bibliothek (kleine Felder, Einfügesortierung einer Kopie)
    inline float median(const float *werte, uint8_t n)
    {
        float a[32];
        if (n > 32) n = 32;
        for (uint8_t i = 0; i < n; i++)
        {
            float v = werte[i];
            int8_t j = (int8_t)i - 1;
            while (j >= 0 && a[j] > v) { a[j + 1] = a[j]; j--; }
            a[j + 1] = v;
        }
        return n ? (n & 1 ? a[n / 2] : 0.5f * (a[n / 2 - 1] + a[n / 2])) : 99.0f;
    }

    class Pruefung
    {
      public:
        static const uint8_t RUNDEN = 3;       // gleiche Runden in Folge für eine Entscheidung
        static const uint8_t MESSUNGEN = 16;   // Einzelmessungen je Runde

        explicit Pruefung(Basis soll) : _soll(soll) {}

        // eine Runde auswerten (n Einzelmessungen in Volt)
        void runde(const float *werte, uint8_t n)
        {
            if (_frei) return;
            _volt = median(werte, n);
            const Basis b = einordnen(_volt);
            _gleich = (b == _letzte && _runden) ? (uint8_t)(_gleich + 1) : 1;
            _letzte = b;
            if (_runden < 255) _runden++;
            if (_gleich < RUNDEN) return;
            _erkannt = b;
            _entschieden = true;
            if (b == _soll) _frei = true;
        }

        bool freigegeben() const { return _frei; }       // Ausgänge dürfen arbeiten
        // Fehler, der gemeldet werden muss: entschieden und falsch, oder nach vielen Runden noch ohne Entscheidung
        bool fehler() const { return !_frei && (_entschieden || _runden >= 10); }
        bool entschieden() const { return _entschieden; }
        Basis erkannt() const { return _entschieden ? _erkannt : Basis::Unbekannt; }
        Basis soll() const { return _soll; }
        float volt() const { return _volt; }               // Median der letzten Runde
        uint8_t runden() const { return _runden; }

      private:
        Basis _soll;
        Basis _letzte = Basis::Unbekannt, _erkannt = Basis::Unbekannt;
        uint8_t _gleich = 0, _runden = 0;
        bool _entschieden = false, _frei = false;
        float _volt = 0;
    };
} // namespace BasisKennung
