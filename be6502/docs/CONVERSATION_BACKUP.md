# be6502 — Conversation Backup

> **Conversation ID:** `11d5ba74-94a6-4a64-9fff-61dd30db1f83`  
> **Dates:** 2026-12-23 to 2026-12-25  
> **Hardware:** Pimoroni Pico Plus 2 W (`rp2350b`), CircuitPython 11.0.1 (`H:\`)

---

## Turn 1 — Initial Scan & Assessment of Drive `H:`

**User:** `scan and assess drive H: a circuit python drive project`

**Summary of Findings:**
* Identified Pimoroni Pico Plus 2 W running CircuitPython 11.0.1 with the `be6502` Ben Eater 6502 emulator (`Stage 4`, `ar_basic.bin`).
* **Issues discovered:**
  1. **Missing `H:\boot.py`:** `usb_cdc.data` was never enabled, breaking `WAIT_FOR_PUTTY` and causing ACIA UART I/O to collide with the REPL console.
  2. **Orphaned `H:\main.py`:** Old weather-clock app shadowed by `code.py`, importing missing modules and containing a hardcoded OpenWeatherMap API key.
  3. **Desktop `__pycache__` `.cpython-313.pyc` files** (~109 KB) and stale commented launcher in `code.py`.
  4. **CPU (`cpu.py`):** 500-line `if/elif` opcode dispatch and inaccurate cycle counts (returned `2` for `NOP`, `1` for every other opcode, slowing VIA timers 2×–7×).
  5. **Monitor (`ar_monitor.asm`):** `M` near `$FFFF` wrapped `CUR + $7F` and printed nothing; `D` with `end=$FFFF` looped infinitely; loose indirect-mode validation in resident assembler; missing Rockwell `RMB`/`SMB`/`BBR`/`BBS` in assembler/disassembler.
  6. **Peripherals:** ACIA lacked RX IRQ support; VIA had unused `self.regs` and skipped ACR latching in GPIO mode; LCD lacked 4-bit HD44780 mode.

---

## Turn 2 — Fix Everything

**User:** `fix everything`

**Actions Completed & Verified:**
* Created `H:\boot.py` (`usb_cdc.enable(console=True, data=True)`), cleaned `H:\code.py`, deleted `H:\main.py` and all `__pycache__` folders.
* Refactored `be6502/cpu.py` to an O(1) 256-entry `_DISPATCH` tuple + accurate W65C02S `_CYCLES` table with dynamic extra cycles (taken branches, page crosses, BCD mode); tightened `be6502/bus.py`.
* Upgraded `be6502/acia.py` (W65C51N RX IRQ + `bytearray` buffer), wired ACIA IRQ in `be6502/emulator.py`, fixed `be6502/via.py` GPIO latching & removed dead state, added 4-bit mode to `be6502/lcd.py`.
* Fixed `M` wrap clamp, `D` carry-wrap exit, strict indirect validation, and added Rockwell `RMB0–7`/`SMB0–7`/`BBR0–7`/`BBS0–7` to `asm65c02.py`, `build_ar_rom.py`, and `ar_monitor.asm`. Rebuilt `ar_basic.bin` and verified with automated tests.

---

## Turn 3 — Period-Correct Virtual Tape Drive Discussion

**User:** `now i want to implement a tape load/save routine that will be "period correct hardware" in software on the 6502 computer but uses a python virtual tape drive to load/save data. give me your thoughts/options before implementing to code`

**Design Options Presented:**
* Highlighted two constraints: cycle-time vs wall-clock timing (must tick in emulated 6502 cycles) and CircuitPython read-only flash while USB-mounted (hybrid flash + RAM fallback).
* Presented 3 hardware options on the 6522 VIA (non-overlapping with LCD on `PORTB` + `PA5–PA7`):
  * **Option A (Recommended):** Commodore-style Pulse-Width Datasette (`PA0` Motor, `PA1` Write, `PA2` Rec, `PA3` Sense, `CA1` Read, Timer 1 measurement) storing raw `.tap` pulse durations.
  * **Option B:** Apple II / KIM-1 1-bit bit-bang loops.
  * **Option C:** VIA Shift Register (`SR` + `CB1`/`CB2`) synchronous serial.
* Discovered `msbasic-source.zip` (`w65c816sxb`) already has `SAVE` and `LOAD` keywords wired to empty `RTS` stubs, enabling native BASIC `SAVE`/`LOAD` alongside Monitor `S`/`L`/`V`.

---

## Turn 4 & 5 — ROM Memory Map & `$E000` KERNAL Proposal

**User:** `before we implement this, what is the rom's current memory map?`
* Inspected `ar_basic.bin` byte-by-byte: BASIC `$8000–$A0C5`, free `$A0C6–$BFFF` (7,994 B), Monitor `$C000–$D386`, free `$D387–$FFF9` (11,379 B).

**User:** `so starting $e000 we can put kernal routines (load/save/lcd print/ etc that can be called by any program?`
* Confirmed `$E000–$FFF9` is the classic C64 KERNAL range, proposed splitting into `$E000–$FF7F` implementation + fixed jump table at `$FFC0–$FFF5` (using classic C64 addresses `$FFCF` CHRIN, `$FFD2` CHROUT, `$FFD5` LOAD, `$FFD8` SAVE, `$FFDB` VERIFY, plus LCD & BASIC entries), preserving ZP `$F8–$FF` in `$02F8–$02FF` and using `$02C0–$02EF` for tape parameters.

---

## Turn 6 — Implemented Virtual Datasette, KERNAL & BASIC Tape Integration

**User:** `sounds good lets do it`

**Actions Completed & Verified:**
* Inspected `wozmon_basic.bin` to locate exact BASIC hooks (`LOAD=$8027`, `SAVE=$8029`, `TXTTAB=$7A`, `VARTAB=$7C`, `FIX_LINKS=$83F6`, `CLEARC=$853E`, `CHRGOT=$C8`, `TXTPTR=$C9`).
* Created `be6502/tape.py` (`VirtualTapeDrive`, `.tap` v1 format, 4 cycles/unit, auto-rewind on motor stop, auto flash/RAM fallback) and wired into `via.py`, `emulator.py`, and `config.py`.
* Created `be6502/roms/kernal.asm` (`$E000–$E620` + Jump Table `$FFC0–$FFF5`) with Serial, HD44780 LCD, Pulse-Width Datasette (`180`/`380`/`640` cycle pulses, `$A5 $5A` framing, 21-byte named header + 16-bit checksums), and BASIC `SAVE`/`LOAD`.
* Added Monitor `S`, `L`, `V` commands to `ar_monitor.asm`, patched BASIC `LOAD`/`SAVE` vectors in `build_ar_rom.py`, rebuilt `ar_basic.bin`, and updated `GETTING_STARTED.md`.
* Verified end-to-end: Monitor `?NO TAPE`, `S 0300 033F "HELLO"` (770 pulses, ±4 cycle jitter), `V` OK & mismatch detection, `L` restore & `L 0500` relocation, user 6502 code calling KERNAL LCD + `CHROUT`, and Microsoft BASIC `SAVE "DEMO"` → `NEW` → `LOAD` → `LIST` → `RUN` (plus bare `SAVE`/`LOAD` and read-only RAM fallback).

---

## Turn 7, 8 & 9 — KickAssembler Format & Include File

**User:** `did you update the *.asm file for the kernal/basic? remember it is kickassembler format`  
**User:** `do you actually use these or are they just for my reference?`  
**User:** `make me a kick include file for my own programs`

* Clarified that the Pico only reads `ar_basic.bin` at runtime (`ar_monitor.asm` / `kernal.asm` are assembled on PC by `build_ar_rom.py` using `asm65c02.py`).
* Created `be6502/roms/be6502_kernal.asm` — KickAssembler include (`#importonce`, `.cpu _65c02`) with memory map constants, ACIA/VIA registers, `$FFC0–$FFF5` KERNAL jump table, `$02C0–$02EF` tape params, and convenience macros (`:PrintStr`, `:LcdPrintStr`, `:LcdGoto`, `:TapeSave`, `:TapeLoadAuto`, `:TapeLoadAt`).

---

## Turn 10 & 11 — Action Replay Style `.A` Overtype Assembler

**User:** `in the monitor, when i use the .A assemble command, currently it reprints the line showing hex values on a new line underneth the command, can it not just overtype the entered line expanding it, ie no linefeed for that command?`  
**User:** `next fix for the assembler part leave the .a at the beginning of the formatted line then after assembling that line the next line should show the .a xxxx address ready for the next command. only on a .A <enter> blank line return to the . prompt`

* Updated `ar_monitor.asm` so `GETLINE` emits CR (`$0D`) only; valid `.A` instructions overtype in place as `.A XXXX: BB BB BB  MNEM ...` + `ESC[K]` + `CR+LF`, auto-advance to `.A XXXX `, and exit to `.` only on a blank `.A` Enter. Syntax errors emit `LF` first so the typed line stays visible above `?ERR`. Normal `D` remains pure ASCII.
* Rebuilt `ar_basic.bin` (`Monitor $C000–$D57B`, `KERNAL $E000–$E620 + $FFC0–$FFF5`, vectors `NMI=$C049`, `RESET=$C000`, `IRQ=$C07E`), updated `GETTING_STARTED.md`, and verified with a VT100 terminal simulation.

---

## Turn 12 & 13 — Planning Memory-Mapped CRTC/VIC Video Chip (Current Stopping Point)

**User:** `just thinking, could you add some sort of memory mapped video chip in circuitpython that would act like a CRTC/VIC chip without altering any of the base BE6502 Archetecture?`  
**User:** `was thinking the st7796 480x320 for now. with option 1, could it be made to use the a hybrid character rom? ie a fixed basic 128 byte charset in its own decoder rom but any char with bit7 set uses the custom charset in ram? on boot/hard reset (soft reset dosent clear the memory) copy the top 128 chars to ram and map them this way we dont loose text but still get 256 glyphs total?`

**Agreed Design Direction (Ready to Implement After Hardware Swap):**
* Maps cleanly into the unused 4 KB hole **`$4000–$4FFF`** in `be6502/bus.py` with zero base architecture changes:
  * `$4000–$43E7`: 40×25 Screen RAM (`$00–$7F` = fixed internal ROM, `$80–$FF` = custom RAM charset)
  * `$4400–$47E7`: 40×25 Color RAM (4-bit FG + 4-bit BG, default C64 16-color palette)
  * `$4800–$4BFF`: 1,024 B Custom Charset RAM (128 × 8-byte 8×8 glyphs; pre-loaded from upper-128 ROM on hard boot, preserved on soft reset)
  * `$4C00–$4C3F`: VIC registers (mode 40×25 1× w/ C64 border or 30×20 2× full-screen, border, VBLANK IRQ, frame counter, cursor, clear/scroll/ROM-copy commands)
  * `$4C40–$4C7F`: 8 hardware sprites (`displayio.TileGrid` layers)
* **Pending user input after swapping to new Pico hardware:**
  1. ST7796S SPI pinout (or existing `Display.py` driver).
  2. Default upper-128 glyphs (`$80–$FF`): PETSCII/CP437 box+block graphics vs. inverted ASCII.
  3. Purely memory-mapped vs. optional KERNAL console mirroring (`CHROUT` → ST7796S).
