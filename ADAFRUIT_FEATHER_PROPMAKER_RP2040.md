# Adafruit Feather RP2040 Prop-Maker

**Product ID:** Adafruit 5768

## Feature Set

| Feature | Detail |
|---|---|
| **Processor** | RP2040 dual-core ARM Cortex-M0+ @ 133 MHz |
| **SRAM** | 264 KB |
| **Flash** | 8 MB QSPI |
| **Logic Level** | 3.3 V |
| **USB** | USB-C (programming, power, serial) |
| **Battery** | JST PH 2-pin LiPo/LiIon, built-in ~200 mA charger |
| **Regulator** | 3.3 V, 500 mA peak |
| **Audio Amp** | MAX98357 I2S Class-D, 3 W into 4-8 Ω speaker |
| **Accelerometer** | LIS3DH triple-axis (I2C @ 0x18), interrupt on GPIO22 |
| **NeoPixel Driver** | 5 V level-shifted output on GPIO21, power-gated via GPIO23 |
| **Onboard NeoPixel** | 1x WS2812B on GPIO4 |
| **User LED** | Red on GPIO13 |
| **Servo Header** | 3-pin 0.1″ (signal on GPIO20, V+, GND) |
| **External Button** | Terminal block on GPIO19 |
| **Speaker Terminal** | Screw terminal +/− from MAX98357 |
| **NeoPixel Terminal** | Screw terminal: data (GPIO21), GND, 5 V |
| **STEMMA QT** | JST SH I2C connector (shared I2C bus) |
| **Buttons** | Reset, Boot (GPIO7) |
| **ADC** | 4 channels, 12-bit (A0-A3) |
| **PWM** | 16 channels (all digital GPIO) |
| **I2C** | 2 buses (default on GPIO2/GPIO3) |
| **SPI** | 2 buses (default SCK GPIO14, MOSI GPIO15, MISO GPIO8) |
| **UART** | 2 (default TX GPIO0, RX GPIO1) |
| **Dimensions** | 52.1 × 22.8 × 12.2 mm |
| **Software** | CircuitPython, Arduino, MicroPython, C/C++ SDK |

## GPIO Pin List

### Feather Header Pins

| Label | GPIO | ADC | Default Peripheral | PWM | Notes |
|---|---|---|---|---|---|
| TX / D1 | GPIO0 | — | UART0 TX | PWM0 A | |
| RX / D0 | GPIO1 | — | UART0 RX | PWM0 B | |
| SDA | GPIO2 | — | I2C1 SDA | PWM1 A | Default I2C data |
| SCL | GPIO3 | — | I2C1 SCL | PWM1 B | Default I2C clock |
| D4 | GPIO4 | — | — | PWM2 A | Onboard NeoPixel |
| D5 | GPIO5 | — | — | PWM2 B | |
| D6 | GPIO6 | — | — | PWM3 A | |
| MI (MISO) | GPIO8 | — | SPI1 MISO | PWM4 A | Default SPI MISO |
| D9 | GPIO9 | — | — | PWM4 B | |
| D10 | GPIO10 | — | — | PWM5 A | |
| D11 | GPIO11 | — | — | PWM5 B | |
| D12 | GPIO12 | — | — | PWM6 A | |
| D13 / LED | GPIO13 | — | — | PWM6 B | Red LED |
| SCK | GPIO14 | — | SPI1 SCK | PWM7 A | Default SPI clock |
| MO (MOSI) | GPIO15 | — | SPI1 MOSI | PWM7 B | Default SPI MOSI |
| D24 | GPIO24 | — | — | PWM4 A | |
| D25 | GPIO25 | — | — | PWM4 B | |
| A0 | GPIO26 | ADC0 | — | PWM5 A | 12-bit analog input |
| A1 | GPIO27 | ADC1 | — | PWM5 B | 12-bit analog input |
| A2 | GPIO28 | ADC2 | — | PWM6 A | 12-bit analog input |
| A3 | GPIO29 | ADC3 | — | PWM6 B | 12-bit analog input |

### Prop-Maker Dedicated Pins (not on headers)

| Label | GPIO | Function |
|---|---|---|
| I2S_DATA | GPIO16 | I2S data → MAX98357 amp |
| I2S_BIT_CLOCK | GPIO17 | I2S BCLK → MAX98357 amp |
| I2S_WORD_SELECT | GPIO18 | I2S LRCLK → MAX98357 amp |
| EXTERNAL_BUTTON | GPIO19 | Terminal block button input |
| EXTERNAL_SERVO | GPIO20 | Servo header signal |
| EXTERNAL_NEOPIXELS | GPIO21 | NeoPixel data out (5 V level-shifted) |
| ACCELEROMETER_INTERRUPT | GPIO22 | LIS3DH interrupt |
| EXTERNAL_POWER | GPIO23 | Power gate for NeoPixels + amp (default OFF) |

### Special-Purpose Pins

| Label | GPIO | Function |
|---|---|---|
| NEOPIXEL | GPIO4 | Onboard WS2812B (shared with D4) |
| LED | GPIO13 | Red LED (shared with D13) |
| BUTTON / BOOT | GPIO7 | Bootloader button |

### Power Header Pins

| Pin | Function |
|---|---|
| USB | +5 V from USB-C |
| BAT | Battery voltage (JST connector) |
| 3V | 3.3 V regulated output (500 mA peak) |
| EN | Regulator enable (pull low to disable) |
| GND | Ground |

## Notes

- **EXTERNAL_POWER (GPIO23) defaults to OFF.** You must set it HIGH in code to enable the NeoPixel terminal and audio amplifier. This saves power during sleep.
- **Battery voltage** can be read via an analog pin through a 2×100 K voltage divider; multiply the ADC reading by 2 for actual voltage.
- **Charging jumper** on the back of the board can be cut to disable the LiPo charger (useful for AA/AAA packs).
- **LIS3DH accelerometer** shares the default I2C bus (GPIO2/GPIO3) with the STEMMA QT connector.
- **RP2040 flexible I/O:** I2C, SPI, UART, and PIO can be remapped to most GPIO via software.
- **All digital GPIO** support PWM output.
