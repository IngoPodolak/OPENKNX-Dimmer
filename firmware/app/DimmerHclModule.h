#pragma once
// HCL-Zuordnung: verbindet die Tunable-White- und RGBTW-Kanäle des Dimmers mit den Lichtmanagern
// des universellen OpenKNX-Moduls OFM-LightManager (Modul HCZ in DimmerHcl.share.xml).
// Die HCL-Kurven selbst (Tabellen, Astro, Außenfühler, Master/Slave über externe Eingänge)
// rechnet der LightManager; hier werden nur dessen Werte auf die Kanäle gelegt.
#include "OpenKNX.h"
#include "LedModule.h"

class DimmerHclModule : public OpenKNX::Module
{
  public:
    const std::string name() override { return "DimmerHcl"; }
    const std::string version() override { return "0.1"; }

    void setup(bool configured) override;
    void loop(bool configured) override;
    void processInputKo(GroupObject &ko) override;
    void showHelp() override;
    bool processCommand(const std::string cmd, bool diagnoseKo) override;

  private:
    static const uint8_t ROWS = LED_TW_ChannelCount + LED_RGBTW_ChannelCount; // 8 TW + 3 RGBTW
    static const uint16_t UPDATE_MS = 1000;

    struct Row
    {
        uint8_t master = 0;    // 0 = kein Lichtmanager, sonst 1..16
        bool brightness = false; // Wirkung: zusätzlich Helligkeit
        uint8_t pauseMode = 0; // 0 weiter, 1 bis Ausschalten, 2 bis KO
        bool paused = false;
        bool wasOn = false;
        uint16_t sentKelvin = 0;
        uint8_t sentBrightness = 0xFF;
    };

    Row _rows[ROWS];
    uint32_t _lastUpdate = 0;

    bool isTw(uint8_t row) const { return row < LED_TW_ChannelCount; }
    LightChannel *lightChannel(uint8_t row);
    bool channelOn(uint8_t row);
    bool masterValue(uint8_t master, uint16_t &kelvin, uint8_t &brightness);
    void apply(uint8_t row, bool force, bool switchedOn);
    void setPaused(uint8_t row, bool paused, const char *reason);
    int8_t rowForLedKo(uint16_t asap, uint8_t &relKo);
};

extern DimmerHclModule openknxDimmerHclModule;
