"""
CircuitPython boot configuration for be6502.
Enables both the REPL console (usb_cdc.console) and a dedicated second
USB serial port (usb_cdc.data) for the emulated 6551 ACIA UART / PuTTY.
"""

import usb_cdc

usb_cdc.enable(console=True, data=True)
