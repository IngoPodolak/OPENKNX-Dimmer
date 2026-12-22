#include "DimmerBaseModule.h"

#ifdef LEDMODULE_DIMMER_BASEMCU

    #define DBM_FLASH_VERSION 1
    #define DBM_RUN_INTERVAL 250 // ms

HWDimmerBaseMCU *DimmerBaseModule::dimmer()
{
    return static_cast<HWDimmerBaseMCU *>(openknxLedModule.getDimmer());
}

void DimmerBaseModule::processAfterStartupDelay()
{
    _started = true;
}

void DimmerBaseModule::loop(bool configured)
{
    if (!configured || !_started)
        return;

    uint32_t now = millis();
    uint32_t elapsed = now - _lastRun;
    if (elapsed < DBM_RUN_INTERVAL)
        return;
    _lastRun = now;
    if (elapsed > 5000)
        elapsed = DBM_RUN_INTERVAL; // first run or a long blocking operation: do not count that time

    HWDimmerBaseMCU *hw = dimmer();
    if (hw == nullptr)
        return;

    bool cyclic = false;
    if (ParamDBM_AlarmCyclicTimeMS > 0 && delayCheck(_alarmCyclicTimer, ParamDBM_AlarmCyclicTimeMS))
    {
        cyclic = true;
        _alarmCyclicTimer = delayTimerInit();
    }

    processAlarms(hw, cyclic);
    processChannels(hw, elapsed);
    processEnergy(hw, elapsed);
    processPowerGuard(hw);

    if (ParamDBM_DriverVoltageSend && hw->measurementValid())
    {
        float v = hw->driverVoltage();
        if (_sentDriverVoltage < 0.0f || fabsf(v - _sentDriverVoltage) >= 0.3f)
        {
            _sentDriverVoltage = v;
            KoDBM_DriverVoltage.value(v, DPT_Value_Electric_Potential);
        }
    }
}

void DimmerBaseModule::processAlarms(HWDimmerBaseMCU *hw, bool cyclic)
{
    bool online = hw->baseOnline();
    uint16_t fuse = online ? hw->fuseOpenMask() : 0;
    uint16_t noCurrent = online ? hw->noLoadMask() : 0;
    bool first = !_alarmPrimed;
    _alarmPrimed = true;

    if (ParamDBM_AlarmSend)
    {
        if (first || cyclic || online != _sentOnline)
            KoDBM_BaseOnline.value(online, DPT_Bool);
        if (first || cyclic || (fuse != 0) != (_sentFuse != 0))
            KoDBM_FuseAlarm.value(fuse != 0, DPT_Alarm);
        if (first || cyclic || (noCurrent != 0) != (_sentNoCurrent != 0))
            KoDBM_NoCurrentAlarm.value(noCurrent != 0, DPT_Alarm);
    }

    for (uint8_t _channelIndex = 0; _channelIndex < CHANNELS; _channelIndex++)
    {
        if (!ParamDBM_ChAlarm)
            continue;
        bool f = (fuse >> _channelIndex) & 1;
        bool n = (noCurrent >> _channelIndex) & 1;
        if (first || cyclic || f != (bool)((_sentFuse >> _channelIndex) & 1))
            KoDBM_ChFuseAlarm.value(f, DPT_Alarm);
        if (first || cyclic || n != (bool)((_sentNoCurrent >> _channelIndex) & 1))
            KoDBM_ChNoCurrentAlarm.value(n, DPT_Alarm);
    }

    _sentOnline = online;
    _sentFuse = fuse;
    _sentNoCurrent = noCurrent;
}

void DimmerBaseModule::processChannels(HWDimmerBaseMCU *hw, uint32_t elapsedMs)
{
    for (uint8_t _channelIndex = 0; _channelIndex < CHANNELS; _channelIndex++)
    {
        // operating time: counted while the output is driven and the base is powered
        if (hw->baseOnline() && hw->outputLevel(_channelIndex) > 0)
        {
            uint32_t ms = _onMillis[_channelIndex] + elapsedMs;
            _onSeconds[_channelIndex] += ms / 1000;
            _onMillis[_channelIndex] = ms % 1000;
        }
        if (ParamDBM_ChHoursSend)
        {
            uint32_t hours = _onSeconds[_channelIndex] / 3600;
            uint16_t h = hours > 65535 ? 65535 : (uint16_t)hours;
            if (!_hoursPrimed[_channelIndex] || h != _sentHours[_channelIndex])
            {
                _hoursPrimed[_channelIndex] = true;
                _sentHours[_channelIndex] = h;
                KoDBM_ChHours.value(h, DPT_TimePeriodHrs);
            }
        }

        if (ParamDBM_ChCurrentSend && hw->measurementValid())
        {
            float amp = hw->getCurrent(_channelIndex);
            float minChange = (float)ParamDBM_ChCurrentMinChange / 1000.0f;
            bool cyclic = ParamDBM_ChCurrentCyclicTimeMS > 0 && delayCheck(_currentCyclicTimer[_channelIndex], ParamDBM_ChCurrentCyclicTimeMS);
            bool changed = fabsf(amp - _sentCurrent[_channelIndex]) >= minChange || (amp == 0.0f && _sentCurrent[_channelIndex] != 0.0f);
            if (!_currentPrimed[_channelIndex] || cyclic || changed)
            {
                _currentPrimed[_channelIndex] = true;
                _sentCurrent[_channelIndex] = amp;
                _currentCyclicTimer[_channelIndex] = delayTimerInit();
                KoDBM_ChCurrent.value(amp, DPT_Value_Electric_Current);
            }
        }
    }
}

void DimmerBaseModule::processEnergy(HWDimmerBaseMCU *hw, uint32_t elapsedMs)
{
    if (hw->measurementValid())
    {
        _energyRestWs += hw->getTotalPower() * (float)elapsedMs / 1000.0f;
        if (_energyRestWs >= 3600.0f)
        {
            uint32_t wh = (uint32_t)(_energyRestWs / 3600.0f);
            _energyWh += wh;
            _energyRestWs -= (float)wh * 3600.0f;
        }
    }

    if (!ParamDBM_EnergySend)
        return;
    bool cyclic = ParamDBM_EnergyCyclicTimeMS > 0 && delayCheck(_energyCyclicTimer, ParamDBM_EnergyCyclicTimeMS);
    if (!_energyPrimed || cyclic)
    {
        _energyPrimed = true;
        _energyCyclicTimer = delayTimerInit();
        KoDBM_EnergyWh.value((int32_t)(_energyWh > 0x7FFFFFFF ? 0x7FFFFFFF : _energyWh), DPT_ActiveEnergy);
        KoDBM_EnergyKWh.value((int32_t)(_energyWh / 1000), DPT_ActiveEnergy_kWh);
    }
}

// Seite "Netzteilschutz" des LED-Moduls: dort sind Parameter und Objekte angelegt, die Funktion steht hier
void DimmerBaseModule::processPowerGuard(HWDimmerBaseMCU *hw)
{
    if (!ParamLED_PowerSupplyProtActive || !hw->measurementValid())
    {
        hw->setCurrentLimit(0);
        return;
    }
    const float watt = hw->getTotalPower(), amp = hw->getTotalCurrent();
    const float limit = _guard.step(millis(), watt, hw->totalScale(), ParamLED_PowerSupplyProtContPower, ParamLED_PowerSupplyProtOverloadPercent,
                                    ParamLED_PowerSupplyProtOverloadTimeMS, ParamLED_PowerSupplyProtCutOff);
    hw->setCurrentLimit(limit > 0 && amp > 0 ? limit * amp / watt : 0);
    if (_guard.cont != _sentCont)
    {
        _sentCont = _guard.cont;
        KoLED_PowerSupplyProtContCurrent.value(_guard.cont, DPT_Alarm);
    }
    if (_guard.over != _sentOver)
    {
        _sentOver = _guard.over;
        KoLED_PowerSupplyProtOverload.value(_guard.over, DPT_Alarm);
        if (_guard.over)
            logErrorP("Netzteilschutz: %.0f W ueber der Dauerleistung von %u W", watt, ParamLED_PowerSupplyProtContPower);
    }
}

void DimmerBaseModule::processInputKo(GroupObject &ko)
{
    switch (ko.asap())
    {
        case DBM_KoOvercurrentReset:
            if (ko.value(DPT_Trigger))
            {
                HWDimmerBaseMCU *hw = dimmer();
                if (hw != nullptr)
                    hw->resetOvercurrent();
                logInfoP("Overcurrent shutdown reset by KNX");
            }
            break;
        case DBM_KoEnergyReset:
            if (ko.value(DPT_Reset))
            {
                _energyWh = 0;
                _energyRestWs = 0.0f;
                _energyPrimed = false; // sends the new value
                logInfoP("Energy counter reset by KNX");
            }
            break;
    }
}

// ---------------------------------------------------------------------------- persistent counters

uint16_t DimmerBaseModule::flashSize()
{
    return 1 + 4 + 4 + CHANNELS * 4;
}

void DimmerBaseModule::writeFlash()
{
    openknx.flash.writeByte(DBM_FLASH_VERSION);
    openknx.flash.writeInt(_energyWh);
    openknx.flash.writeInt((uint32_t)_energyRestWs);
    for (uint8_t i = 0; i < CHANNELS; i++)
        openknx.flash.writeInt(_onSeconds[i]);
}

void DimmerBaseModule::readFlash(const uint8_t *data, const uint16_t size)
{
    if (size < flashSize())
        return;
    if (openknx.flash.readByte() != DBM_FLASH_VERSION)
        return;
    _energyWh = openknx.flash.readInt();
    _energyRestWs = (float)openknx.flash.readInt();
    if (_energyRestWs >= 3600.0f)
        _energyRestWs = 0.0f;
    for (uint8_t i = 0; i < CHANNELS; i++)
        _onSeconds[i] = openknx.flash.readInt();
    logDebugP("Counters restored: %lu Wh", (unsigned long)_energyWh);
}

// ---------------------------------------------------------------------------- console

void DimmerBaseModule::showHelp()
{
    openknx.console.printHelpLine("base counters", "Energy counter and operating hours of the channels");
}

bool DimmerBaseModule::processCommand(const std::string cmd, bool diagnoseKo)
{
    if (cmd != "base counters")
        return false;
    logInfoP("Energy: %lu Wh (+ %.0f Ws)", (unsigned long)_energyWh, _energyRestWs);
    for (uint8_t i = 0; i < CHANNELS; i++)
        logInfoP("CH%02u: %lu h %02lu min", i + 1, (unsigned long)(_onSeconds[i] / 3600), (unsigned long)((_onSeconds[i] % 3600) / 60));
    return true;
}

DimmerBaseModule openknxDimmerBaseModule;

#endif // LEDMODULE_DIMMER_BASEMCU
