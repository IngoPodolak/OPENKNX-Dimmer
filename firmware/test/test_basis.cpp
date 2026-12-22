// Probelauf der Basis-Firmware (base/main.c) auf dem Rechner: die Register des STM32G0B1 liegen im Speicher, Uhr, SPI,
// ADC und Sicherungen kommen aus dem Test.   Bauen: siehe firmware/README.md (Tests)
#include "stm32g0b1xx.h"
#include <cassert>
#include <cmath>
#include <csetjmp>
#include <cstdio>
#include <cstdlib>
#include <functional>
static jmp_buf ende; static GPIO_TypeDef gpio[4]; static int fallend[4][16], steigend[4][16];
static GPIO_TypeDef *g(int i) { const uint32_t b = gpio[i].BSRR; gpio[i].BSRR = 0; const uint32_t alt = gpio[i].ODR, neu = (alt | (b & 0xFFFF)) & ~(b >> 16); for (int p = 0; p < 16; p++) { fallend[i][p] += (alt >> p & 1) && !(neu >> p & 1); steigend[i][p] += !(alt >> p & 1) && (neu >> p & 1); } gpio[i].ODR = neu; return &gpio[i]; }
static RCC_TypeDef rccR; static RCC_TypeDef *rcc() { rccR.CR = (rccR.CR & ~(RCC_CR_HSIRDY | RCC_CR_PLLRDY)) | (rccR.CR & RCC_CR_HSION ? RCC_CR_HSIRDY : 0) | (rccR.CR & RCC_CR_PLLON ? RCC_CR_PLLRDY : 0); rccR.CFGR = (rccR.CFGR & ~RCC_CFGR_SWS) | (rccR.CFGR & RCC_CFGR_SW) << 3; return &rccR; }
static ADC_TypeDef adcR; static ADC_TypeDef *adc() { adcR.CR &= ~ADC_CR_ADCAL; adcR.ISR |= ADC_ISR_CCRDY | ADC_ISR_ADRDY; return &adcR; }
static FLASH_TypeDef flashR; static FLASH_TypeDef *flash() { static int n = 0; if (flashR.CR & FLASH_CR_OPTSTRT && ++n == 2) longjmp(ende, 2); return &flashR; } // zweiter Zugriff nach dem Start = Neustart auslösen
static IWDG_TypeDef iwdgR; static std::function<void()> schritt; static IWDG_TypeDef *iwdg() { if (schritt) schritt(); return &iwdgR; }
static TIM_TypeDef tim[7]; static DMA_TypeDef dma; static DMA_Channel_TypeDef dmaK[3]; static DMAMUX_Channel_TypeDef mux[3]; static EXTI_TypeDef exti; static SPI_TypeDef spi; static SYSCFG_TypeDef syscfg;
#undef GPIOA
#undef GPIOB
#undef GPIOC
#undef GPIOD
#undef RCC
#undef ADC1
#undef FLASH
#undef IWDG
#undef TIM1
#undef TIM2
#undef TIM3
#undef TIM4
#undef TIM15
#undef TIM16
#undef TIM17
#undef DMA1
#undef DMA1_Channel1
#undef DMA1_Channel2
#undef DMA1_Channel3
#undef DMAMUX1_Channel0
#undef DMAMUX1_Channel1
#undef DMAMUX1_Channel2
#undef EXTI
#undef SPI2
#undef SYSCFG
#define GPIOA g(0)
#define GPIOB g(1)
#define GPIOC g(2)
#define GPIOD g(3)
#define RCC rcc()
#define ADC1 adc()
#define FLASH flash()
#define IWDG iwdg()
#define TIM1 (&tim[0])
#define TIM2 (&tim[1])
#define TIM3 (&tim[2])
#define TIM4 (&tim[3])
#define TIM15 (&tim[4])
#define TIM16 (&tim[5])
#define TIM17 (&tim[6])
#define DMA1 (&dma)
#define DMA1_Channel1 (&dmaK[0])
#define DMA1_Channel2 (&dmaK[1])
#define DMA1_Channel3 (&dmaK[2])
#define DMAMUX1_Channel0 (&mux[0])
#define DMAMUX1_Channel1 (&mux[1])
#define DMAMUX1_Channel2 (&mux[2])
#define EXTI (&exti)
#define SPI2 (&spi)
#define SYSCFG (&syscfg)
#define main basisMain
#include "../base/main.c"
#undef main
static double anteil(int ch) { const PwmOutput &o = pwmOut[ch]; const uint32_t c = o.channel == 1 ? o.tim->CCR1 : o.channel == 2 ? o.tim->CCR2 : o.channel == 3 ? o.tim->CCR3 : o.tim->CCR4, per = o.tim->ARR + 1; assert(c <= per && c <= 65535); return (double)(o.endAligned ? per - c : c) / per; }
static bool frei() { return g(0)->ODR >> DRV_EN_PIN & 1; } static bool verriegelt() { return g(3)->ODR >> OC_RESET_PIN & 1; }
static uint8_t folge, zaehler; static BasisStatus st;
static void rahmen(uint16_t hz, const uint16_t *l, uint8_t flags, int kaputt = 0) { BasisCommand c; memset(&c, 0, sizeof c); c.flags = flags; c.sequence = ++folge; c.ocResetCounter = zaehler; c.pwmFrequency = hz; memcpy(c.level, l, 24); basisSealCommand(&c); if (kaputt == 1) c.crc ^= 4;
  memcpy(&st, txBuffer, 48); assert(basisStatusValid(&st)); memcpy(rxBuffer, &c, 48); dmaK[1].CNDTR = kaputt == 2 ? 7 : 0; exti.RPR1 = 1 << 12; EXTI4_15_IRQHandler(); assert(dmaK[1].CNDTR == 48 && dmaK[2].CNDTR == 48); }
int main() {
  puts("1 Neuer Controller: Startlader-Pin einschalten"); flashR.OPTR = FLASH_OPTR_nBOOT_SEL; if (int r = setjmp(ende)) assert(r == 2 && !(flashR.OPTR & FLASH_OPTR_nBOOT_SEL) && (flashR.OPTR & FLASH_OPTR_nBOOT1) && !frei()); else { basisMain(); assert(0); } flashR.CR = 0;
  puts("2 Betrieb: Rahmen, alle Frequenzen, Sicherung, Ausfall, Ueberstrom"); int n = 0, phase = 0; uint32_t t0 = 0; uint16_t l[12]; int hz = 200; bool laeuft = false;
  schritt = [&] { if (!adcValid && !(dmaK[0].CCR & DMA_CCR_EN)) return; if (!(spi.CR1 & SPI_CR1_SPE)) return; if (!laeuft) { laeuft = true; assert(!frei() && verriegelt()); for (int i = 0; i < 12; i++) assert(anteil(i) == 0); }
    n++; if (n % 4 == 0) SysTick_Handler();
    switch (phase) {
      case 0: for (int i = 0; i < 12; i++) l[i] = i * 5957; rahmen(hz, l, BASIS_CMD_ENABLE); phase = 1; break;                       // Rahmen senden (die Antwort gehört zum Stand vor dem vorigen Rahmen)
      case 1: phase = 2; break;                                                                                                     // Hauptschleife verarbeitet
      case 2: assert(frei()); for (int i = 0; i < 12; i++) assert(fabs(anteil(i) - l[i] / 65535.) < 1 / 30000.); assert(abs((int)timing.actualHz - hz) <= hz / 200 + 1); assert(timing.period > 30000 && anteil(11) > .99);
        for (int i = 0; i < 12; i++) assert(pwmOut[i].port->MODER >> pwmOut[i].pin * 2 % 32 & 2); hz += 200; phase = hz > 2000 ? 3 : 0; break;
      case 3: for (int i = 0; i < 12; i++) l[i] = 65535; rahmen(1000, l, BASIS_CMD_ENABLE); phase = 4; break;
      case 4: phase = 5; break;
      case 5: for (int i = 0; i < 12; i++) assert(anteil(i) == 1); fuseIn[4].port->IDR |= 1 << fuseIn[4].pin; phase = 6; break;      // Sicherung 5 faellt
      case 6: phase = 7; break;
      case 7: for (int i = 0; i < 12; i++) assert(anteil(i) == (i != 4)); rahmen(1000, l, BASIS_CMD_ENABLE); phase = 8; break;
      case 8: phase = 9; break;
      case 9: rahmen(1000, l, BASIS_CMD_ENABLE); rahmen(1000, l, BASIS_CMD_ENABLE); assert(st.fuseOpen == 1 << 4 && (st.flags & BASIS_ST_OUTPUTS_ON) && st.firmwareVersion == BASIS_FIRMWARE_VERSION); fuseIn[4].port->IDR = 0; phase = 10; break;
      case 10: phase = 11; break;
      case 11: { assert(anteil(4) == 1); uint16_t aus[12] = {0}; rahmen(1000, aus, 0, 1); rahmen(1000, aus, 0, 2); phase = 12; break; }  // falsche Pruefsumme, abgebrochener Rahmen: ohne Wirkung
      case 12: phase = 13; break;
      case 13: assert(frei() && anteil(0) == 1); rahmen(1000, l, BASIS_CMD_ENABLE); phase = 14; break;
      case 14: phase = 15; break;
      case 15: rahmen(1000, l, BASIS_CMD_ENABLE); rahmen(1000, l, BASIS_CMD_ENABLE); assert(st.flags & BASIS_ST_BAD_FRAME); t0 = msTicks; phase = 16; break;
      case 16: if (msTicks - t0 < 990) { assert(frei()); break; } if (msTicks - t0 < 1010) break; assert(!frei()); for (int i = 0; i < 12; i++) assert(anteil(i) == 0); rahmen(1000, l, BASIS_CMD_ENABLE); rahmen(1000, l, BASIS_CMD_ENABLE); assert(st.flags & BASIS_ST_TIMEOUT); phase = 17; break; // keine Rahmen: nach 1 s aus
      case 17: phase = 18; break;
      case 18: assert(frei() && anteil(3) == 1); t0 = fallend[3][OC_RESET_PIN]; zaehler++; rahmen(1000, l, BASIS_CMD_ENABLE); phase = 19; break;                     // Ueberstrom zuruecksetzen: genau ein Impuls
      case 19: phase = 20; break;
      case 20: assert(verriegelt() && fallend[3][OC_RESET_PIN] == (int)t0 + 1); rahmen(1000, l, BASIS_CMD_ENABLE | BASIS_CMD_OC_TRANSPARENT); phase = 21; break;
      case 21: phase = 22; break;
      case 22: assert(!verriegelt()); rahmen(1000, l, 0); phase = 23; break;
      case 23: phase = 24; break;
      case 24: { assert(verriegelt() && !frei()); for (int i = 0; i < 15; i++) adcDma[i] = 100 + i * 200; for (int k = 0; k < 512; k++) DMA1_Channel1_IRQHandler(); rahmen(1000, l, 0); phase = 25; break; }
      case 25: phase = 26; break;
      case 26: rahmen(1000, l, 0); rahmen(1000, l, 0); assert(st.flags & BASIS_ST_ADC_VALID); { const int k[15] = {9, 8, 14, 13, 7, 6, 5, 4, 3, 2, 1, 0, 10, 11, 12}; for (int i = 0; i < 15; i++) assert(st.adc[i] == (100 + k[i] * 200) * 16); } srand(1); phase = 27; n = 0; break; // Reihenfolge laut Schaltplan
      case 27: { for (int i = 0; i < 12; i++) l[i] = rand() % 4 ? rand() : rand() % 2 * 65535; if (rand() % 3 == 0) rahmen(rand() % 3000, l, rand() % 4, rand() % 6 ? 0 : 1 + rand() % 2); if (rand() % 50 == 0) fuseIn[rand() % 12].port->IDR ^= rand() & 0xFFFF; for (int i = 0; i < 12; i++) anteil(i); if (n > 200000) longjmp(ende, 3); break; }
    } };
  if (int r = setjmp(ende)) assert(r == 3); else basisMain(); assert(phase == 27); puts("Basis-Firmware: Probelauf bestanden"); }
