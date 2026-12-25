"""
HD44780 16x2 Character LCD controller attached to the 65C22 VIA.
PORTB (D0-D7 in 8-bit mode, or D4-D7 on PB4-PB7 in 4-bit mode) carries data/instructions.
PORTA bit 7 = E (Enable), bit 6 = RW (Read/Write), bit 5 = RS (Register Select).
"""


class HD44780LCD:
    def __init__(self, print_to_console=True):
        self.cols = 16
        self.rows = 2
        self.ddram = bytearray(b" " * 128)
        self.cursor = 0
        self.increment = True
        self.display_on = True
        self.four_bit = False
        self._nibble_high = None
        self._read_low_nibble = False
        self.prev_e = 0
        self.print_to_console = print_to_console
        self._last_rendered = ""

    def clear(self):
        for i in range(128):
            self.ddram[i] = 0x20  # ASCII space
        self.cursor = 0

    def get_lines(self):
        line1 = bytes(self.ddram[0x00:0x10]).decode("ascii", "replace")
        line2 = bytes(self.ddram[0x40:0x50]).decode("ascii", "replace")
        return line1, line2

    def render_text(self):
        line1, line2 = self.get_lines()
        return "+----------------+\n|" + line1 + "|\n|" + line2 + "|\n+----------------+"

    def _notify(self):
        if self.print_to_console:
            rendered = self.render_text()
            if rendered != self._last_rendered:
                self._last_rendered = rendered
                print("[LCD]\n" + rendered)

    def update_signals(self, porta, portb, rw_callback=None):
        """
        Called when VIA PORTA changes.
        Returns an integer value if RW=1 and E=1 (busy flag / status read), else None.
        """
        e = (porta >> 7) & 1
        rw = (porta >> 6) & 1
        rs = (porta >> 5) & 1

        read_val = None
        if rw == 1 and e == 1:
            if self.four_bit:
                # 4-bit status read: high nibble (BF + AC6..AC4) then low nibble (AC3..AC0)
                if self.prev_e == 0:
                    if not self._read_low_nibble:
                        read_val = self.cursor & 0x70
                        self._read_low_nibble = True
                    else:
                        read_val = (self.cursor & 0x0F) << 4
                        self._read_low_nibble = False
                else:
                    read_val = ((self.cursor & 0x0F) << 4) if self._read_low_nibble else (self.cursor & 0x70)
            else:
                # 8-bit status read: Bit 7 = Busy flag (0 = ready), bits 6..0 = address counter
                read_val = self.cursor & 0x7F
            self.prev_e = e
            return read_val

        # Latch data/command on rising edge of E (0 -> 1)
        if self.prev_e == 0 and e == 1 and rw == 0:
            self._read_low_nibble = False
            if self.four_bit:
                if self._nibble_high is None:
                    self._nibble_high = portb & 0xF0
                else:
                    val = self._nibble_high | ((portb >> 4) & 0x0F)
                    self._nibble_high = None
                    if rs == 0:
                        self._execute_command(val)
                    else:
                        self._write_data(val)
            else:
                if rs == 0:
                    self._execute_command(portb & 0xFF)
                else:
                    self._write_data(portb & 0xFF)

        self.prev_e = e
        return read_val

    def _execute_command(self, cmd):
        if cmd == 0x01:
            self.clear()
            self._notify()
        elif cmd == 0x02:
            self.cursor = 0
        elif (cmd & 0xFC) == 0x04:
            self.increment = bool(cmd & 0x02)
        elif (cmd & 0xF8) == 0x08:
            self.display_on = bool(cmd & 0x04)
        elif (cmd & 0xE0) == 0x20:
            # Function set: bit 4 (DL) = 1 for 8-bit, 0 for 4-bit
            self.four_bit = (cmd & 0x10) == 0
            self._nibble_high = None
            self._read_low_nibble = False
        elif cmd & 0x80:
            # Set DDRAM address
            self.cursor = cmd & 0x7F

    def _write_data(self, val):
        self.ddram[self.cursor & 0x7F] = val if 0x20 <= val <= 0x7E else 0x20
        if self.increment:
            self.cursor = (self.cursor + 1) & 0x7F
        else:
            self.cursor = (self.cursor - 1) & 0x7F
        self._notify()
