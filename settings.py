
# Breakout pins fo pimoroni pico+ 2w custom ST7789 display
BTN_BOOT = 45

# ---------------------------------------------------------------------------
# Bluetooth configuration
# ---------------------------------------------------------------------------
# "BLE"  — use onboard Pico W BLE radio via adafruit_ble / Nordic UART Service
# "HC05" — use external HC-05 UART module on UART1 (GP8/GP9/GP6/GP7)
BT_MODE = "HC05"

# HC-05 UART module pins (UART1)
HC05_TX    = 9     # GP9  → HC-05 RXD  *** 3.3 V — use voltage divider ***
HC05_RX    = 8     # GP8  ← HC-05 TXD
HC05_EN    = 6     # GP6  → HC-05 EN   (HIGH = AT-command mode)
HC05_STATE = 7     # GP7  ← HC-05 STATE (HIGH = remote device connected)
HC05_BAUD  = 9600  # data-mode baud (default 9600; change to match your module)
"""
pin layout for pimoroni pico+ 2w custom ST7789 display breakout prototype board

  PIN           SPI    |   I2C  |   UART    |   PWM |   ADC
* GND
* 3v3
* GP26/A0   |   SCK1   |   SDA1 |   TX1     |   A5   |  0 40
* GP20      |   MISO0  |   SDA0 |   RX1     |   A2
* GP0       |   MISO0  |   SDA0 |   TX0     |   A0
* GP1       |   CSn0   |   SCL0 |   RX0     |   B0
* GP22      |   SCK0   |   SDA1 |   TX1     |   A3
* GP27/A1   |   MOSI1  |   SCL1 |   RX1     |   B5   |   1 41
* GP18      |   SCK0   |   SDA1 |   TX0     |   A1
* GP17      |   CSn0   |   SCL0 |   RX0     |   B0
* GP21      |   CSn0   |   SCL0 |   RX1     |   B2
* GP16      |   MISO0  |   SDA0 |   TX0     |   A0
* GP19      |   MOSI0  |   SCL1 |   RX0     |   B1
* 5v
* GND

"""

# GPIO Pins for the Pico+ 2w custom HUB75 display breakout prototype board
ADDR_PINS = [2, 3, 4, 5, 15]
RGB_PINS = [6, 7, 8, 9, 10, 11]
CLK_PIN = 12
LATCH_PIN = 13
OE_PIN = 14

SD_MOSI = 19
SD_MISO = 16
SD_CHIP_SEL = 17
SD_CLK = 18

I2C0_SDA = 21
I2C0_SCK = 20
I2C1_SDA = 26
I2C1_SCK = 27

UART_TX = 0
UART_RX = 1

ADC0 = 26
ADC1 = 27

# GPIO Pins for the Pimoroni Pico+ 2w custom ST7796 display breakout prototype board
DSP_DC = 11
DSP_RST = 12
DSP_CHIP_SEL = 13
DSP_MOSI = 15
DSP_MISO = 8
DSP_CLK = 14

# Quick Colors for Labels
TEXT_BLACK = 0x000000
TEXT_BLUE = 0x0000FF
TEXT_CYAN = 0x00FFFF
TEXT_GRAY = 0x8B8B8B
TEXT_GREEN = 0x00FF00
TEXT_LIGHTBLUE = 0x90C7FF
TEXT_MAGENTA = 0xFF00FF
TEXT_ORANGE = 0xFFA500
TEXT_PURPLE = 0x800080
TEXT_RED = 0xFF0000
TEXT_WHITE = 0xFFFFFF
TEXT_YELLOW = 0xFFFF00
DARK_GREEN = 0x008000
colors = [TEXT_BLUE, TEXT_CYAN, TEXT_GRAY, TEXT_GREEN, TEXT_LIGHTBLUE, TEXT_MAGENTA, TEXT_ORANGE, TEXT_PURPLE, TEXT_RED, TEXT_WHITE, TEXT_YELLOW, DARK_GREEN]

ip_colors = [
    0xFF0000,  # Red
    0x00FF00,  # Green
    0x0000FF,  # Blue
    0xFFFF00,  # Yellow
    0xFF00FF,  # Magenta
    0x00FFFF,  # Cyan
    0xFFFFFF,  # White
    0xFFA500,  # Orange
    0x800080,  # Purple
    0x008000   # Dark Green
]
