"""
ST7796S 480x320 SPI TFT Display Backend for the be6502 VIC Video Chip.

Uses CircuitPython 11 built-in displayio / fourwire / busdisplay / bitmaptools
so zero external lib/ packages are required. Also accepts an already-initialized
displayio Display object if you prefer to pass your own ST7796S driver.

Display layout on 480x320:
  - Mode 0 (1x): 320x200 playfield (40x25 chars) centered at (80, 60) with a
                 classic wide C64-style colored border.
  - Mode 1 (2x): 232x152 playfield (29x19 chars) scaled 2x to 464x304 at (8, 8)
                 with a sleek 8px colored border on all 4 sides and 2x larger text.
  - 8 hardware sprites (8x8, 1x or 2x scale) layered above the playfield in C.
"""

# Standard ST7796S landscape 480x320 initialization sequence
_ST7796S_INIT = (
    b"\x01\x80\x78"                                      # SWRESET, 120ms
    b"\x11\x80\x78"                                      # SLPOUT, 120ms
    b"\xf0\x01\xc3"                                      # CSCON unlock 1
    b"\xf0\x01\x96"                                      # CSCON unlock 2
    b"\x36\x01\x28"                                      # MADCTL: landscape, BGR
    b"\x3a\x01\x55"                                      # COLMOD: 16-bit RGB565
    b"\xb4\x01\x01"                                      # Display inversion ctrl
    b"\xb6\x03\x80\x02\x3b"                              # Display function ctrl
    b"\xe8\x08\x40\x8a\x00\x00\x29\x19\xa5\x33"          # Output ctrl adjust
    b"\xc1\x01\x06"                                      # Power ctrl 2
    b"\xc2\x01\xa7"                                      # Power ctrl 3
    b"\xc5\x01\x18"                                      # VCOM ctrl
    b"\xe0\x0e\xf0\x09\x0b\x06\x04\x15\x2f\x54\x42\x3c\x17\x14\x18\x1b"  # +Gamma
    b"\xe1\x0e\xe0\x09\x0b\x06\x04\x03\x2b\x43\x42\x3b\x16\x14\x17\x1b"  # -Gamma
    b"\xf0\x01\x3c"                                      # CSCON lock 1
    b"\xf0\x01\x69"                                      # CSCON lock 2
    b"\x29\x80\x64"                                      # DISPON, 100ms
)


def _resolve_pin(board_mod, pin_spec):
    if pin_spec is None:
        return None
    if isinstance(pin_spec, str):
        return getattr(board_mod, pin_spec)
    return pin_spec


def create_st7796s_display(
    sck="GP14",
    mosi="GP15",
    miso="GP8",
    cs="GP13",
    dc="GP11",
    rst="GP12",
    bl=None,
    baudrate=40_000_000,
    rotation=0,
    width=480,
    height=320,
):
    """
    Initialize an ST7796S 480x320 SPI TFT.
    Uses installed `circuitpython_st7796s` if present, otherwise falls back
    to CircuitPython 11's built-in BusDisplay with _ST7796S_INIT.
    """
    import board
    import busio
    import displayio

    try:
        import fourwire
        FourWire = fourwire.FourWire
    except ImportError:
        FourWire = displayio.FourWire

    displayio.release_displays()

    miso_pin = _resolve_pin(board, miso)
    if miso_pin is not None:
        spi = busio.SPI(_resolve_pin(board, sck), MOSI=_resolve_pin(board, mosi), MISO=miso_pin)
    else:
        spi = busio.SPI(_resolve_pin(board, sck), MOSI=_resolve_pin(board, mosi))

    display_bus = FourWire(
        spi,
        command=_resolve_pin(board, dc),
        chip_select=_resolve_pin(board, cs),
        reset=_resolve_pin(board, rst),
        baudrate=baudrate,
    )

    bl_pin = _resolve_pin(board, bl)
    if bl_pin is not None:
        import digitalio
        bl_io = digitalio.DigitalInOut(bl_pin)
        bl_io.direction = digitalio.Direction.OUTPUT
        bl_io.value = True

    try:
        from circuitpython_st7796s import ST7796S
        disp = ST7796S(display_bus, width=width, height=height)
        if rotation:
            disp.rotation = rotation
        disp.auto_refresh = False
        return disp
    except ImportError:
        pass

    try:
        import busdisplay
        BusDisplay = busdisplay.BusDisplay
    except ImportError:
        BusDisplay = displayio.Display

    return BusDisplay(
        display_bus,
        _ST7796S_INIT,
        width=width,
        height=height,
        rotation=rotation,
        auto_refresh=False,
    )


class ST7796SBackend:
    """
    Fast displayio renderer for the be6502 VIC chip on a 480x320 panel.
    """

    def __init__(self, display, palette_rgb):
        import displayio
        try:
            import bitmaptools
            self._bt = bitmaptools
        except ImportError:
            self._bt = None

        self.display = display
        self.root = displayio.Group()

        # Layer 0: Border fill (15x10 scaled 32x = exact 480x320, only 75 bytes!)
        self.border_bmp = displayio.Bitmap(15, 10, 1)
        self.border_pal = displayio.Palette(1)
        self.border_pal[0] = palette_rgb[14]
        border_grp = displayio.Group(scale=32, x=0, y=0)
        border_grp.append(displayio.TileGrid(self.border_bmp, pixel_shader=self.border_pal))
        self.root.append(border_grp)

        # Layer 1: 320x200 4-bit indexed playfield (31.25 KB RAM, 16 colors)
        self.fb = displayio.Bitmap(320, 200, 16)
        self.palette = displayio.Palette(16)
        for i, rgb in enumerate(palette_rgb):
            self.palette[i] = rgb
        self.playfield_grp = displayio.Group(scale=1, x=80, y=60)
        self.playfield_grp.append(displayio.TileGrid(self.fb, pixel_shader=self.palette))
        self.root.append(self.playfield_grp)

        # Layer 2: Hardware underline cursor
        self.cursor_bmp = displayio.Bitmap(8, 2, 1)
        self.cursor_pal = displayio.Palette(1)
        self.cursor_pal[0] = palette_rgb[14]
        self.cursor_tg = displayio.TileGrid(self.cursor_bmp, pixel_shader=self.cursor_pal)
        self.cursor_tg.hidden = True
        self.playfield_grp.append(self.cursor_tg)

        # Layers 3..10: 8 hardware sprites (8x8 1-bit with transparent index 0)
        self.sprites = []
        for _ in range(8):
            bmp = displayio.Bitmap(8, 8, 2)
            pal = displayio.Palette(2)
            pal.make_transparent(0)
            pal[1] = palette_rgb[1]
            sgrp = displayio.Group(scale=1, x=0, y=0)
            tg = displayio.TileGrid(bmp, pixel_shader=pal)
            sgrp.append(tg)
            sgrp.hidden = True
            self.playfield_grp.append(sgrp)
            self.sprites.append((sgrp, bmp, pal))

        self._cell_buf = bytearray(64)
        self._zoom_2x = False

        # Slim right & bottom 8px border masks for 2x mode (464x304 at x=8, y=8)
        rb_bmp = displayio.Bitmap(1, 40, 1)
        self._right_border = displayio.Group(scale=8, x=472, y=0)
        self._right_border.append(displayio.TileGrid(rb_bmp, pixel_shader=self.border_pal))
        self._right_border.hidden = True
        self.root.append(self._right_border)

        bb_bmp = displayio.Bitmap(60, 1, 1)
        self._bottom_border = displayio.Group(scale=8, x=0, y=312)
        self._bottom_border.append(displayio.TileGrid(bb_bmp, pixel_shader=self.border_pal))
        self._bottom_border.hidden = True
        self.root.append(self._bottom_border)

        self.display.root_group = self.root

    def set_palette_color(self, idx, rgb):
        self.palette[idx & 0x0F] = rgb

    def set_border_color(self, rgb):
        self.border_pal[0] = rgb

    def set_display_enabled(self, enabled):
        self.playfield_grp.hidden = not enabled

    def set_zoom_mode(self, zoom_2x):
        zoom_2x = bool(zoom_2x)
        if zoom_2x != self._zoom_2x:
            self._zoom_2x = zoom_2x
            if zoom_2x:
                self.playfield_grp.scale = 2
                self.playfield_grp.x = 8
                self.playfield_grp.y = 8
                self._right_border.hidden = False
                self._bottom_border.hidden = False
            else:
                self.playfield_grp.scale = 1
                self.playfield_grp.x = 80
                self.playfield_grp.y = 60
                self._right_border.hidden = True
                self._bottom_border.hidden = True

    def clear_playfield(self, bg_idx):
        bg_idx &= 0x0F
        if self._bt is not None:
            self._bt.fill_region(self.fb, 0, 0, 320, 200, bg_idx)
        else:
            self.fb.fill(bg_idx)

    def scroll_up(self, bg_idx, max_rows=25):
        bg_idx &= 0x0F
        if self._bt is not None:
            h = max_rows * 8
            self._bt.blit(self.fb, self.fb, 0, 0, x1=0, y1=8, x2=320, y2=h)
            self._bt.fill_region(self.fb, 0, h - 8, 320, h, bg_idx)
            return True
        return False

    def draw_cell(self, col, row, glyph_rows, fg_idx, bg_idx):
        px = col * 8
        py = row * 8
        fg_idx &= 0x0F
        bg_idx &= 0x0F
        buf = self._cell_buf
        bt = self._bt

        if bt is not None and hasattr(bt, "arrayblit"):
            pos = 0
            for r in range(8):
                bits = glyph_rows[r]
                buf[pos]     = fg_idx if (bits & 0x80) else bg_idx
                buf[pos + 1] = fg_idx if (bits & 0x40) else bg_idx
                buf[pos + 2] = fg_idx if (bits & 0x20) else bg_idx
                buf[pos + 3] = fg_idx if (bits & 0x10) else bg_idx
                buf[pos + 4] = fg_idx if (bits & 0x08) else bg_idx
                buf[pos + 5] = fg_idx if (bits & 0x04) else bg_idx
                buf[pos + 6] = fg_idx if (bits & 0x02) else bg_idx
                buf[pos + 7] = fg_idx if (bits & 0x01) else bg_idx
                pos += 8
            bt.arrayblit(self.fb, buf, x1=px, y1=py, x2=px + 8, y2=py + 8)
        else:
            fb = self.fb
            for r in range(8):
                bits = glyph_rows[r]
                y = py + r
                for c in range(8):
                    fb[px + c, y] = fg_idx if (bits & (0x80 >> c)) else bg_idx

    def update_cursor(self, visible, col, row, rgb):
        self.cursor_tg.hidden = not visible
        if visible:
            self.cursor_tg.x = col * 8
            self.cursor_tg.y = row * 8 + 6
            self.cursor_pal[0] = rgb

    def update_sprite(self, idx, enabled, x, y, scale2x, flip_h, flip_v, glyph_rows, rgb):
        sgrp, bmp, pal = self.sprites[idx]
        sgrp.hidden = not enabled
        if not enabled:
            return
        sgrp.x = x
        sgrp.y = y
        sgrp.scale = 2 if scale2x else 1
        pal[1] = rgb
        for r in range(8):
            src_r = (7 - r) if flip_v else r
            bits = glyph_rows[src_r]
            for c in range(8):
                src_c = (7 - c) if flip_h else c
                bmp[c, r] = 1 if (bits & (0x80 >> src_c)) else 0

    def refresh(self):
        try:
            self.display.refresh(minimum_frames_per_second=0)
        except TypeError:
            self.display.refresh()
