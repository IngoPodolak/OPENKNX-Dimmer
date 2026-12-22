#pragma once
// Zusatzobjekte der Dimmer-Basis: Sicherungs- und Stromalarme, Strom je Kanal, Energiezähler, Betriebsstunden.
// Gehört zur Applikation LedDimmerCV12 (Modul DBM in DimmerBase.share.xml / DimmerBase.templ.xml).
#include "DimmerPowerGuard.h"
#include "OpenKNX.h"
#include "LedModule.h"

#ifdef LEDMODULE_DIMMER_BASEMCU

class DimmerBaseModule : public OpenKNX::Module
{
  public:
    const std::string name() override { return "DimmerBase"; }
    const std::string version() override { return "0.1"; }

    void loop(bool configured) override;
    void processInputKo(GroupObject &ko) override;
    void processAfterStartupDelay() override;

    uint16_t flashSize() override;
    void writeFlash() override;
    void readFlash(const uint8_t *data, const uint16_t size) override;

    void showHelp() override;
    bool processCommand(const std::string cmd, bool diagnoseKo) override;

  private:
    static const uint8_t CHANNELS = DBM_ChannelCount;
    HWDimmerBaseMCU *dimmer();
    void processAlarms(HWDimmerBaseMCU *hw, bool cyclic);
    void processChannels(HWDimmerBaseMCU *hw, uint32_t elapsedMs);
    void processEnergy(HWDimmerBaseMCU *hw, uint32_t elapsedMs);
    void processPowerGuard(HWDimmerBaseMCU *hw);

    uint32_t _lastRun = 0;
    bool _started = false;

    // alarms
    bool _sentOnline = false;
    uint16_t _sentFuse = 0;
    uint16_t _sentNoCurrent = 0;
    bool _alarmPrimed = false;
    uint32_t _alarmCyclicTimer = 0;

    // current per channel
    float _sentCurrent[CHANNELS] = {0};
    uint32_t _currentCyclicTimer[CHANNELS] = {0};
    bool _currentPrimed[CHANNELS] = {false};

    // operating time per channel (seconds with the output on), persistent
    uint32_t _onSeconds[CHANNELS] = {0};
    uint16_t _onMillis[CHANNELS] = {0};
    uint16_t _sentHours[CHANNELS] = {0};
    bool _hoursPrimed[CHANNELS] = {false};

    // energy, persistent: whole Wh plus remainder in mWs
    uint32_t _energyWh = 0;
    float _energyRestWs = 0.0f;
    uint32_t _energyCyclicTimer = 0;
    bool _energyPrimed = false;

    DimmerPowerGuard _guard;
    int8_t _sentCont = -1, _sentOver = -1;

    float _sentDriverVoltage = -1.0f;
};

extern DimmerBaseModule openknxDimmerBaseModule;

#endif
