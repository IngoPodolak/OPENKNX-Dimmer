#include "DimmerHclModule.h"

// "HCL aktiv" liegt im Objektblock des jeweiligen TW- bzw. RGBTW-Kanals (nicht fortlaufend)
static const uint16_t HCL_KO[] = {HCZ_KoRow1Active, HCZ_KoRow2Active, HCZ_KoRow3Active, HCZ_KoRow4Active, HCZ_KoRow5Active, HCZ_KoRow6Active,
                                  HCZ_KoRow7Active, HCZ_KoRow8Active, HCZ_KoRow9Active, HCZ_KoRow10Active, HCZ_KoRow11Active};
static inline uint16_t koRow(uint8_t r) { return HCL_KO[r]; }
#include "LightManagerModule.h"
#include "HCL/LightManagerApi.h"

DimmerHclModule openknxDimmerHclModule;

// Parameter einer Zeile: 2 Byte je Zeile, Lage wie Zeile 1 (siehe knxprod.h)
#define HCZ_ROW_ADDR(r, base) ((base) + 2 * (r))

void DimmerHclModule::setup(bool configured)
{
    if (!configured)
        return;
    for (uint8_t r = 0; r < ROWS; r++)
    {
        Row &row = _rows[r];
        row.master = knx.paramByte(HCZ_ROW_ADDR(r, HCZ_Row1Master));
        row.brightness = knx.paramByte(HCZ_ROW_ADDR(r, HCZ_Row1Axes)) & HCZ_Row1AxesMask;
        row.pauseMode = (knx.paramByte(HCZ_ROW_ADDR(r, HCZ_Row1Pause)) & HCZ_Row1PauseMask) >> HCZ_Row1PauseShift;
        if (row.master > HCL::MasterManager::MAX_MASTERS)
            row.master = 0;
        if (row.master && !lightChannel(r))
        {
            logInfoP("Zeile %u: Kanal nicht aktiv, HCL aus", r + 1);
            row.master = 0;
        }
        if (row.master)
            knx.getGroupObject(koRow(r)).valueNoSend(true, DPT_Enable);
    }
}

LightChannel *DimmerHclModule::lightChannel(uint8_t r)
{
    LightChannel *ch = isTw(r) ? (LightChannel *)openknxLedModule._twChannels[r]
                               : (LightChannel *)openknxLedModule._rgbtwChannels[r - LED_TW_ChannelCount];
    return (ch && ch->isActive()) ? ch : nullptr;
}

bool DimmerHclModule::channelOn(uint8_t r)
{
    LightChannel *ch = lightChannel(r);
    return ch && ch->getCurrentBrightnessValue() > 0;
}

bool DimmerHclModule::masterValue(uint8_t master, uint16_t &kelvin, uint8_t &brightness)
{
    LightManagerChannel *lm = openknxLightManagerModule.channel(master);
    if (!lm || !lm->internalOutputEnabled())
        return false; // Lichtmanager nicht aktiv oder nur "Extern" (nur Bus)
    if (HCL::masterManager.isApplyBlocked() || lm->applyBlocked())
        return false; // gesperrt
    kelvin = lm->appliedKelvin();
    if (kelvin == 0xFFFF || kelvin == 0)
        return false; // noch kein Wert (z. B. Uhrzeit fehlt)
    brightness = lm->effectiveBrightness();
    return true;
}

void DimmerHclModule::apply(uint8_t r, bool force, bool switchedOn)
{
    Row &row = _rows[r];
    if (!row.master || row.paused)
        return;
    uint16_t kelvin;
    uint8_t brightness;
    if (!masterValue(row.master, kelvin, brightness))
        return;

    const bool on = channelOn(r) || switchedOn;
    if (isTw(r))
    {
        TWChannel *tw = openknxLedModule._twChannels[r];
        // ausgeschaltet: Farbtemperatur für das nächste Einschalten vormerken
        tw->setLastOnValueTemp(kelvin);
        if (on && (force || kelvin != row.sentKelvin))
        {
            if (switchedOn)
                tw->setColorTemperatureNoDim(kelvin); // beim Einschalten ohne sichtbaren Übergang
            else
                tw->setColorTemperature(kelvin);
            row.sentKelvin = kelvin;
        }
        if (on && row.brightness && (force || brightness != row.sentBrightness) && brightness > 0)
        {
            tw->setBrightness((uint16_t)(brightness * VALUE_KNX_MULTIPLY + 0.5f));
            row.sentBrightness = brightness;
        }
    }
    else
    {
        RGBTWChannel *ch = openknxLedModule._rgbtwChannels[r - LED_TW_ChannelCount];
        if (on && (force || kelvin != row.sentKelvin))
        {
            ch->setColorTemperature(kelvin);
            row.sentKelvin = kelvin;
        }
        if (on && row.brightness && (force || brightness != row.sentBrightness) && brightness > 0)
        {
            ch->setBrightness((uint16_t)(brightness * VALUE_KNX_MULTIPLY + 0.5f));
            row.sentBrightness = brightness;
        }
    }
}

void DimmerHclModule::setPaused(uint8_t r, bool paused, const char *reason)
{
    Row &row = _rows[r];
    if (row.paused == paused)
        return;
    row.paused = paused;
    logInfoP("Zeile %u: HCL %s (%s)", r + 1, paused ? "pausiert" : "aktiv", reason);
    knx.getGroupObject(koRow(r)).value(!paused, DPT_Enable);
    if (!paused)
        apply(r, true, false);
}

void DimmerHclModule::loop(bool configured)
{
    if (!configured || !delayCheck(_lastUpdate, UPDATE_MS))
        return;
    _lastUpdate = millis();
    for (uint8_t r = 0; r < ROWS; r++)
    {
        Row &row = _rows[r];
        if (!row.master)
            continue;
        const bool on = channelOn(r);
        // "pausiert bis Ausschalten": beim Ausschalten wieder freigeben
        if (row.paused && row.pauseMode == 1 && row.wasOn && !on)
            setPaused(r, false, "ausgeschaltet");
        row.wasOn = on;
        apply(r, false, false);
    }
}

// Liefert die Zeile zu einem KO eines TW-/RGBTW-Kanals, -1 wenn keines
int8_t DimmerHclModule::rowForLedKo(uint16_t asap, uint8_t &relKo)
{
    if (asap >= LED_TW_KoOffset && asap < LED_TW_KoOffset + LED_TW_ChannelCount * LED_TW_KoBlockSize)
    {
        relKo = (asap - LED_TW_KoOffset) % LED_TW_KoBlockSize;
        return (asap - LED_TW_KoOffset) / LED_TW_KoBlockSize;
    }
    if (asap >= LED_RGBTW_KoOffset && asap < LED_RGBTW_KoOffset + LED_RGBTW_ChannelCount * LED_RGBTW_KoBlockSize)
    {
        relKo = (asap - LED_RGBTW_KoOffset) % LED_RGBTW_KoBlockSize;
        return LED_TW_ChannelCount + (asap - LED_RGBTW_KoOffset) / LED_RGBTW_KoBlockSize;
    }
    return -1;
}

void DimmerHclModule::processInputKo(GroupObject &ko)
{
    const uint16_t asap = ko.asap();

    // eigenes KO "HCL aktiv": 1 = HCL läuft, 0 = pausiert
    int8_t hr = -1;
    for (uint8_t i = 0; i < ROWS; i++)
        if (koRow(i) == asap)
            hr = i;
    if (hr >= 0)
    {
        if (_rows[hr].master)
            setPaused(hr, !(bool)ko.value(DPT_Enable), "KO");
        return;
    }

    uint8_t rel;
    const int8_t r = rowForLedKo(asap, rel);
    if (r < 0 || !_rows[r].master)
        return;
    Row &row = _rows[r];
    const bool tw = isTw(r);

    // Einschalten: sofort die aktuelle HCL-Farbtemperatur (und ggf. Helligkeit) nehmen
    const bool switchKo = tw ? (rel == LED_TW_KoChSwitch || rel == LED_TW_KoChSwitchNoDim) : (rel == LED_RGBTW_KoChSwitch || rel == LED_RGBTW_KoChSwitchNoDim);
    if (switchKo)
    {
        if ((bool)ko.value(DPT_Switch))
        {
            if (row.paused && row.pauseMode == 1)
                setPaused(r, false, "eingeschaltet");
            apply(r, true, true);
        }
        return;
    }

    // Tag/Nacht setzt den RGBTW-Kanal auf die Farbe aus der ETS: danach wieder den Wert der Kurve nehmen
    if (!tw && rel == LED_RGBTW_KoChNight)
    {
        row.sentKelvin = 0;
        apply(r, false, false);
        return;
    }

    if (row.pauseMode == 0)
        return;
    // manuelle Bedienung erkennen
    bool manual = false;
    if (tw)
        manual = rel == LED_TW_KoChColorTemperature || rel == LED_TW_KoChColorTemperatureRel || rel == LED_TW_KoChScene ||
                 (row.brightness && (rel == LED_TW_KoChBrightness || rel == LED_TW_KoChBrightnessRel));
    else
        manual = rel == LED_RGBTW_KoChColorTemperature || rel == LED_RGBTW_KoChColorTemperatureRel || rel == LED_RGBTW_KoChScene ||
                 rel == LED_RGBTW_KoChRGB || rel == LED_RGBTW_KoChHSV ||
                 (row.brightness && (rel == LED_RGBTW_KoChBrightness || rel == LED_RGBTW_KoChBrightnessRel));
    if (manual)
        setPaused(r, true, "manuelle Bedienung");
}

void DimmerHclModule::showHelp()
{
    openknx.console.printHelpLine("hcl", "HCL-Zuordnung der Kanäle anzeigen");
}

bool DimmerHclModule::processCommand(const std::string cmd, bool diagnoseKo)
{
    if (cmd != "hcl")
        return false;
    for (uint8_t r = 0; r < ROWS; r++)
    {
        const Row &row = _rows[r];
        if (!row.master)
            continue;
        uint16_t k = 0;
        uint8_t b = 0;
        const bool ok = masterValue(row.master, k, b);
        logInfoP("%s %u: LM %u %s%s  %u K %u %%", isTw(r) ? "TW" : "RGBTW", isTw(r) ? r + 1 : r + 1 - LED_TW_ChannelCount,
                 row.master, row.paused ? "pausiert" : "aktiv", ok ? "" : " (kein Wert)", k, b);
    }
    return true;
}
