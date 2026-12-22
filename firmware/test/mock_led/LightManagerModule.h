#pragma once
// Nachbildung des Lichtmanagers: liefert die Werte, die der Test vorgibt
#include "OpenKNX.h"
extern uint16_t hclKelvin; extern uint8_t hclBright; extern bool hcl;
struct LightManagerChannel { bool internalOutputEnabled() { return hcl; } bool applyBlocked() const { return false; } uint16_t appliedKelvin() const { return hclKelvin; } uint8_t effectiveBrightness() const { return hclBright; } };
struct LightManagerModule { LightManagerChannel c; LightManagerChannel *channel(uint8_t) { return &c; } };
extern LightManagerModule openknxLightManagerModule;
