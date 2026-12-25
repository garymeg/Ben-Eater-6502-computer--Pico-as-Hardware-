# be6502 — Technical Architecture Reference

Complete low-level reference for the `be6502` CircuitPython emulator and 32 KB ROM (`be6502/roms/ar_basic.bin`).

---

## 1. File Inventory

### Runtime Files (Required on `CIRCUITPY`)
| Path | Role |
| :--- | :--- |
| `boot.py` | Enables `usb_cdc.enable(console=True, data=True)` for second COM port |
| `code.py` | CircuitPython launcher (`be6502.emulator.run()`) |
| `be6502/__init__.py` | Exports `BenEater6502`, `run` |
| `be6502/config.py` | Stage, ROM path, GPIO/trace/PuTTY/tape configuration |
| `be6502/emulator.py` | Instantiates chips, attaches to `Bus`, runs step/IRQ/poll loop |
| `be6502/bus.py` | 6502 16-bit address decoder & last-bus-access trace state |
| `be6502/cpu.py` | W65C02S CPU with 256-entry O(1) `_DISPATCH` & `_CYCLES` tables |
| `be6502/ram.py` | 16 KB 62256 SRAM (`$0000–$3FFF`) |
| `be6502/rom.py` | 32 KB 28C256 EEPROM loader (`$8000–$FFFF`) |
| `be6502/acia.py` | W65C51N UART over `usb_cdc.data` (with RX IRQ support) |
| `be6502/via.py` | W65C22S VIA (Ports A/B, T1/T2, SR, CA/CB edges, latching, IRQ, optional GPIO) |
| `be6502/lcd.py` | HD44780 16×2 LCD (8-bit and 4-bit modes) on VIA `PORTB` + `PA5–PA7` |
| `be6502/tape.py` | Virtual Pulse-Width Datasette (`.tap` v1) on VIA `PA0–PA3` + `CA1` |
| `be6502/charset.py` | Hybrid 256-glyph 8×8 Character ROM (128 fixed lower + 128 upper graphics) |
| `be6502/st7796s.py` | CircuitPython 11 built-in ST7796S 480×320 `displayio` backend |
| `be6502/vic.py` | Optional memory-mapped VIC/CRTC video chip (`$4000–$4FFF`) |
| `be6502/roms/ar_basic.bin` | Active 32 KB ROM (BASIC + Action Replay Monitor + KERNAL) |

### Host Build Tools, Sources & Reference Files (Not Read at Runtime)
| Path | Role |
| :--- | :--- |
| `be6502/roms/ar_monitor.asm` | Action Replay 65C02 Monitor source (`$C000–$D57B`, `asm65c02` syntax) |
| `be6502/roms/kernal.asm` | `be6502` KERNAL source (`$E000–$E620` + `$FFC0–$FFF5`, `asm65c02` syntax) |
| `be6502/roms/asm65c02.py` | Two-pass W65C02S Python assembler (supports Rockwell `RMB`/`SMB`/`BBR`/`BBS`) |
| `be6502/roms/build_ar_rom.py` | Assembles Monitor + KERNAL, merges MS BASIC from `wozmon_basic.bin`, patches BASIC `LOAD`/`SAVE` |
| `be6502/roms/be6502_kernal.asm` | **KickAssembler** include file (`#importonce`, `.cpu _65c02`) for user programs |
| `be6502/roms/wozmon_basic.bin` | Base ROM containing MS BASIC (`$8000–$A0C5`) + Wozmon (`$FF00`) |
| `be6502/roms/wozmon.bin`, `Wozmon.asm` | Standalone Wozmon ROM & source |
| `be6502/roms/hello_uart.bin`, `hello_uart.asm` | Minimal UART test ROM & source |
| `be6502/roms/msbasic-source.zip`, `BASIC.txt` | Upstream `ca65` Microsoft BASIC source archive & rebuild notes |
| `GETTING_STARTED.md` | Quick user manual |
| `be6502/docs/` | `HANDOFF.md`, `ARCHITECTURE.md`, `CONVERSATION_BACKUP.md` |

---

## 2. System Memory Map (`$0000–$FFFF`)

| Range | Size | Hardware / Mapping |
| :--- | ---: | :--- |
| `$0000–$00FF` | 256 B | **Zero Page** (`$00–$EF` MS BASIC/user; `$F0–$F7` Monitor scratch, saved to `$02F0`; `$F8–$FF` KERNAL scratch, saved to `$02F8`) |
| `$0100–$01FF` | 256 B | **6502 Hardware Stack** |
| `$0200–$027F` | 128 B | Monitor line input buffer (`INBUF`) |
| `$0280–$029F` | 32 B | Monitor saved registers (`SAV_*`), `CUR`/`END`/`DST`, `ASM_MODE` (`$0296`), `ASM_OVER` (`$0297`), assembler scratch |
| `$02A0–$02BF` | 32 B | Monitor Hunt pattern buffer (`HUNT_BUF`) |
| `$02C0–$02EF` | 48 B | KERNAL tape parameters (`K_START`, `K_END`, `K_FTYPE`, `K_FLAGS`, `K_ERR`, `K_LEN`, `K_HDR_*`, `K_NAME`, `K_HDR_NAME`) |
| `$02F0–$02F7` | 8 B | Monitor ZP backup (`$F0–$F7`) |
| `$02F8–$02FF` | 8 B | KERNAL ZP backup (`$F8–$FF`) |
| `$0300–$3FFF` | 15,616 B | **User RAM / Microsoft BASIC** (`TXTTAB=$0301`) |
| `$4000–$4FFF` | 4,096 B | **Optional VIC / CRTC Video Chip** (`$4000` Screen, `$4400` Color, `$4800` Custom Charset RAM `$80–$FF`, `$4C00` Regs & 8 Sprites; unmapped if `ENABLE_VIC=False`) |
| `$5000–$5FFF` | 4,096 B | **W65C51N ACIA** (mirrored every 4 B: `$5000` Data, `$5001` Status, `$5002` Cmd, `$5003` Ctrl) |
| `$6000–$7FFF` | 8,192 B | **W65C22S VIA** (mirrored every 16 B: `$6000–$600F`) |
| `$8000–$A0C5` | 8,390 B | **Microsoft BASIC** (`LOAD` token vector `$8027=$FFEC`, `SAVE` token vector `$8029=$FFEF`) |
| `$A0C6–$BFFF` | 7,994 B | **Free ROM** (fill `$00`) |
| `$C000–$D57B` | 5,500 B | **Action Replay 65C02 Monitor** + disassembler/assembler opcode tables |
| `$D57C–$DFFF` | 2,692 B | **Free ROM** (fill `$EA`) |
| `$E000–$E620` | 1,569 B | **be6502 KERNAL** (Serial, LCD, Datasette Tape, BASIC `LOAD`/`SAVE`) |
| `$E621–$FFBF` | 6,559 B | **Free ROM** (fill `$EA`) |
| `$FFC0–$FFF5` | 54 B | **Fixed KERNAL Jump Table** (18 × 3-byte `JMP` entries) |
| `$FFFA–$FFFF` | 6 B | **6502 Vectors:** `NMI=$C049`, `RESET=$C000`, `IRQ/BRK=$C07E` |

---

## 3. 6522 VIA Pin Allocation (Zero Overlap)

| VIA Pin | Direction | Attached Device | Function |
| :--- | :---: | :--- | :--- |
| `PB0–PB7` | Out/In | HD44780 LCD | Data bus `D0–D7` (or `D4–D7` on `PB4–PB7` in 4-bit mode) |
| `PA7` | Out | HD44780 LCD | `E` (Enable strobe) |
| `PA6` | Out | HD44780 LCD | `RW` (`0` = Write, `1` = Read busy/counter) |
| `PA5` | Out | HD44780 LCD | `RS` (`0` = Command, `1` = Data) |
| `PA4` | — | *Free* | Unused |
| `PA3` | In | Virtual Datasette | `SENSE` (`0` = tape ready, `1` = no tape / end-of-tape) |
| `PA2` | Out | Virtual Datasette | `REC` (`1` = Record, `0` = Play) |
| `PA1` | Out | Virtual Datasette | `WRITE` (rising edge `0→1` records elapsed 6502 cycles) |
| `PA0` | Out | Virtual Datasette | `MOTOR` (`1` = running, `0` = stop, commit recording & auto-rewind) |
| `CA1` | In | Virtual Datasette | `READ` (falling edge generated per replayed flux pulse) |

---

## 4. Virtual Datasette Protocol & `.tap` Format

### Pulse Widths (Emulated 6502 CPU Cycles)
* **SHORT (`0` bit):** nominal ~180–200 cycles (`elapsed_hi == 0`, bucket `0..255`)
* **MEDIUM (`1` bit):** nominal ~380–400 cycles (`elapsed_hi == 1`, bucket `256..511`)
* **LONG (`SYNC`):** nominal ~640–660 cycles (`elapsed_hi >= 2`, bucket `512+`)
* On playback, the 6502 loads VIA Timer 1 with `$FFFF` on each `CA1` falling edge and classifies the pulse using a single instruction pair: `LDA VIA_T1CH; EOR #$FF`.

### On-Tape Frame Format (MSB-first per byte)
1. **Leader:** 32 `SHORT` pulses + 4 `LONG` sync pulses
2. **Sync bytes:** `$A5`, `$5A`
3. **Header (21 bytes):** `file_type` (`$01` BIN / `$02` BASIC), `start_lo`, `start_hi`, `len_lo`, `len_hi`, `name[16]` (null-padded)
4. **Header Checksum (2 bytes):** 16-bit additive+XOR checksum
5. **Mid-sync:** 2 `LONG` pulses
6. **Data block:** `len` raw bytes
7. **Data Checksum (2 bytes):** 16-bit additive+XOR checksum
8. **Trailer:** 4 `SHORT` pulses

### Binary `.tap` v1 File Structure
* Bytes `0..11`: `b"BE6502-TAPE\x00"`
* Byte `12`: version (`1`)
* Byte `13`: resolution (`4` CPU cycles per unit)
* Bytes `14..15`: reserved (`0, 0`)
* Bytes `16..`: pulse stream (`1..255` = `byte * 4` cycles; `0` = 24-bit LE cycle count in next 3 bytes)

---

## 5. KERNAL Fixed Jump Table (`$FFC0–$FFF5`)

| Addr | Symbol | Summary |
| :--- | :--- | :--- |
| `$FFC0` | `KRN_LCD_INIT` | Initialize 16×2 HD44780 LCD (8-bit, 2-line, clear) |
| `$FFC3` | `KRN_LCD_CMD` | Send LCD command in `A` |
| `$FFC6` | `KRN_CHKKEY` | Non-blocking ACIA read (`C=1` + `A`, or `C=0`) |
| `$FFC9` | `KRN_PUTSTR` | Print null-terminated string at `X` (lo) / `Y` (hi) to ACIA |
| `$FFCC` | `KRN_PUTHEX` | Print `A` as 2 uppercase hex digits to ACIA |
| `$FFCF` | `KRN_CHRIN` | Blocking read char from ACIA → `A` |
| `$FFD2` | `KRN_CHROUT` | Write char in `A` to ACIA |
| `$FFD5` | `KRN_TAPE_LOAD` | Load from virtual Datasette (`$02C0–$02DF`, `C=1` on error) |
| `$FFD8` | `KRN_TAPE_SAVE` | Save `$02C0–$02C3` + `$02D0` name to virtual Datasette |
| `$FFDB` | `KRN_TAPE_VERIFY` | Verify virtual Datasette against RAM (`C=1` on error/mismatch) |
| `$FFDE` | `KRN_PUTCRLF` | Print `CR` + `LF` to ACIA |
| `$FFE1` | `KRN_LCD_PUTCH` | Print ASCII char in `A` to LCD |
| `$FFE4` | `KRN_LCD_PUTSTR` | Print null-terminated string at `X` (lo) / `Y` (hi) to LCD |
| `$FFE7` | `KRN_LCD_CLEAR` | Clear LCD and home cursor |
| `$FFEA` | `KRN_LCD_GOTO` | Position LCD cursor: `X`=col (`0–15`), `Y`=row (`0–1`) |
| `$FFED` | `KRN_BASIC_LOAD` | Microsoft BASIC `LOAD` handler (patched into `$8027`) |
| `$FFF0` | `KRN_BASIC_SAVE` | Microsoft BASIC `SAVE` handler (patched into `$8029`) |
| `$FFF3` | `KRN_MONITOR` | Warm entry to Action Replay Monitor (`MON_LOOP`) |

---

## 6. Microsoft BASIC Internal Hooks (`wozmon_basic.bin`)

Verified exact addresses for the `w65c816sxb` build inside `wozmon_basic.bin`:
* `TOKEN_ADDRESS_TABLE` starts at `$8003` (each entry is `handler - 1` for RTS dispatch):
  * `$8027–$8028`: `LOAD` (patched to `$FFEC` → `$FFED`)
  * `$8029–$802A`: `SAVE` (patched to `$FFEF` → `$FFF0`)
* Zero-page symbols: `TXTTAB=$7A/$7B` (`$0301`), `VARTAB=$7C/$7D`, `ARYTAB=$7E/$7F`, `STREND=$80/$81`, `FRETOP=$82/$83`, `MEMSIZ=$86/$87`, `CHRGET=$C2`, `CHRGOT=$C8`, `TXTPTR=$C9/$CA`.
* ROM routines: `FIX_LINKS=$83F6` (returns via `RTS`), `CLEARC=$853E` (resets pointers & stack, returns via `RTS`).
