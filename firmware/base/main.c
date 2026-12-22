// Firmware des Basis-Controllers (STM32G0B1RCT6, ebenso RBT6 und RET6) im LED-Dimmer 12-fach.
// Aufgaben: 12 x PWM mit 16 bit, wählbarer Frequenz und versetzten Schaltzeitpunkten, Messung über den ADC,
// Sicherungseingänge, Abschalten ohne gültige Rahmen von der Front. Kein Betriebssystem, nur CMSIS-Register.
//
// Sicherheit: Nach Reset sind alle PWM-Pins Eingänge (Pull-ups halten die Kanäle aus) und DRV_EN ist low
// (Pull-down sperrt die Gate-Treiber). Freigegeben wird erst mit gültigen Rahmen, in denen ENABLE gesetzt ist.
#include "stm32g0b1xx.h"
#include "basis_protocol.h"

#define FRAME_TIMEOUT_MS 1000 // so lange dürfen Rahmen ausbleiben (die Front schreibt zwischendurch ihren Speicher)
#define ADC_SCANS_PER_VALUE 256 // 256 Durchläufe zu 48,75 us = 12,5 ms

// ------------------------------------------------------------------ Anschlüsse
// PWM: Kanal -> Zeitgeber, Kanalnummer, Art (0: an ab Periodenbeginn, 1: an bis Periodenende)
typedef struct
{
    TIM_TypeDef *tim;
    uint8_t channel;
    uint8_t endAligned;
    GPIO_TypeDef *port;
    uint8_t pin;
    uint8_t af;
} PwmOutput;

static const PwmOutput pwmOut[BASIS_CHANNELS] = {
    {TIM15, 1, 0, GPIOC, 1, 2}, {TIM15, 2, 1, GPIOC, 2, 2}, // Kanal 1, 2
    {TIM17, 1, 0, GPIOB, 9, 2}, {TIM16, 1, 0, GPIOB, 8, 2}, // Kanal 3, 4
    {TIM4, 2, 0, GPIOB, 7, 9},  {TIM4, 1, 1, GPIOB, 6, 9},  // Kanal 5, 6
    {TIM3, 2, 0, GPIOB, 5, 1},  {TIM3, 1, 1, GPIOB, 4, 1},  // Kanal 7, 8
    {TIM1, 2, 0, GPIOC, 9, 2},  {TIM1, 1, 1, GPIOC, 8, 2},  // Kanal 9, 10
    {TIM2, 4, 0, GPIOC, 7, 2},  {TIM2, 3, 1, GPIOC, 6, 2},  // Kanal 11, 12
};

// Die sieben Zeitgeber laufen um je 1/7 Periode versetzt: es schalten nie mehr als zwei Kanäle im selben Moment,
// und bei den Paaren schaltet einer ein, während der andere ausschaltet.
static TIM_TypeDef *const pwmTimer[] = {TIM15, TIM17, TIM16, TIM4, TIM3, TIM1, TIM2};
#define PWM_TIMERS (sizeof(pwmTimer) / sizeof(pwmTimer[0]))

// Sicherungseingänge (high = Sicherung offen): Kanal 1..12
typedef struct
{
    GPIO_TypeDef *port;
    uint8_t pin;
} InputPin;

static const InputPin fuseIn[BASIS_CHANNELS] = {
    {GPIOD, 2}, {GPIOD, 3}, {GPIOD, 4}, {GPIOD, 5}, {GPIOD, 6}, {GPIOB, 3},
    {GPIOC, 10}, {GPIOC, 11}, {GPIOC, 12}, {GPIOC, 13}, {GPIOD, 0}, {GPIOD, 1},
};

// ADC: Reihenfolge der Wandlung (aufsteigende Kanalnummer) -> Platz im Statusrahmen.
// IN0..IN7 = PA0..PA7 = Strom Kanal 12..5, IN8 = PB0 = Kanal 2, IN9 = PB1 = Kanal 1, IN10 = PB2 = 24 V,
// IN11 = PB10 = NTC, IN15 = PB11 = 12 V, IN17 = PC4 = Kanal 4, IN18 = PC5 = Kanal 3
#define ADC_CHANNEL_MASK ((0xFFFUL) | (1UL << 15) | (1UL << 17) | (1UL << 18))
static const uint8_t adcSlot[BASIS_ADC_COUNT] = {11, 10, 9, 8, 7, 6, 5, 4, 1, 0, BASIS_ADC_V24, BASIS_ADC_NTC, BASIS_ADC_V12, 3, 2};

#define DRV_EN_PORT GPIOA
#define DRV_EN_PIN 8
#define OC_RESET_PORT GPIOD
#define OC_RESET_PIN 8
#define IRQ_PORT GPIOD
#define IRQ_PIN 9

// ------------------------------------------------------------------ Zustand
static volatile uint32_t msTicks;
static volatile uint16_t adcDma[BASIS_ADC_COUNT];
static volatile uint32_t adcSum[BASIS_ADC_COUNT];
static volatile uint16_t adcScans;
static volatile uint16_t adcValue[BASIS_ADC_COUNT];
static volatile uint8_t adcValid;

static uint8_t rxBuffer[BASIS_FRAME_BYTES];
static uint8_t txBuffer[BASIS_FRAME_BYTES];
static BasisStatus txNext;           // vom Hauptprogramm vorbereitet, in der Unterbrechung in den Sendepuffer kopiert
static volatile BasisCommand rxFrame; // letzter vollständig empfangener Rahmen
static volatile uint8_t rxPending;
static volatile uint8_t rxBad;

static BasisPwmTiming timing;
static uint16_t level[BASIS_CHANNELS];
static uint8_t outputsEnabled;
static uint8_t statusSticky;
static uint8_t lastSequence;
static uint8_t lastOcResetCounter;
static uint8_t ocTransparent;
static uint32_t lastFrameMs;

// ------------------------------------------------------------------ Hilfen
static inline void pinMode(GPIO_TypeDef *port, uint8_t pin, uint8_t mode) // 0 Eingang, 1 Ausgang, 2 Alternativfunktion, 3 analog
{
    port->MODER = (port->MODER & ~(3UL << (pin * 2))) | ((uint32_t)mode << (pin * 2));
}

static inline void pinAf(GPIO_TypeDef *port, uint8_t pin, uint8_t af)
{
    port->AFR[pin >> 3] = (port->AFR[pin >> 3] & ~(0xFUL << ((pin & 7) * 4))) | ((uint32_t)af << ((pin & 7) * 4));
}

static inline void pinWrite(GPIO_TypeDef *port, uint8_t pin, uint8_t high)
{
    port->BSRR = high ? (1UL << pin) : (1UL << (pin + 16));
}

static void delayLoop(uint32_t n)
{
    while (n--)
        __asm volatile("nop");
}

// Wird vom Startcode als Erstes aufgerufen. Die Firmware kann auch vom Startlader aus angesprungen werden (nach dem
// Aufspielen): dann zeigt die Vektortabelle noch auf den Startlader und Unterbrechungen können freigegeben sein.
uint32_t SystemCoreClock = 16000000UL;

void SystemInit(void)
{
    __disable_irq();
    SysTick->CTRL = 0;
    NVIC->ICER[0] = 0xFFFFFFFFUL;
    NVIC->ICPR[0] = 0xFFFFFFFFUL;
    SCB->VTOR = 0x08000000UL;
    __enable_irq();
}

void SysTick_Handler(void)
{
    msTicks++;
}

// ------------------------------------------------------------------ Takt 64 MHz aus dem internen 16-MHz-Oszillator
static void clockInit(void)
{
    // Ausgangslage herstellen: nach einem Sprung aus dem Startlader kann die PLL schon laufen
    RCC->CR |= RCC_CR_HSION;
    while (!(RCC->CR & RCC_CR_HSIRDY))
    {
    }
    RCC->CFGR &= ~RCC_CFGR_SW;
    while (RCC->CFGR & RCC_CFGR_SWS)
    {
    }
    RCC->CR &= ~(RCC_CR_PLLON | RCC_CR_HSIDIV);
    while (RCC->CR & RCC_CR_PLLRDY)
    {
    }

    FLASH->ACR = (FLASH->ACR & ~FLASH_ACR_LATENCY) | FLASH_ACR_LATENCY_1 | FLASH_ACR_PRFTEN;
    RCC->PLLCFGR = RCC_PLLCFGR_PLLSRC_HSI | (8UL << RCC_PLLCFGR_PLLN_Pos) | RCC_PLLCFGR_PLLREN | (1UL << RCC_PLLCFGR_PLLR_Pos); // 16 MHz x 8 / 2
    RCC->CR |= RCC_CR_PLLON;
    while (!(RCC->CR & RCC_CR_PLLRDY))
    {
    }
    RCC->CFGR = (RCC->CFGR & ~RCC_CFGR_SW) | RCC_CFGR_SW_1;
    while ((RCC->CFGR & RCC_CFGR_SWS) != RCC_CFGR_SWS_1)
    {
    }
    SystemCoreClock = 64000000UL;
    SysTick_Config(64000);
}

// BOOT0-Pin (PA14, folgt MOSI) einschalten, damit die Front den Startlader per Reset erreichen kann.
// Ab Werk ist der Pin abgeschaltet (nBOOT_SEL = 1). Einmaliger Vorgang, endet mit einem Neustart.
static void bootPinInit(void)
{
    if (!(FLASH->OPTR & FLASH_OPTR_nBOOT_SEL))
        return;
    FLASH->KEYR = 0x45670123UL;
    FLASH->KEYR = 0xCDEF89ABUL;
    FLASH->OPTKEYR = 0x08192A3BUL;
    FLASH->OPTKEYR = 0x4C5D6E7FUL;
    while (FLASH->SR & FLASH_SR_BSY1)
    {
    }
    FLASH->SR = FLASH->SR; // alte Fehlermeldungen löschen
    FLASH->OPTR = (FLASH->OPTR & ~FLASH_OPTR_nBOOT_SEL) | FLASH_OPTR_nBOOT1;
    FLASH->CR |= FLASH_CR_OPTSTRT;
    while (FLASH->SR & FLASH_SR_BSY1)
    {
    }
    FLASH->CR |= FLASH_CR_OBL_LAUNCH; // lädt die Optionsbytes neu und setzt den Controller zurück
    for (;;)
    {
    }
}

// ------------------------------------------------------------------ PWM
static void pwmWrite(uint8_t ch, uint32_t onCounts)
{
    const PwmOutput *o = &pwmOut[ch];
    uint32_t compare = o->endAligned ? (timing.period - onCounts) : onCounts;
    switch (o->channel)
    {
        case 1: o->tim->CCR1 = compare; break;
        case 2: o->tim->CCR2 = compare; break;
        case 3: o->tim->CCR3 = compare; break;
        default: o->tim->CCR4 = compare; break;
    }
}

static void pwmAllOff(void)
{
    for (uint8_t ch = 0; ch < BASIS_CHANNELS; ch++)
        pwmWrite(ch, 0);
}

// Zeitgeber neu einteilen. Die Treiber werden dafür gesperrt: während des Umstellens sind die PWM-Anschlüsse
// hochohmig, und die Leitungen der Kanäle 9 bis 11 haben einen Widerstand nach GND (alle anderen nach +3,3 V).
static void pwmConfigure(uint16_t hz)
{
    uint32_t wasEnabled = DRV_EN_PORT->ODR & (1UL << DRV_EN_PIN);
    pinWrite(DRV_EN_PORT, DRV_EN_PIN, 0);
    timing = basisPwmTiming(hz);

    for (uint8_t t = 0; t < PWM_TIMERS; t++)
    {
        TIM_TypeDef *tim = pwmTimer[t];
        tim->CR1 = 0;
        tim->PSC = timing.prescaler;
        tim->ARR = timing.period - 1;
        tim->CCMR1 = 0;
        tim->CCMR2 = 0;
        tim->CCER = 0;
    }

    for (uint8_t ch = 0; ch < BASIS_CHANNELS; ch++)
    {
        const PwmOutput *o = &pwmOut[ch];
        uint32_t mode = o->endAligned ? 7UL : 6UL; // PWM-Art 2 bzw. 1, Vergleichswert gepuffert
        uint32_t ccmr = (mode << 4) | (1UL << 3);
        switch (o->channel)
        {
            case 1: o->tim->CCMR1 |= ccmr; break;
            case 2: o->tim->CCMR1 |= ccmr << 8; break;
            case 3: o->tim->CCMR2 |= ccmr; break;
            default: o->tim->CCMR2 |= ccmr << 8; break;
        }
        // Ausgang aktiv = low: der invertierende Gate-Treiber schaltet den Kanal bei low ein
        o->tim->CCER |= (TIM_CCER_CC1E | TIM_CCER_CC1P) << ((o->channel - 1) * 4);
        pwmWrite(ch, 0);
    }

    for (uint8_t t = 0; t < PWM_TIMERS; t++)
    {
        TIM_TypeDef *tim = pwmTimer[t];
        if (tim == TIM1 || tim == TIM15 || tim == TIM16 || tim == TIM17)
            tim->BDTR = TIM_BDTR_MOE;
        tim->EGR = TIM_EGR_UG; // Vorteiler und Vergleichswerte übernehmen
        tim->CNT = (uint32_t)(((uint64_t)timing.period * t) / PWM_TIMERS);
    }
    __disable_irq();
    for (uint8_t t = 0; t < PWM_TIMERS; t++)
        pwmTimer[t]->CR1 = TIM_CR1_ARPE | TIM_CR1_CEN;
    __enable_irq();

    for (uint8_t ch = 0; ch < BASIS_CHANNELS; ch++)
    {
        const PwmOutput *o = &pwmOut[ch];
        pinAf(o->port, o->pin, o->af);
        pinMode(o->port, o->pin, 2);
    }
    if (wasEnabled)
        pinWrite(DRV_EN_PORT, DRV_EN_PIN, 1);
}

// ------------------------------------------------------------------ ADC mit DMA, Mittelung in der Unterbrechung
void DMA1_Channel1_IRQHandler(void)
{
    DMA1->IFCR = DMA_IFCR_CGIF1;
    for (uint8_t i = 0; i < BASIS_ADC_COUNT; i++)
        adcSum[i] += adcDma[i];
    if (++adcScans >= ADC_SCANS_PER_VALUE)
    {
        for (uint8_t i = 0; i < BASIS_ADC_COUNT; i++)
        {
            adcValue[adcSlot[i]] = (uint16_t)(adcSum[i] / (ADC_SCANS_PER_VALUE / 16)); // 12 bit -> 16 bit linksbündig
            adcSum[i] = 0;
        }
        adcScans = 0;
        adcValid = 1;
    }
}

static void adcInit(void)
{
    // PA0..PA7, PB0, PB1, PB2, PB10, PB11, PC4, PC5 analog (Zustand nach Reset), Wandlertakt PCLK/4 = 16 MHz
    ADC1->CFGR2 = ADC_CFGR2_CKMODE_1;
    ADC1->CR = ADC_CR_ADVREGEN;
    delayLoop(20000);
    ADC1->CR |= ADC_CR_ADCAL;
    while (ADC1->CR & ADC_CR_ADCAL)
    {
    }
    ADC1->SMPR = 5UL; // 39,5 Takte Abtastzeit für alle Kanäle
    ADC1->CFGR1 = ADC_CFGR1_CONT | ADC_CFGR1_DMAEN | ADC_CFGR1_DMACFG;
    ADC1->CHSELR = ADC_CHANNEL_MASK;
    while (!(ADC1->ISR & ADC_ISR_CCRDY))
    {
    }
    ADC1->ISR = ADC_ISR_ADRDY;
    ADC1->CR |= ADC_CR_ADEN;
    while (!(ADC1->ISR & ADC_ISR_ADRDY))
    {
    }

    DMAMUX1_Channel0->CCR = 5; // Anforderung ADC1
    DMA1_Channel1->CPAR = (uint32_t)&ADC1->DR;
    DMA1_Channel1->CMAR = (uint32_t)adcDma;
    DMA1_Channel1->CNDTR = BASIS_ADC_COUNT;
    DMA1_Channel1->CCR = DMA_CCR_CIRC | DMA_CCR_MINC | DMA_CCR_PSIZE_0 | DMA_CCR_MSIZE_0 | DMA_CCR_TCIE | DMA_CCR_EN;
    NVIC_SetPriority(DMA1_Channel1_IRQn, 2);
    NVIC_EnableIRQ(DMA1_Channel1_IRQn);
    ADC1->CR |= ADC_CR_ADSTART;
}

// ------------------------------------------------------------------ SPI2 als Slave (PB12 NSS, PB13 SCK, PB14 MISO, PB15 MOSI)
static void spiArm(void)
{
    DMA1_Channel2->CCR &= ~DMA_CCR_EN;
    DMA1_Channel3->CCR &= ~DMA_CCR_EN;
    // SPI zurücksetzen: leert die Sende- und Empfangspuffer, auch nach einem abgebrochenen Rahmen
    RCC->APBRSTR1 |= RCC_APBRSTR1_SPI2RST;
    RCC->APBRSTR1 &= ~RCC_APBRSTR1_SPI2RST;
    SPI2->CR2 = (7UL << SPI_CR2_DS_Pos) | SPI_CR2_FRXTH | SPI_CR2_RXDMAEN | SPI_CR2_TXDMAEN;
    SPI2->CR1 = 0; // Slave, Modus 0, NSS vom Pin

    memcpy(txBuffer, &txNext, BASIS_FRAME_BYTES);
    DMA1->IFCR = DMA_IFCR_CGIF2 | DMA_IFCR_CGIF3;
    DMA1_Channel2->CNDTR = BASIS_FRAME_BYTES;
    DMA1_Channel3->CNDTR = BASIS_FRAME_BYTES;
    DMA1_Channel2->CCR |= DMA_CCR_EN;
    DMA1_Channel3->CCR |= DMA_CCR_EN;
    SPI2->CR1 |= SPI_CR1_SPE;
}

static void spiInit(void)
{
    for (uint8_t pin = 12; pin <= 15; pin++)
    {
        pinAf(GPIOB, pin, 0);
        pinMode(GPIOB, pin, 2);
    }
    GPIOB->OSPEEDR |= 2UL << (14 * 2); // MISO schnell

    DMAMUX1_Channel1->CCR = 18; // SPI2 Empfang
    DMA1_Channel2->CPAR = (uint32_t)&SPI2->DR;
    DMA1_Channel2->CMAR = (uint32_t)rxBuffer;
    DMA1_Channel2->CCR = DMA_CCR_MINC;
    DMAMUX1_Channel2->CCR = 19; // SPI2 Senden
    DMA1_Channel3->CPAR = (uint32_t)&SPI2->DR;
    DMA1_Channel3->CMAR = (uint32_t)txBuffer;
    DMA1_Channel3->CCR = DMA_CCR_MINC | DMA_CCR_DIR;

    // Ende eines Rahmens: steigende Flanke an NSS (PB12)
    EXTI->EXTICR[3] = (EXTI->EXTICR[3] & ~0xFFUL) | 0x01UL; // EXTI12 = Port B
    EXTI->RTSR1 |= 1UL << 12;
    EXTI->IMR1 |= 1UL << 12;
    NVIC_SetPriority(EXTI4_15_IRQn, 1);
    NVIC_EnableIRQ(EXTI4_15_IRQn);
    spiArm();
}

void EXTI4_15_IRQHandler(void)
{
    if (!(EXTI->RPR1 & (1UL << 12)))
        return;
    EXTI->RPR1 = 1UL << 12;

    if (DMA1_Channel2->CNDTR == 0)
    {
        if (basisCommandValid((const BasisCommand *)rxBuffer))
        {
            memcpy((void *)&rxFrame, rxBuffer, BASIS_FRAME_BYTES);
            rxPending = 1;
        }
        else
            rxBad = 1;
    }
    spiArm();
}

// ------------------------------------------------------------------ Ein- und Ausgänge
static uint16_t readFuses(void)
{
    uint16_t mask = 0;
    for (uint8_t ch = 0; ch < BASIS_CHANNELS; ch++)
        if (fuseIn[ch].port->IDR & (1UL << fuseIn[ch].pin))
            mask |= (uint16_t)(1U << ch);
    return mask;
}

static void outputsOff(void)
{
    pinWrite(DRV_EN_PORT, DRV_EN_PIN, 0);
    pwmAllOff();
    outputsEnabled = 0;
}

static void applyLevels(uint16_t fuseOpen)
{
    for (uint8_t ch = 0; ch < BASIS_CHANNELS; ch++)
    {
        uint16_t l = (outputsEnabled && !((fuseOpen >> ch) & 1)) ? level[ch] : 0;
        pwmWrite(ch, basisPwmCompare(l, timing.period));
    }
}

static void ocResetPulse(void)
{
    pinWrite(OC_RESET_PORT, OC_RESET_PIN, 0);
    delayLoop(200); // einige Mikrosekunden, gefordert sind 100 ns
    if (!ocTransparent)
        pinWrite(OC_RESET_PORT, OC_RESET_PIN, 1);
}

static void buildStatus(uint16_t fuseOpen)
{
    BasisStatus s;
    memset(&s, 0, sizeof(s));
    s.flags = (outputsEnabled ? BASIS_ST_OUTPUTS_ON : 0) | (adcValid ? BASIS_ST_ADC_VALID : 0) | statusSticky;
    s.sequence = lastSequence;
    s.firmwareVersion = BASIS_FIRMWARE_VERSION;
    s.fuseOpen = fuseOpen;
    for (uint8_t i = 0; i < BASIS_ADC_COUNT; i++)
        s.adc[i] = adcValue[i];
    s.pwmFrequency = timing.actualHz;
    basisSealStatus(&s);
    __disable_irq();
    txNext = s;
    __enable_irq();
}

int main(void)
{
    RCC->IOPENR |= RCC_IOPENR_GPIOAEN | RCC_IOPENR_GPIOBEN | RCC_IOPENR_GPIOCEN | RCC_IOPENR_GPIODEN;
    RCC->APBENR2 |= RCC_APBENR2_SYSCFGEN;

    // zuerst die sicheren Pegel: Treiber gesperrt, Überstromabschaltung verriegelt
    pinWrite(DRV_EN_PORT, DRV_EN_PIN, 0);
    pinMode(DRV_EN_PORT, DRV_EN_PIN, 1);
    pinWrite(OC_RESET_PORT, OC_RESET_PIN, 1);
    pinMode(OC_RESET_PORT, OC_RESET_PIN, 1);
    pinWrite(IRQ_PORT, IRQ_PIN, 1);
    pinMode(IRQ_PORT, IRQ_PIN, 1);
    // interne Pull-downs der USB-C-Funktion an PA8, PB15, PD0 und PD2 abschalten
    SYSCFG->CFGR1 |= SYSCFG_CFGR1_UCPD1_STROBE | SYSCFG_CFGR1_UCPD2_STROBE;
    for (uint8_t ch = 0; ch < BASIS_CHANNELS; ch++)
        pinMode(fuseIn[ch].port, fuseIn[ch].pin, 0);

    clockInit();
    bootPinInit();

    RCC->AHBENR |= RCC_AHBENR_DMA1EN;
    RCC->APBENR1 |= RCC_APBENR1_TIM2EN | RCC_APBENR1_TIM3EN | RCC_APBENR1_TIM4EN | RCC_APBENR1_SPI2EN;
    RCC->APBENR2 |= RCC_APBENR2_TIM1EN | RCC_APBENR2_TIM15EN | RCC_APBENR2_TIM16EN | RCC_APBENR2_TIM17EN | RCC_APBENR2_ADCEN;

    if (RCC->CSR & RCC_CSR_IWDGRSTF)
        statusSticky |= BASIS_ST_WATCHDOG;
    RCC->CSR |= RCC_CSR_RMVF;

    // Wächter: 200 ms (interner 32-kHz-Oszillator / 32)
    IWDG->KR = 0xCCCC;
    IWDG->KR = 0x5555;
    IWDG->PR = 3;
    IWDG->RLR = 200;
    while (IWDG->SR)
    {
    }
    IWDG->KR = 0xAAAA;

    pwmConfigure(488);
    adcInit();
    buildStatus(readFuses());
    spiInit();

    uint16_t fuseApplied = 0;
    for (;;)
    {
        IWDG->KR = 0xAAAA;
        uint16_t fuseOpen = readFuses();

        if (rxBad)
        {
            rxBad = 0;
            statusSticky |= BASIS_ST_BAD_FRAME;
        }

        if (rxPending)
        {
            BasisCommand cmd;
            __disable_irq();
            memcpy(&cmd, (const void *)&rxFrame, sizeof(cmd));
            rxPending = 0;
            __enable_irq();

            lastFrameMs = msTicks;
            lastSequence = cmd.sequence;

            BasisPwmTiming wanted = basisPwmTiming(cmd.pwmFrequency);
            if (wanted.prescaler != timing.prescaler || wanted.period != timing.period)
                pwmConfigure(cmd.pwmFrequency);

            for (uint8_t ch = 0; ch < BASIS_CHANNELS; ch++)
                level[ch] = cmd.level[ch];

            ocTransparent = (cmd.flags & BASIS_CMD_OC_TRANSPARENT) ? 1 : 0;
            if (cmd.ocResetCounter != lastOcResetCounter)
            {
                lastOcResetCounter = cmd.ocResetCounter;
                ocResetPulse();
            }
            pinWrite(OC_RESET_PORT, OC_RESET_PIN, ocTransparent ? 0 : 1);

            outputsEnabled = (cmd.flags & BASIS_CMD_ENABLE) ? 1 : 0;
            applyLevels(fuseOpen);
            fuseApplied = fuseOpen;
            pinWrite(DRV_EN_PORT, DRV_EN_PIN, outputsEnabled);

            buildStatus(fuseOpen);
            statusSticky = 0; // einmal gemeldet
        }
        else if (fuseOpen != fuseApplied)
        {
            // Sicherung offen: den Kanal sofort abschalten, ohne auf die Front zu warten
            applyLevels(fuseOpen);
            fuseApplied = fuseOpen;
        }

        if (outputsEnabled && (msTicks - lastFrameMs) > FRAME_TIMEOUT_MS)
        {
            outputsOff();
            statusSticky |= BASIS_ST_TIMEOUT;
            buildStatus(fuseOpen);
        }
    }
}
