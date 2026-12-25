"""
BE6502 VIC / CRTC Memory-Mapped Video Chip ($4000-$4FFF, 4 KB).

Drops cleanly into the unused $4000-$4FFF slot of Ben Eater's 6502 memory map
with zero modifications to RAM, ACIA, VIA, LCD, Tape, BASIC, or Monitor.

Memory Map ($4000-$4FFF):
  $4000-$43E7 (1000 B): 40x25 Screen RAM (bit 7=0 -> fixed ROM; bit 7=1 -> RAM)
  $43E8-$43FF (  24 B): Spare Screen RAM
  $4400-$47E7 (1000 B): 40x25 Color RAM (lo nibble = FG 0-15, hi nibble = BG 0-15)
  $47E8-$47FF (  24 B): Spare Color RAM
  $4800-$4BFF (1024 B): Custom Charset RAM (128 x 8B glyphs for chars $80-$FF)
  $4C00-$4C0F (  16 B): VIC Control, Cursor, Status, Frame, Blitter & PutChar Regs
  $4C10-$4C3F (  48 B): 16-Color Programmable RGB888 Palette (3 bytes/color)
  $4C40-$4C7F (  64 B): 8 Hardware Sprites (8 bytes each)

Hybrid Charset Behavior:
  - Characters $00-$7F ALWAYS decode from internal ROM_CHARSET_LOWER so ASCII
    text can never be corrupted.
  - Characters $80-$FF decode from Custom Charset RAM ($4800-$4BFF).
  - Hard boot / power-on copies ROM_CHARSET_UPPER into $4800-$4BFF so all 256
    glyphs are usable immediately.
  - Soft reset (soft_reset()) preserves $4800-$4BFF (and screen/color RAM).
"""

import time
from .charset import ROM_CHARSET_LOWER, ROM_CHARSET_UPPER

# Classic Commodore 64 (Colodore) 16-color default palette
DEFAULT_C64_PALETTE = (
    0x000000,  #  0: Black
    0xFFFFFF,  #  1: White
    0x813338,  #  2: Red
    0x75CEC8,  #  3: Cyan
    0x8E3C97,  #  4: Purple
    0x56AC4D,  #  5: Green
    0x2E2C9B,  #  6: Blue
    0xEDF171,  #  7: Yellow
    0x8E5029,  #  8: Orange
    0x553800,  #  9: Brown
    0xC46C71,  # 10: Light Red
    0x4A4A4A,  # 11: Dark Grey
    0x7B7B7B,  # 12: Medium Grey
    0xA9FF9F,  # 13: Light Green
    0x706DEB,  # 14: Light Blue
    0xB2B2B2,  # 15: Light Grey
)


class VIC:
    BASE_ADDR = 0x4000
    END_ADDR = 0x4FFF

    COLS = 40
    ROWS = 25
    SCREEN_BYTES = COLS * ROWS  # 1000

    # Register offsets (relative to $4000)
    OFF_SCREEN   = 0x000
    OFF_COLOR    = 0x400
    OFF_CHAR_RAM = 0x800
    OFF_CTRL     = 0xC00
    OFF_BORDER   = 0xC01
    OFF_BGCOL    = 0xC02
    OFF_STATUS   = 0xC03
    OFF_FRAME    = 0xC04
    OFF_CUR_X    = 0xC05
    OFF_CUR_Y    = 0xC06
    OFF_CMD      = 0xC07
    OFF_FGCOL    = 0xC08
    OFF_PUTCH    = 0xC09
    OFF_PALETTE  = 0xC10
    OFF_SPRITES  = 0xC40

    # CTRL register bits
    CTRL_ENABLE     = 0x01  # Display enabled
    CTRL_ZOOM_2X    = 0x02  # 0 = 40x25 (1x, 80x60 border), 1 = 29x19 (2x, 8px border)
    CTRL_VBLANK_IRQ = 0x04  # Assert CPU IRQ on VBLANK
    CTRL_CUR_EN     = 0x08  # Show hardware text cursor
    CTRL_CUR_BLINK  = 0x10  # Blink hardware text cursor
    CTRL_MIRROR_SER = 0x20  # Mirror ACIA serial TX output to VIC console (PUTCH)

    # STATUS register bits
    STATUS_IN_VBLANK = 0x01
    STATUS_IRQ       = 0x80

    # CMD register values ($4C07)
    CMD_CLEAR           = 0x01
    CMD_SCROLL_UP       = 0x02
    CMD_LOAD_UPPER_ROM  = 0x03
    CMD_LOAD_LOWER_ROM  = 0x04
    CMD_LOAD_INVERT_ROM = 0x05
    CMD_REDRAW          = 0x06

    def __init__(
        self,
        backend=None,
        frame_cycles=16667,
        min_refresh_s=0.05,
        show_banner=True,
        mirror_serial=True,
        zoom_2x=True,
    ):
        self.backend = backend
        self.frame_cycles = frame_cycles
        self.min_refresh_s = min_refresh_s
        self.mirror_serial_default = mirror_serial
        self.zoom_2x_default = zoom_2x

        # 4 KB backing memories
        self.screen = bytearray(1024)
        self.color = bytearray(1024)
        self.char_ram = bytearray(1024)  # $4800-$4BFF (chars $80-$FF)
        self.palette_bytes = bytearray(48)
        self.palette_rgb = [0] * 16
        self.sprites = bytearray(64)     # 8 sprites x 8 bytes

        # Registers
        self.ctrl = (
            self.CTRL_ENABLE
            | self.CTRL_CUR_EN
            | self.CTRL_CUR_BLINK
            | (self.CTRL_ZOOM_2X if zoom_2x else 0)
            | (self.CTRL_MIRROR_SER if mirror_serial else 0)
        )
        self.border_col = 14
        self.bg_col = 6
        self.fg_col = 14
        self.cur_x = 0
        self.cur_y = 0
        self.frame = 0
        self._vblank_irq_flag = False
        self._in_vblank = False
        self._cycle_accum = 0
        now = time.monotonic()
        self._last_refresh = now
        self._last_blink = now
        self._esc_state = 0

        # Dirty tracking for fast incremental displayio updates
        self._full_redraw = True
        self._dirty_cells = set()
        self._dirty_glyphs = set()
        self._dirty_sprites = 0xFF
        self._dirty_palette = 0xFFFF
        self._border_dirty = True
        self._ctrl_dirty = True
        self._cursor_dirty = True
        self._cursor_blink_on = True

        self.hard_reset(show_banner=show_banner)

    def hard_reset(self, show_banner=False):
        """Power-on / hard reset: copies upper-128 ROM glyphs into $4800-$4BFF."""
        # Copy upper-128 graphics ROM into programmable Charset RAM ($4800-$4BFF)
        self.char_ram[:] = ROM_CHARSET_UPPER

        # Initialize default C64 16-color palette
        for i, rgb in enumerate(DEFAULT_C64_PALETTE):
            self.palette_rgb[i] = rgb
            b = i * 3
            self.palette_bytes[b] = (rgb >> 16) & 0xFF
            self.palette_bytes[b + 1] = (rgb >> 8) & 0xFF
            self.palette_bytes[b + 2] = rgb & 0xFF

        for i in range(64):
            self.sprites[i] = 0

        self.ctrl = (
            self.CTRL_ENABLE
            | self.CTRL_CUR_EN
            | self.CTRL_CUR_BLINK
            | (self.CTRL_ZOOM_2X if self.zoom_2x_default else 0)
            | (self.CTRL_MIRROR_SER if self.mirror_serial_default else 0)
        )
        self.border_col = 14
        self.bg_col = 6
        self.fg_col = 14
        self.cur_x = 0
        self.cur_y = 0
        self.frame = 0
        self._vblank_irq_flag = False
        self._in_vblank = False
        self._cycle_accum = 0
        self._esc_state = 0

        self.clear_screen()
        if show_banner:
            self._write_boot_banner()

        self._dirty_palette = 0xFFFF
        self._dirty_sprites = 0xFF
        self._border_dirty = True
        self._ctrl_dirty = True
        self._cursor_dirty = True
        self._full_redraw = True
        self.flush(force=True)

    def soft_reset(self):
        """
        6502 soft reset: clears pending VBLANK IRQ and hides sprites,
        but intentionally PRESERVES Custom Charset RAM ($4800-$4BFF) and Screen/Color RAM.
        """
        self._vblank_irq_flag = False
        self._in_vblank = False
        self.ctrl &= ~self.CTRL_VBLANK_IRQ

    def _write_boot_banner(self):
        lines = (
            " ** BE6502 VIC VIDEO READY **",
            " 256 HYBRID GLYPHS | 16 COL",
            " $4000 SCR $4400 COL $4800",
        )
        attr = ((self.bg_col & 0x0F) << 4) | (self.fg_col & 0x0F)
        for row, text in enumerate(lines):
            base = (row + 1) * self.COLS
            for col, ch in enumerate(text):
                if col < self.COLS:
                    self.screen[base + col] = ord(ch) & 0xFF
                    self.color[base + col] = attr
        self.cur_x = 0
        self.cur_y = 5

    def get_glyph(self, ch):
        """
        Hybrid character decoder:
          bit 7 = 0 ($00-$7F): fixed internal ROM_CHARSET_LOWER
          bit 7 = 1 ($80-$FF): programmable Custom Charset RAM ($4800-$4BFF)
        """
        ch &= 0xFF
        if ch < 0x80:
            off = ch * 8
            return ROM_CHARSET_LOWER[off : off + 8]
        off = (ch - 0x80) * 8
        return self.char_ram[off : off + 8]

    def clear_screen(self):
        attr = ((self.bg_col & 0x0F) << 4) | (self.fg_col & 0x0F)
        for i in range(self.SCREEN_BYTES):
            self.screen[i] = 0x20
            self.color[i] = attr
        self.cur_x = 0
        self.cur_y = 0
        self._dirty_cells.clear()
        self._full_redraw = True
        self._cursor_dirty = True

    def scroll_up(self):
        cols = self.COLS
        max_rows = 19 if (self.ctrl & self.CTRL_ZOOM_2X) else self.ROWS
        total = max_rows * cols
        limit = (max_rows - 1) * cols
        self.screen[0:limit] = self.screen[cols:total]
        self.color[0:limit] = self.color[cols:total]
        attr = ((self.bg_col & 0x0F) << 4) | (self.fg_col & 0x0F)
        for i in range(limit, total):
            self.screen[i] = 0x20
            self.color[i] = attr
        if (
            self.backend is not None
            and not self._full_redraw
            and not self._dirty_cells
            and not self._dirty_glyphs
        ):
            if not self.backend.scroll_up(self.bg_col, max_rows):
                self._full_redraw = True
        else:
            self._dirty_cells.clear()
            self._full_redraw = True

    def mirror_tx(self, val):
        """ACIA TX mirror hook: echoes serial output to VIC when CTRL bit 5 is set."""
        if self.ctrl & self.CTRL_MIRROR_SER:
            self.put_char(val)

    def put_char(self, val):
        """Hardware console print ($4C09): prints char at (cur_x, cur_y) with VT100 ESC[K."""
        val &= 0xFF
        max_cols = 29 if (self.ctrl & self.CTRL_ZOOM_2X) else self.COLS
        max_rows = 19 if (self.ctrl & self.CTRL_ZOOM_2X) else self.ROWS

        # Handle ANSI/VT100 escape sequences (e.g. ESC[K clear-to-EOL from .A overtype)
        if self._esc_state == 1:
            if val == 0x5B:  # '['
                self._esc_state = 2
            else:
                self._esc_state = 0
            return
        if self._esc_state == 2:
            if 0x40 <= val <= 0x7E:
                self._esc_state = 0
                if val == 0x4B:  # 'K' -> Clear from cursor to end of line
                    attr = ((self.bg_col & 0x0F) << 4) | (self.fg_col & 0x0F)
                    row_base = self.cur_y * self.COLS
                    for c in range(self.cur_x, max_cols):
                        idx = row_base + c
                        if self.screen[idx] != 0x20 or self.color[idx] != attr:
                            self.screen[idx] = 0x20
                            self.color[idx] = attr
                            if not self._full_redraw:
                                self._dirty_cells.add(idx)
            return

        if val == 0x1B:  # ESC
            self._esc_state = 1
            return
        if val == 0x00 or val == 0x07:  # Ignore NUL / BEL
            return
        if val == 0x0C:  # Form feed -> clear screen
            self.clear_screen()
            return
        if val == 0x0D:  # CR
            self.cur_x = 0
            self._cursor_dirty = True
            return
        if val == 0x0A:  # LF
            self.cur_y += 1
            if self.cur_y >= max_rows:
                self.cur_y = max_rows - 1
                self.scroll_up()
            self._cursor_dirty = True
            return
        if val == 0x08:  # Non-destructive backspace (Monitor sends BS, ' ', BS)
            if self.cur_x > 0:
                self.cur_x -= 1
                self._cursor_dirty = True
            return

        idx = self.cur_y * self.COLS + self.cur_x
        attr = ((self.bg_col & 0x0F) << 4) | (self.fg_col & 0x0F)
        self.screen[idx] = val
        self.color[idx] = attr
        if not self._full_redraw:
            self._dirty_cells.add(idx)

        self.cur_x += 1
        if self.cur_x >= max_cols:
            self.cur_x = 0
            self.cur_y += 1
            if self.cur_y >= max_rows:
                self.cur_y = max_rows - 1
                self.scroll_up()
        self._cursor_dirty = True

    def _exec_cmd(self, cmd):
        if cmd == self.CMD_CLEAR:
            self.clear_screen()
        elif cmd == self.CMD_SCROLL_UP:
            self.scroll_up()
        elif cmd == self.CMD_LOAD_UPPER_ROM:
            self.char_ram[:] = ROM_CHARSET_UPPER
            self._full_redraw = True
            self._dirty_sprites = 0xFF
        elif cmd == self.CMD_LOAD_LOWER_ROM:
            self.char_ram[:] = ROM_CHARSET_LOWER
            self._full_redraw = True
            self._dirty_sprites = 0xFF
        elif cmd == self.CMD_LOAD_INVERT_ROM:
            for i in range(1024):
                self.char_ram[i] = ROM_CHARSET_LOWER[i] ^ 0xFF
            self._full_redraw = True
            self._dirty_sprites = 0xFF
        elif cmd == self.CMD_REDRAW:
            self._full_redraw = True
            self._dirty_sprites = 0xFF
            self._border_dirty = True

    def irq_pending(self):
        return self._vblank_irq_flag and ((self.ctrl & self.CTRL_VBLANK_IRQ) != 0)

    def tick(self, cycles=1):
        """Advance VIC frame counter by `cycles` 6502 CPU cycles."""
        if cycles <= 0:
            return
        self._cycle_accum += cycles
        # Short VBLANK active window at the top of each frame
        self._in_vblank = self._cycle_accum < 500
        if self._cycle_accum >= self.frame_cycles:
            self._cycle_accum -= self.frame_cycles
            self.frame = (self.frame + 1) & 0xFF
            self._in_vblank = True
            if self.ctrl & self.CTRL_VBLANK_IRQ:
                self._vblank_irq_flag = True
            self.flush(force=False)

    def read(self, addr):
        off = addr & 0x0FFF
        if off < 0x400:
            return self.screen[off]
        if off < 0x800:
            return self.color[off - 0x400]
        if off < 0xC00:
            return self.char_ram[off - 0x800]

        if off == self.OFF_CTRL:
            return self.ctrl
        if off == self.OFF_BORDER:
            return self.border_col
        if off == self.OFF_BGCOL:
            return self.bg_col
        if off == self.OFF_STATUS:
            st = (self.STATUS_IRQ if self._vblank_irq_flag else 0) | (
                self.STATUS_IN_VBLANK if self._in_vblank else 0
            )
            self._vblank_irq_flag = False
            return st
        if off == self.OFF_FRAME:
            return self.frame
        if off == self.OFF_CUR_X:
            return self.cur_x
        if off == self.OFF_CUR_Y:
            return self.cur_y
        if off == self.OFF_FGCOL:
            return self.fg_col
        if self.OFF_PALETTE <= off < self.OFF_PALETTE + 48:
            return self.palette_bytes[off - self.OFF_PALETTE]
        if self.OFF_SPRITES <= off < self.OFF_SPRITES + 64:
            return self.sprites[off - self.OFF_SPRITES]
        return 0x00

    def write(self, addr, val):
        off = addr & 0x0FFF
        val &= 0xFF

        if off < 0x400:
            if self.screen[off] != val:
                self.screen[off] = val
                if off < self.SCREEN_BYTES and not self._full_redraw:
                    self._dirty_cells.add(off)
            return

        if off < 0x800:
            idx = off - 0x400
            if self.color[idx] != val:
                self.color[idx] = val
                if idx < self.SCREEN_BYTES and not self._full_redraw:
                    self._dirty_cells.add(idx)
            return

        if off < 0xC00:
            idx = off - 0x800
            if self.char_ram[idx] != val:
                self.char_ram[idx] = val
                glyph_code = 0x80 + (idx >> 3)
                self._dirty_glyphs.add(glyph_code)
            return

        if off == self.OFF_CTRL:
            self.ctrl = val
            if not (val & self.CTRL_VBLANK_IRQ):
                self._vblank_irq_flag = False
            self._ctrl_dirty = True
            self._cursor_dirty = True
        elif off == self.OFF_BORDER:
            self.border_col = val & 0x0F
            self._border_dirty = True
        elif off == self.OFF_BGCOL:
            self.bg_col = val & 0x0F
        elif off == self.OFF_CUR_X:
            self.cur_x = val % self.COLS
            self._cursor_dirty = True
        elif off == self.OFF_CUR_Y:
            self.cur_y = val % self.ROWS
            self._cursor_dirty = True
        elif off == self.OFF_CMD:
            self._exec_cmd(val)
        elif off == self.OFF_FGCOL:
            self.fg_col = val & 0x0F
            self._cursor_dirty = True
        elif off == self.OFF_PUTCH:
            self.put_char(val)
        elif self.OFF_PALETTE <= off < self.OFF_PALETTE + 48:
            p_off = off - self.OFF_PALETTE
            self.palette_bytes[p_off] = val
            ci = p_off // 3
            b = ci * 3
            rgb = (
                (self.palette_bytes[b] << 16)
                | (self.palette_bytes[b + 1] << 8)
                | self.palette_bytes[b + 2]
            )
            self.palette_rgb[ci] = rgb
            self._dirty_palette |= (1 << ci)
            if ci == self.border_col:
                self._border_dirty = True
            self._dirty_sprites = 0xFF
            self._cursor_dirty = True
        elif self.OFF_SPRITES <= off < self.OFF_SPRITES + 64:
            s_off = off - self.OFF_SPRITES
            if self.sprites[s_off] != val:
                self.sprites[s_off] = val
                self._dirty_sprites |= (1 << (s_off >> 3))

    def flush(self, force=False):
        """Flush any dirty screen/charset/sprite/palette updates to the display backend."""
        be = self.backend
        if be is None:
            return False

        now = time.monotonic()
        if not force and (now - self._last_refresh) < self.min_refresh_s:
            return False

        # Wall-clock 2 Hz cursor blink toggle (smooth even while 6502 polls ACIA)
        if (self.ctrl & self.CTRL_CUR_EN) and (self.ctrl & self.CTRL_CUR_BLINK):
            if (now - self._last_blink) >= 0.5:
                self._last_blink = now
                self._cursor_blink_on = not self._cursor_blink_on
                self._cursor_dirty = True

        # Expand any modified custom RAM glyphs ($80-$FF) into affected cells & sprites
        if self._dirty_glyphs:
            dg = self._dirty_glyphs
            if not self._full_redraw:
                scr = self.screen
                dc = self._dirty_cells
                for idx in range(self.SCREEN_BYTES):
                    if scr[idx] in dg:
                        dc.add(idx)
            for s in range(8):
                if self.sprites[s * 8 + 3] in dg:
                    self._dirty_sprites |= (1 << s)
            dg.clear()

        changed = False

        if self._dirty_palette:
            for ci in range(16):
                if self._dirty_palette & (1 << ci):
                    be.set_palette_color(ci, self.palette_rgb[ci])
            self._dirty_palette = 0
            changed = True

        if self._border_dirty:
            be.set_border_color(self.palette_rgb[self.border_col])
            self._border_dirty = False
            changed = True

        if self._ctrl_dirty:
            be.set_display_enabled((self.ctrl & self.CTRL_ENABLE) != 0)
            be.set_zoom_mode((self.ctrl & self.CTRL_ZOOM_2X) != 0)
            self._ctrl_dirty = False
            changed = True

        if self._full_redraw:
            scr = self.screen
            col_ram = self.color
            for idx in range(self.SCREEN_BYTES):
                ch = scr[idx]
                attr = col_ram[idx]
                be.draw_cell(
                    idx % self.COLS,
                    idx // self.COLS,
                    self.get_glyph(ch),
                    attr & 0x0F,
                    (attr >> 4) & 0x0F,
                )
            self._full_redraw = False
            self._dirty_cells.clear()
            changed = True
        elif self._dirty_cells:
            scr = self.screen
            col_ram = self.color
            for idx in self._dirty_cells:
                ch = scr[idx]
                attr = col_ram[idx]
                be.draw_cell(
                    idx % self.COLS,
                    idx // self.COLS,
                    self.get_glyph(ch),
                    attr & 0x0F,
                    (attr >> 4) & 0x0F,
                )
            self._dirty_cells.clear()
            changed = True

        if self._cursor_dirty:
            vis = bool(self.ctrl & self.CTRL_CUR_EN) and (
                self._cursor_blink_on or not (self.ctrl & self.CTRL_CUR_BLINK)
            )
            be.update_cursor(vis, self.cur_x, self.cur_y, self.palette_rgb[self.fg_col])
            self._cursor_dirty = False
            changed = True

        if self._dirty_sprites:
            for s in range(8):
                if self._dirty_sprites & (1 << s):
                    b = s * 8
                    x = self.sprites[b] | ((self.sprites[b + 1] & 0x01) << 8)
                    y = self.sprites[b + 2]
                    glyph = self.sprites[b + 3]
                    c_idx = self.sprites[b + 4] & 0x0F
                    flags = self.sprites[b + 5]
                    be.update_sprite(
                        s,
                        bool(flags & 0x01),
                        x,
                        y,
                        bool(flags & 0x02),
                        bool(flags & 0x04),
                        bool(flags & 0x08),
                        self.get_glyph(glyph),
                        self.palette_rgb[c_idx],
                    )
            self._dirty_sprites = 0
            changed = True

        if changed:
            be.refresh()
            self._last_refresh = now
        return changed

    def get_text_lines(self):
        """Return 25 ASCII strings representing the 40x25 Screen RAM (for REPL/tests)."""
        lines = []
        for row in range(self.ROWS):
            base = row * self.COLS
            chars = []
            for col in range(self.COLS):
                b = self.screen[base + col]
                chars.append(chr(b) if 0x20 <= b <= 0x7E else "?")
            lines.append("".join(chars))
        return lines

    def render_text(self):
        """Render a boxed 40x25 text snapshot for debugging without a display."""
        border = "+" + ("-" * self.COLS) + "+"
        body = ["|" + line + "|" for line in self.get_text_lines()]
        return "\n".join([border] + body + [border])
