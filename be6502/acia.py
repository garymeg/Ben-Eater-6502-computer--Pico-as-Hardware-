"""
W65C51N ACIA (Asynchronous Communications Interface Adapter / UART)
Mapped at $5000-$5FFF (registers mirrored every 4 bytes: addr & 0x03).

Registers:
  $5000 (0): Data Register (Read = RX byte, Write = TX byte)
  $5001 (1): Status Register (Read = Status & clears IRQ, Write = Programmed Reset)
  $5002 (2): Command Register (Bit 1: 0 = RX IRQ enabled, 1 = RX IRQ disabled)
  $5003 (3): Control Register

Connects to CircuitPython's usb_cdc.data (for PuTTY) when enabled in boot.py,
falling back to usb_cdc.console if usb_cdc.data is unavailable.
"""


class ACIA:
    BASE_ADDR = 0x5000
    END_ADDR = 0x5FFF

    REG_DATA = 0x00
    REG_STATUS = 0x01
    REG_COMMAND = 0x02
    REG_CONTROL = 0x03

    STATUS_RDRF = 0x08  # Bit 3: Receive Data Register Full
    STATUS_TDRE = 0x10  # Bit 4: Transmit Data Register Empty
    STATUS_IRQ = 0x80   # Bit 7: Interrupt Request occurred

    CMD_IRQ_DISABLE = 0x02  # Bit 1: 1 = RX IRQ disabled, 0 = RX IRQ enabled

    def __init__(self, serial_port=None, tx_callback=None):
        self.command = self.CMD_IRQ_DISABLE
        self.control = 0x00
        self._rx_buf = bytearray()
        self._rx_head = 0
        self._irq_flag = False
        self.tx_callback = tx_callback
        self.serial = serial_port if serial_port is not None else self._detect_usb_serial()
        self.port_name = "custom" if serial_port is not None else self._port_label

    def _detect_usb_serial(self):
        self._port_label = "none"
        try:
            import usb_cdc

            if getattr(usb_cdc, "data", None) is not None:
                self._port_label = "usb_cdc.data"
                return usb_cdc.data
            if getattr(usb_cdc, "console", None) is not None:
                self._port_label = "usb_cdc.console"
                return usb_cdc.console
        except ImportError:
            pass
        return None

    def is_connected(self):
        if self.serial is None:
            return True
        return getattr(self.serial, "connected", True)

    def _has_rx(self):
        return self._rx_head < len(self._rx_buf)

    def inject_rx(self, data):
        """Append raw bytes into the RX buffer (useful for tests or scripting)."""
        if data:
            self._rx_buf.extend(data)
            if (self.command & self.CMD_IRQ_DISABLE) == 0:
                self._irq_flag = True

    def poll_rx(self):
        """Read any pending bytes from the USB serial port into the RX buffer."""
        if self.serial is None:
            return
        try:
            waiting = self.serial.in_waiting
            if waiting and waiting > 0:
                data = self.serial.read(waiting)
                if data:
                    self._rx_buf.extend(data)
                    if (self.command & self.CMD_IRQ_DISABLE) == 0:
                        self._irq_flag = True
        except Exception:
            pass

    def irq_pending(self):
        return self._irq_flag and ((self.command & self.CMD_IRQ_DISABLE) == 0)

    def _tx_byte(self, val):
        b = val & 0xFF
        if self.tx_callback is not None:
            self.tx_callback(b)
        if self.serial is not None:
            try:
                self.serial.write(bytes((b,)))
            except Exception:
                pass
        else:
            # Fallback to stdout when running without usb_cdc (e.g. host test)
            try:
                import sys
                sys.stdout.write(chr(b))
            except Exception:
                pass

    def read(self, addr):
        reg = addr & 0x03
        if reg == self.REG_DATA:
            if self._rx_head < len(self._rx_buf):
                val = self._rx_buf[self._rx_head]
                self._rx_head += 1
                if self._rx_head >= len(self._rx_buf):
                    self._rx_buf = bytearray()
                    self._rx_head = 0
                    self._irq_flag = False
                elif self._rx_head >= 64:
                    self._rx_buf = self._rx_buf[self._rx_head:]
                    self._rx_head = 0
                return val
            return 0x00
        if reg == self.REG_STATUS:
            self.poll_rx()
            status = self.STATUS_TDRE
            if self._has_rx():
                status |= self.STATUS_RDRF
            if self._irq_flag:
                status |= self.STATUS_IRQ
                self._irq_flag = False
            return status
        if reg == self.REG_COMMAND:
            return self.command
        if reg == self.REG_CONTROL:
            return self.control
        return 0x00

    def write(self, addr, val):
        val &= 0xFF
        reg = addr & 0x03
        if reg == self.REG_DATA:
            self._tx_byte(val)
        elif reg == self.REG_STATUS:
            # Programmed reset: clears RX/IRQ and disables RX interrupts
            self._rx_buf = bytearray()
            self._rx_head = 0
            self._irq_flag = False
            self.command = self.CMD_IRQ_DISABLE
            self.control = 0x00
        elif reg == self.REG_COMMAND:
            self.command = val
            if val & self.CMD_IRQ_DISABLE:
                self._irq_flag = False
            elif self._has_rx():
                self._irq_flag = True
        elif reg == self.REG_CONTROL:
            self.control = val
