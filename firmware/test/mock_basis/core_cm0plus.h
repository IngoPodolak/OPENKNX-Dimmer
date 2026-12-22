#pragma once
// Ersatz für den CMSIS-Kern: nur was base/main.c braucht, auf dem Rechner lauffähig
#include <stdint.h>
#define __I volatile const
#define __O volatile
#define __IO volatile
#define __IM volatile const
#define __OM volatile
#define __IOM volatile
struct SysTickMock { uint32_t CTRL; }; struct NvicMock { uint32_t ICER[1], ICPR[1]; }; struct ScbMock { uint32_t VTOR; };
static SysTickMock sysTick; static NvicMock nvic; static ScbMock scb;
#define SysTick (&sysTick)
#define NVIC (&nvic)
#define SCB (&scb)
inline void __disable_irq() {} inline void __enable_irq() {} inline void NVIC_SetPriority(IRQn_Type, int) {} inline void NVIC_EnableIRQ(IRQn_Type) {} inline uint32_t SysTick_Config(uint32_t) { return 0; }
