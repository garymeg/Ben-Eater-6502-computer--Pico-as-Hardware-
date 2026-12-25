# be6502 — Project Handoff & Context Refresh

> **Purpose:** Drop-in context document for resuming work in a new chat session or reloading `be6502` onto a fresh Pico board.  
> **Snapshot Date:** 2026-12-25  
> **Source Conversation ID:** `11d5ba74-94a6-4a64-9fff-61dd30db1f83`

---

## 1. Quick Context for AI / Developer Refresh

`be6502` is a modular **Ben Eater 6502 (W65C02S) computer emulator** written in **CircuitPython** (also runs on desktop Python 3 for testing/building ROMs).

### Current Hardware Target
* **Board:** Pimoroni Pico Plus 2 W (`rp2350b`, 16 MB flash, 8 MB PSRAM) — also portable to any RP2350 / CircuitPython board with enough RAM (~100 KB+ free).
* **Firmware tested:** Adafruit CircuitPython **11.0.1** (`pimoroni_pico_plus2w`).
* **Serial Console:** Dual USB CDC configured in `boot.py`:
  * COM port 1 (`usb_cdc.console`): CircuitPython REPL & emulator status logs.
  * COM port 2 (`usb_cdc.data`): Emulated 6551 ACIA UART for PuTTY (`WAIT_FOR_PUTTY = True`).
* **No external `lib/` packages are currently required** for base `be6502` (an ST7796S display driver will be added when implementing the VIC/CRTC chip).

---

## 2. Fresh Pico Reload Checklist

When swapping to a new Pico board:

1. **Flash CircuitPython 11.x** onto the new Pico (hold BOOTSEL, drag `.uf2` to `RPI-RP2` / `RP2350`).
2. **Copy these files to the root of `CIRCUITPY`:**
   * `boot.py` *(required to enable the second USB COM port `usb_cdc.data`)*
   * `code.py` *(entry point — calls `be6502.emulator.run()`)*
   * `GETTING_STARTED.md` *(user quick reference)*
   * `be6502/` *(entire folder — minimum runtime files are `be6502/*.py` + `be6502/roms/ar_basic.bin`; keep `be6502/roms/` and `be6502/docs/` if you want sources/docs on the drive too)*
3. **Hard-reset / power-cycle the Pico** (a soft reload does NOT re-run `boot.py`).
4. **Verify two COM ports appear** in Device Manager:
   * First COM port = CircuitPython REPL
   * Second COM port = 6502 ACIA UART → connect PuTTY (115200 8N1) to see:
     ```text
     ACTION REPLAY 65C02 MONITOR
     ? FOR HELP  |  B FOR BASIC
     .
     ```
5. **Rebuilding the ROM on PC (always use `-B` so desktop Python doesn't write `.pyc` caches to `CIRCUITPY`):**
   ```powershell
   python -B H:\be6502\roms\build_ar_rom.py
   ```
   *(Replace `H:` with whatever drive letter Windows assigns to the new Pico.)*

---

## 3. Exact Current Project State (Completed Work)

Everything below is **implemented, built into `ar_basic.bin`, and verified** with automated host-Python tests:

* **CircuitPython Setup & Hygiene**
  * `boot.py` enables `usb_cdc.enable(console=True, data=True)`.
  * `code.py` cleanly launches `be6502.emulator.run()`.
  * Zero `__pycache__` / `.pyc` leftovers; orphaned `main.py` removed.
* **W65C02S CPU & Bus (`be6502/cpu.py`, `be6502/bus.py`)**
  * O(1) 256-entry `_DISPATCH` tuple (replaced 500-line `if/elif` chain).
  * Full 256-entry W65C02S `_CYCLES` table + dynamic extra cycles (taken branches, page crosses, decimal mode `ADC`/`SBC`).
  * Full CMOS instruction set including `STZ`, `BRA`, `PHX/PLX`, `PHY/PLY`, `INA/DEA`, `TSB/TRB`, `(zp)`, `JMP (abs,X)`, `WAI`, `STP`, and Rockwell `RMB0–7`/`SMB0–7`/`BBR0–7`/`BBS0–7`.
  * Fast direct `ram.data`/`rom.data` bus paths.
* **Hardware Peripherals**
  * **6551 ACIA (`be6502/acia.py`):** W65C51N RX IRQ support (`STATUS_IRQ`, `CMD_IRQ_DISABLE`, cleared on status read & soft reset), `bytearray` RX buffer, wired to `cpu.irq()` in `emulator.py`.
  * **6522 VIA (`be6502/via.py`):** T1/T2 timers, shift register, CA1/CA2/CB1/CB2 edge detection, ACR input latching (works with both virtual and physical GPIO), IRQ wired to `cpu.irq()`.
  * **HD44780 LCD (`be6502/lcd.py`):** Both 8-bit and 4-bit modes on VIA `PORTB` + `PA5–PA7`.
  * **Virtual Pulse-Width Datasette (`be6502/tape.py`):** Attached to VIA `PA0–PA3` + `CA1` (disjoint from LCD), ticked strictly in 6502 CPU cycles, saves/loads `.tap` v1 pulse files (4 cycles/unit). Auto-detects flash writability (`tapes/`) and gracefully falls back to an in-RAM virtual cassette bank when `CIRCUITPY` is USB-mounted read-only.
* **Combined 32 KB ROM (`be6502/roms/ar_basic.bin`)**
  * **`$8000–$A0C5`:** Microsoft BASIC (from `wozmon_basic.bin`), with `TOKEN_ADDRESS_TABLE` patched at `$8027` (`LOAD` → `$FFED`) and `$8029` (`SAVE` → `$FFF0`). Supports `SAVE`, `SAVE "NAME"`, and `LOAD` (relinks via `FIX_LINKS` `$83F6` + `CLEARC` `$853E`).
  * **`$C000–$D57B`:** Action Replay 65C02 Monitor (`?`, `B`, `R`, `M`, `:`, `>`, `D`, `A`, `G`, `F`, `T`, `C`, `H`, `S`, `L`, `V`).
    * Fixed `M` wrap-around clamp near `$FFFF` and `D` carry-wrap exit at `$FFFF`.
    * Strict indirect syntax checks + Rockwell `RMB`/`SMB`/`BBR`/`BBS` assembly/disassembly.
    * Action Replay style `.A` assembler: overtypes in place with `.A XXXX: BB BB BB  MNEM ...` + `ESC[K]`, auto-advances to the next `.A XXXX ` prompt, exits to `.` only on a blank `.A` Enter.
  * **`$E000–$E620` + `$FFC0–$FFF5`:** `be6502` KERNAL (`kernal.asm`) with fixed Commodore-inspired Jump Table (Serial, HD44780 LCD, Pulse-Width Datasette `LOAD`/`SAVE`/`VERIFY`, BASIC hooks, Monitor warm start). Preserves ZP `$F8–$FF` in `$02F8–$02FF`.
  * **`$FFFA–$FFFF`:** `NMI=$C049`, `RESET=$C000`, `IRQ/BRK=$C07E`.
* **KickAssembler Include (`be6502/roms/be6502_kernal.asm`)**
  * Ready-to-import KickAssembler header (`#importonce`, `.cpu _65c02`) with all memory map constants, ACIA/VIA registers, `$FFC0–$FFF5` KERNAL vectors, `$02C0–$02EF` tape parameters, and macros (`:PrintStr`, `:LcdPrintStr`, `:LcdGoto`, `:TapeSave`, `:TapeLoadAuto`, `:TapeLoadAt`).

---

## 4. ST7796S VIC / CRTC Video Chip (`$4000–$4FFF`) — Implemented!

The optional memory-mapped VIC chip is now implemented in `be6502/charset.py`, `be6502/st7796s.py`, and `be6502/vic.py`, wired into `bus.py`, `emulator.py`, `config.py`, and `be6502/roms/be6502_kernal.asm`:

* **Zero Base Architecture Changes:** Set `ENABLE_VIC = False` in `be6502/config.py` to leave `$4000–$4FFF` unmapped.
* **ST7796S Driver (`be6502/st7796s.py`):** Prefers your installed `circuitpython_st7796s` driver and falls back to CircuitPython 11's built-in `BusDisplay`. Configured in `be6502/config.py` to match `Pico_P2w_settings.py` (`SCK=GP14`, `MOSI=GP15`, `MISO=GP8`, `CS=GP13`, `DC=GP11`, `RST=GP12`).
* **Hybrid 256-Glyph Charset:** `$00–$7F` fixed internal ROM (`ROM_CHARSET_LOWER`); `$80–$FF` in `$4800–$4BFF` RAM pre-loaded from `ROM_CHARSET_UPPER` on hard boot and preserved across `soft_reset()`.
* **Features:** 40×25 1× centered with C64 border (Mode 0) or 30×20 2× full 480×320 (Mode 1), 16-color C64 programmable RGB888 palette (`$4C10–$4C3F`), 8 hardware sprites (`$4C40–$4C7F`), hardware `PUTCH` (`$4C09`), blitter/charset commands (`$4C07`), and VBLANK IRQ (`$4C00` bit 2 / `$4C03` bit 7).

### Next Steps After Swapping Pico Hardware
1. Update `VIC_DISPLAY_PINS` in `be6502/config.py` if your ST7796S uses different GPIO pins (or adjust `rotation` if needed).
2. Test on the ST7796S display from Monitor (`: 4000 "HELLO"` / `: 4C01 02`) or BASIC (`POKE 16384, 65`).
3. Optional follow-ups: mirror KERNAL `CHROUT` (`$FFD2`) to `VIC_PUTCH` (`$4C09`), or add KERNAL VIC helper calls in the free `$E621–$FFBF` ROM space.
