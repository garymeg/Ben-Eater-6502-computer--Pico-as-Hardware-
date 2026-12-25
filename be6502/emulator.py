"""
Ben Eater 6502 Computer Emulator Runner.
Assembles the modular hardware components onto the Bus and runs the W65C02S CPU.
"""

import time
from . import config
from .ram import RAM
from .rom import ROM
from .lcd import HD44780LCD
from .tape import VirtualTapeDrive
from .via import VIA
from .acia import ACIA
from .vic import VIC, DEFAULT_C64_PALETTE
from .bus import Bus
from .cpu import W65C02S


def _init_vic_backend(display_obj=None):
    """Initialize ST7796S displayio backend if enabled and running on CircuitPython."""
    try:
        from .st7796s import ST7796SBackend, create_st7796s_display

        if display_obj is None:
            pins = getattr(config, "VIC_DISPLAY_PINS", {})
            display_obj = create_st7796s_display(**pins)
        return ST7796SBackend(display_obj, DEFAULT_C64_PALETTE)
    except Exception as e:
        print("[VIC] Display init skipped (running headless):", e)
        return None


class BenEater6502:
    def __init__(
        self,
        rom_path=None,
        stage=None,
        enable_gpio_via=None,
        enable_vic=None,
        vic_display=None,
        trace=None,
        print_lcd=None,
        clock_delay=None,
        serial_port=None,
    ):
        self.stage = config.STAGE if stage is None else stage
        self.rom_path = config.ROM_PATH if rom_path is None else rom_path
        self.trace = config.TRACE_CPU if trace is None else trace
        self.clock_delay = config.CLOCK_DELAY if clock_delay is None else clock_delay
        enable_gpio = config.ENABLE_GPIO_VIA if enable_gpio_via is None else enable_gpio_via
        lcd_console = config.PRINT_LCD_TO_CONSOLE if print_lcd is None else print_lcd
        use_vic = getattr(config, "ENABLE_VIC", False) if enable_vic is None else enable_vic

        self.ram = RAM() if self.stage >= 3 else None
        self.rom = ROM(self.rom_path) if self.stage >= 2 else None
        self.lcd = HD44780LCD(print_to_console=lcd_console) if self.stage >= 3 else None
        self.tape = VirtualTapeDrive(
            tape_dir=config.TAPE_DIR,
            default_tape=config.DEFAULT_TAPE,
            verbose=config.TAPE_VERBOSE,
        ) if self.stage >= 3 else None
        self.via = VIA(lcd=self.lcd, tape=self.tape, enable_gpio=enable_gpio) if self.stage >= 2 else None

        if use_vic and self.stage >= 3:
            backend = None
            if vic_display is not None or getattr(config, "VIC_ENABLE_DISPLAY", False):
                backend = _init_vic_backend(vic_display)
            self.vic = VIC(
                backend=backend,
                frame_cycles=getattr(config, "VIC_FRAME_CYCLES", 16667),
                min_refresh_s=getattr(config, "VIC_REFRESH_INTERVAL", 0.05),
                mirror_serial=getattr(config, "VIC_MIRROR_SERIAL", True),
                zoom_2x=getattr(config, "VIC_ZOOM_2X", True),
            )
        else:
            self.vic = None

        self.acia = ACIA(
            serial_port=serial_port,
            tx_callback=(self.vic.mirror_tx if self.vic is not None else None),
        ) if self.stage >= 4 else None

        self.bus = Bus(
            ram=self.ram,
            rom=self.rom,
            via=self.via,
            acia=self.acia,
            vic=self.vic,
            nop_sled=(self.stage == 1),
        )
        self.cpu = W65C02S(self.bus)
        self.cpu.reset()

    def soft_reset(self):
        """Soft-reset the 6502 CPU while preserving VIC Custom Charset RAM ($4800-$4BFF)."""
        if self.vic is not None:
            self.vic.soft_reset()
        self.cpu.reset()

    def _format_trace(self):
        addr = self.bus.last_addr
        data = self.bus.last_data
        rw = self.bus.last_rw
        return (
            "{:016b}  {:08b}  {}  ${:04X}  {:02X}  "
            "PC=${:04X} A=${:02X} X=${:02X} Y=${:02X} SP=${:02X} P=${:02X}"
        ).format(
            addr, data, rw, addr, data,
            self.cpu.pc, self.cpu.a, self.cpu.x, self.cpu.y, self.cpu.sp, self.cpu.p
        )

    def step(self):
        cycles = self.cpu.step()
        tick_cyc = cycles if cycles > 0 else 1
        if self.via is not None:
            self.via.tick(tick_cyc)
            if self.via.irq_pending():
                self.cpu.irq()
        if self.vic is not None:
            self.vic.tick(tick_cyc)
            if self.vic.irq_pending():
                self.cpu.irq()
        if self.acia is not None and self.acia.irq_pending():
            self.cpu.irq()
        if self.trace:
            print(self._format_trace())

    def run(self, max_steps=0):
        print("=== Ben Eater 6502 Emulator ===")
        print("Stage      :", self.stage)
        print("ROM        :", self.rom_path if self.rom else "None (NOP sled)")
        print("Reset PC   : ${:04X}".format(self.cpu.pc))
        if self.acia:
            print("ACIA Serial:", self.acia.port_name, "(connect PuTTY to this COM port)")
            if config.WAIT_FOR_PUTTY and self.acia.port_name == "usb_cdc.data" and not self.acia.is_connected():
                print("Waiting for PuTTY to connect on usb_cdc.data...")
                if self.vic is not None:
                    for ch in "WAITING FOR SERIAL...\r\n":
                        self.vic.put_char(ord(ch))
                    self.vic.flush(force=True)
                while not self.acia.is_connected():
                    if self.vic is not None:
                        self.vic.flush(force=False)
                    time.sleep(0.05)
                time.sleep(0.1)
                print("PuTTY connected! Booting 6502...")
        if self.vic is not None:
            vic_mode = "ST7796S 480x320" if self.vic.backend is not None else "Headless"
            print("VIC Video  : $4000-$4FFF (" + vic_mode + ")")
            print("Memory Map : RAM $0000-$3FFF | VIC $4000-$4FFF | ACIA $5000-$5FFF | VIA $6000-$7FFF | ROM $8000-$FFFF")
        else:
            print("Memory Map : RAM $0000-$3FFF | ACIA $5000-$5FFF | VIA $6000-$7FFF | ROM $8000-$FFFF")
        print("Running... (Ctrl+C in REPL to stop)")

        steps = 0
        poll_interval = config.IO_POLL_INTERVAL
        while not self.cpu.stopped:
            self.step()
            steps += 1

            if max_steps and steps >= max_steps:
                break

            if steps % poll_interval == 0:
                if self.acia is not None:
                    self.acia.poll_rx()
                if self.vic is not None:
                    self.vic.flush(force=False)

            if self.clock_delay > 0:
                time.sleep(self.clock_delay)


def run(**kwargs):
    emu = BenEater6502(**kwargs)
    try:
        emu.run()
    except KeyboardInterrupt:
        print("\n6502 Emulator stopped.")
    return emu
