#pragma once
// Protokoll zwischen Controllerfront (SPI-Master) und Basis-Controller STM32G0B1 (SPI-Slave, Modus 0, NSS = CS).
// Ein Rahmen = BASIS_FRAME_BYTES Bytes in beide Richtungen gleichzeitig. Die Antwort gehört zum Zustand vor dem Rahmen.
// Reines C ohne Abhängigkeiten: wird von der Basis-Firmware, der Front-Firmware und dem Rechnertest benutzt.
#include <stdint.h>
#include <string.h>

#ifdef __cplusplus
extern "C" {
#endif

#define BASIS_CHANNELS 12
#define BASIS_FRAME_BYTES 48
#define BASIS_MAGIC_CMD 0xA5
#define BASIS_MAGIC_STATUS 0x5A
#define BASIS_PROTOCOL_VERSION 1
#define BASIS_FIRMWARE_VERSION 0x0100 // Stand der Basis-Firmware; die Front spielt ihre mitgelieferte Fassung auf, wenn die Basis eine andere meldet

// Befehl (Front -> Basis)
#define BASIS_CMD_ENABLE 0x01       // Treiber freigeben (ohne dieses Bit bleiben alle Kanäle aus)
#define BASIS_CMD_OC_TRANSPARENT 0x02 // Überstromabschaltung nicht verriegeln (Prüfbetrieb zur Kurzschlusserkennung)

// Status (Basis -> Front)
#define BASIS_ST_OUTPUTS_ON 0x01    // Treiber sind freigegeben
#define BASIS_ST_ADC_VALID 0x02     // Messwerte sind gültig (mindestens ein Mittelungsfenster)
#define BASIS_ST_TIMEOUT 0x04       // seit dem letzten Rahmen hatte die Basis wegen Zeitüberschreitung abgeschaltet
#define BASIS_ST_WATCHDOG 0x08      // letzter Neustart durch den Wächter
#define BASIS_ST_BAD_FRAME 0x10     // der vorige Rahmen war ungültig (Prüfsumme)

#define BASIS_ADC_V24 12
#define BASIS_ADC_NTC 13
#define BASIS_ADC_V12 14
#define BASIS_ADC_COUNT 15

typedef struct
{
    uint8_t magic;                   // BASIS_MAGIC_CMD
    uint8_t flags;                   // BASIS_CMD_*
    uint8_t sequence;                // läuft mit jedem Rahmen hoch
    uint8_t ocResetCounter;          // jede Änderung löst einen Rücksetzimpuls der Überstromabschaltung aus
    uint16_t pwmFrequency;           // Hz, 100..2000
    uint16_t level[BASIS_CHANNELS];  // 0..65535 je Kanal
    uint8_t reserved[16];
    uint16_t crc;
} __attribute__((packed)) BasisCommand;

typedef struct
{
    uint8_t magic;                   // BASIS_MAGIC_STATUS
    uint8_t flags;                   // BASIS_ST_*
    uint8_t sequence;                // Folgenummer des zuletzt angenommenen Befehls
    uint8_t protocolVersion;
    uint16_t firmwareVersion;        // 0x0102 = 1.2
    uint16_t fuseOpen;               // Bit n = Sicherung Kanal n+1 offen (Rohwert, ungefiltert)
    uint16_t adc[BASIS_ADC_COUNT];   // Mittelwert, 16 bit linksbündig (0..65520 = 0..Uref 2,5 V); 0..11 Strom Kanal 1..12
    uint16_t pwmFrequency;           // tatsächlich eingestellte Frequenz in Hz
    uint8_t reserved[6];
    uint16_t crc;
} __attribute__((packed)) BasisStatus;

// CRC-16/CCITT-FALSE über alle Bytes vor dem CRC-Feld
static inline uint16_t basisCrc16(const uint8_t *data, uint16_t length)
{
    uint16_t crc = 0xFFFF;
    for (uint16_t i = 0; i < length; i++)
    {
        crc ^= (uint16_t)data[i] << 8;
        for (uint8_t b = 0; b < 8; b++)
            crc = (crc & 0x8000) ? (uint16_t)((crc << 1) ^ 0x1021) : (uint16_t)(crc << 1);
    }
    return crc;
}

static inline void basisSealCommand(BasisCommand *c)
{
    c->magic = BASIS_MAGIC_CMD;
    c->crc = basisCrc16((const uint8_t *)c, BASIS_FRAME_BYTES - 2);
}

static inline int basisCommandValid(const BasisCommand *c)
{
    return c->magic == BASIS_MAGIC_CMD && c->crc == basisCrc16((const uint8_t *)c, BASIS_FRAME_BYTES - 2);
}

static inline void basisSealStatus(BasisStatus *s)
{
    s->magic = BASIS_MAGIC_STATUS;
    s->protocolVersion = BASIS_PROTOCOL_VERSION;
    s->crc = basisCrc16((const uint8_t *)s, BASIS_FRAME_BYTES - 2);
}

static inline int basisStatusValid(const BasisStatus *s)
{
    return s->magic == BASIS_MAGIC_STATUS && s->crc == basisCrc16((const uint8_t *)s, BASIS_FRAME_BYTES - 2);
}

// ---- PWM-Einteilung: Zeitgebertakt 64 MHz, volle 16 bit, sobald es die Frequenz erlaubt
typedef struct
{
    uint16_t prescaler; // PSC
    uint32_t period;    // Zählschritte je Periode (ARR + 1), höchstens 65535
    uint16_t actualHz;
} BasisPwmTiming;

static inline BasisPwmTiming basisPwmTiming(uint16_t hz)
{
    BasisPwmTiming t;
    if (hz < 100) hz = 100;
    if (hz > 2000) hz = 2000;
    uint32_t total = 64000000UL / hz;                   // Takte je Periode
    uint32_t div = (total + 65534UL) / 65535UL;         // kleinster Teiler, mit dem die Periode in 16 bit passt (höchstens 65535,
                                                        // damit auch "dauernd an" als Vergleichswert in 16 bit passt)
    t.prescaler = (uint16_t)(div - 1);
    t.period = total / div;
    t.actualHz = (uint16_t)((64000000UL / div + t.period / 2) / t.period);
    return t;
}

// Dimmwert 0..65535 -> Einschaltdauer in Zählschritten (0 = aus, period = dauernd an)
static inline uint32_t basisPwmCompare(uint16_t level, uint32_t period)
{
    return (uint32_t)(((uint64_t)level * period + 32767U) / 65535U);
}

#ifdef __cplusplus
}
static_assert(sizeof(BasisCommand) == BASIS_FRAME_BYTES, "BasisCommand size");
static_assert(sizeof(BasisStatus) == BASIS_FRAME_BYTES, "BasisStatus size");
#else
_Static_assert(sizeof(BasisCommand) == BASIS_FRAME_BYTES, "BasisCommand size");
_Static_assert(sizeof(BasisStatus) == BASIS_FRAME_BYTES, "BasisStatus size");
#endif
