"""
Configuration for the Ben Eater 6502 Computer Emulator.

Stages match Ben Eater's 6502 video series:
  1: NOP sled (data bus hardwired to $EA, address bus counting up)
  2: ROM + VIA (blinking LEDs on PORTB $6000)
  3: RAM + VIA + LCD (stack, subroutines, HD44780 16x2 LCD)
  4: Full build with 6551 ACIA UART over USB serial for PuTTY
"""

# Combined Action Replay 65C02 Monitor and Microsoft BASIC 32 KB ROM
ROM_PATH = "be6502/roms/ar_basic.bin"

# Hardware stage (1..4). Stage 4 enables all chips including ACIA UART.
STAGE = 4

# Optional: drive physical GPIO LEDs/LCD on GP2-GP9 (data) & GP10-GP12 (E/RW/RS)
# Leave False when running purely via USB serial / REPL.
ENABLE_GPIO_VIA = False

# Optional debug trace output to CircuitPython console (usb_cdc.console)
TRACE_CPU = False
PRINT_LCD_TO_CONSOLE = True

# Wait for PuTTY to open usb_cdc.data before booting the 6502 (so banner isn't missed)
WAIT_FOR_PUTTY = True

# Clock throttling: 0 = full speed; > 0 = delay in seconds between instructions
CLOCK_DELAY = 0.0

# How often (in CPU steps) to poll USB CDC / yield briefly
IO_POLL_INTERVAL = 32

# Virtual Datasette tape drive settings (attached to VIA PA0-PA3 + CA1)
TAPE_DIR = "tapes"
DEFAULT_TAPE = "default.tap"
TAPE_VERBOSE = True

# Optional memory-mapped VIC / CRTC Video Chip ($4000-$4FFF)
# Set ENABLE_VIC = False to keep $4000-$4FFF unmapped (pure base BE6502).
ENABLE_VIC = True
VIC_ENABLE_DISPLAY = True
VIC_MIRROR_SERIAL = True     # Reflect ACIA serial output on ST7796S (CTRL bit 5)
VIC_ZOOM_2X = True           # True = 29x19 @ 2x (16x16 chars, 8px border); False = 40x25 @ 1x
VIC_FRAME_CYCLES = 16667
VIC_REFRESH_INTERVAL = 0.05  # Max 20 Hz SPI display flush

# ST7796S 480x320 SPI pinout (matches Pico_P2w_settings.py breakout board)
VIC_DISPLAY_PINS = {
    "sck": "GP14",
    "mosi": "GP15",
    "miso": "GP8",
    "cs": "GP13",
    "dc": "GP11",
    "rst": "GP12",
    "bl": None,
    "baudrate": 40_000_000,
    "rotation": 0,
}
