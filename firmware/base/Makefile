# Basis-Firmware bauen:  make CMSIS_DEVICE=<cmsis_device_g0> CMSIS_CORE=<cmsis_core>
# (beide von github.com/STMicroelectronics; setup.sh holt sie nach build/)
CC      = arm-none-eabi-gcc
OBJCOPY = arm-none-eabi-objcopy
SIZE    = arm-none-eabi-size
CMSIS_DEVICE ?= ../build/cmsis_device_g0
CMSIS_CORE   ?= ../build/cmsis_core
OUT     ?= out

CFLAGS  = -mcpu=cortex-m0plus -mthumb -Os -g -Wall -Wextra -ffunction-sections -fdata-sections \
          -DSTM32G0B1xx -I. -I$(CMSIS_DEVICE)/Include -I$(CMSIS_CORE)/CMSIS/Core/Include
LDFLAGS = -mcpu=cortex-m0plus -mthumb -Tstm32g0b1re.ld -Wl,--gc-sections --specs=nosys.specs -Wl,-Map=$(OUT)/basis.map

SRC = main.c $(CMSIS_DEVICE)/Source/Templates/gcc/startup_stm32g0b1xx.s

all: $(OUT)/basis.bin

$(OUT)/basis.elf: $(SRC) basis_protocol.h stm32g0b1re.ld
	mkdir -p $(OUT)
	$(CC) $(CFLAGS) $(SRC) $(LDFLAGS) -o $@
	$(SIZE) $@

$(OUT)/basis.bin: $(OUT)/basis.elf
	$(OBJCOPY) -O binary $< $@

clean:
	rm -rf $(OUT)
