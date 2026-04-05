# Adafruit Feather ESP32-S3

## Feature Set

| Feature | Detail |
|---|---|
| **Processor** | ESP32-S3 dual-core Xtensa LX7 @ 240 MHz |
| **SRAM** | 512 KB |
| **Flash** | 8 MB (no PSRAM variant, #5323) or 4 MB (2 MB PSRAM variant, #5477) |
| **PSRAM** | None (#5323) or 2 MB (#5477) |
| **WiFi** | 802.11 b/g/n, 2.4 GHz |
| **Bluetooth** | BLE 5.0 (no Classic) |
| **Antenna** | PCB trace (default); w.FL connector variant (#5885) |
| **USB** | USB-C, native USB OTG (HID, MIDI, Mass Storage, CDC) |
| **Battery** | JST PH 2-pin LiPo/LiIon, built-in charger |
| **Battery Monitor** | MAX17048 fuel gauge (I2C) |
| **Regulator** | 3.3 V |
| **Deep Sleep** | ~100 uA from LiPo |
| **NeoPixel** | 1x WS2812B on GPIO33 (power gate on GPIO21) |
| **User LED** | Red on GPIO13 |
| **STEMMA QT** | JST SH I2C connector (power switchable via GPIO7) |
| **Buttons** | Reset, BOOT0 (GPIO0) |
| **ADC** | 12-bit, 20 channels (ADC1: GPIO1-10, ADC2: GPIO11-20) |
| **Touch** | Capacitive touch on GPIO1-14 |
| **PWM** | 8 LEDC channels, any output-capable GPIO |
| **Dimensions** | 52.3 × 22.7 × 7.2 mm |
| **Software** | CircuitPython, Arduino, ESP-IDF, MicroPython |

## GPIO Pin List

### Feather Header Pins

| Label | GPIO | ADC | Touch | RTC | Notes |
|---|---|---|---|---|---|
| D0 / BOOT0 / BUTTON | GPIO0 | — | — | RTC0 | Strapping / boot button |
| D3 / SDA | GPIO3 | ADC1_CH2 | T3 | RTC3 | Default I2C data, 5 K pullup |
| D4 / SCL | GPIO4 | ADC1_CH3 | T4 | RTC4 | Default I2C clock, 5 K pullup |
| D5 | GPIO5 | ADC1_CH4 | T5 | RTC5 | General purpose |
| D6 | GPIO6 | ADC1_CH5 | T6 | RTC6 | General purpose |
| A5 / D8 | GPIO8 | ADC1_CH7 | T8 | RTC8 | Analog (reliable with WiFi) |
| D9 | GPIO9 | ADC1_CH8 | T9 | RTC9 | General purpose |
| D10 | GPIO10 | ADC1_CH9 | T10 | RTC10 | General purpose |
| D11 | GPIO11 | ADC2_CH0 | T11 | RTC11 | General purpose |
| D12 | GPIO12 | ADC2_CH1 | T12 | RTC12 | General purpose |
| D13 / LED | GPIO13 | ADC2_CH2 | T13 | RTC13 | Red LED |
| A4 / D14 | GPIO14 | ADC2_CH3 | T14 | RTC14 | Analog |
| A3 / D15 | GPIO15 | ADC2_CH4 | — | RTC15 | Analog |
| A2 / D16 | GPIO16 | ADC2_CH5 | — | RTC16 | Analog |
| A1 / D17 | GPIO17 | ADC2_CH6 | — | RTC17 | Analog |
| A0 / D18 | GPIO18 | ADC2_CH7 | — | RTC18 | Analog |
| MOSI / D35 | GPIO35 | — | — | — | Default SPI MOSI |
| SCK / D36 | GPIO36 | — | — | — | Default SPI clock |
| MISO / D37 | GPIO37 | — | — | — | Default SPI MISO |
| RX / D38 | GPIO38 | — | — | — | Default UART RX |
| TX / D39 | GPIO39 | — | — | — | Default UART TX |

### Internal / Non-Header Pins

| Label | GPIO | Notes |
|---|---|---|
| I2C_POWER | GPIO7 | STEMMA QT power gate (ADC1_CH6, T7) |
| USB D− | GPIO19 | Native USB |
| USB D+ | GPIO20 | Native USB |
| NEOPIXEL_POWER | GPIO21 | NeoPixel power gate |
| NEOPIXEL | GPIO33 | WS2812B data |

### Power Header Pins

| Pin | Function |
|---|---|
| USB | +5 V from USB-C |
| BAT | Battery voltage |
| 3V | 3.3 V regulated output |
| EN | Regulator enable (active high) |
| GND | Ground |

## Notes

- **ADC2 unreliable with WiFi active.** Use ADC1 channels (GPIO1-10) for analog reads when WiFi is on.
- **GPIO26-32** are used internally for flash/PSRAM and are not available.
- **GPIO19/20** are used for native USB and are not broken out.
- **Strapping pins:** GPIO0 and GPIO3 have boot-time significance.
- **Peripheral routing:** ESP32-S3 signal matrix allows I2C, SPI, UART, I2S, and PWM on nearly any GPIO.
- **RTC wake:** GPIO0-21 can wake the chip from deep sleep.
