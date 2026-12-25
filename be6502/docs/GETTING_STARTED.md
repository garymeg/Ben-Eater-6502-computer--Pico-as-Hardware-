# be6502 Getting Started Guide

Quick reference for the **Ben Eater 6502 Computer Emulator** running the combined Action Replay 65C02 Monitor + Microsoft BASIC ROM ([`be6502/roms/ar_basic.bin`](./be6502/roms/ar_basic.bin)).

---

## 1. Booting & Connecting

1. Power or reset the Pico. [`boot.py`](./boot.py) enables the **second COM port** (`usb_cdc.data`), and with `WAIT_FOR_PUTTY = True` in [`be6502/config.py`](./be6502/config.py), the emulator waits for PuTTY (or another serial terminal) to connect to it.
2. Once connected, you'll see the monitor banner and `.` prompt:
   ```text
   ACTION REPLAY 65C02 MONITOR
   ? FOR HELP  |  B FOR BASIC
   .
   ```
   *(Commands are case-insensitive.)*

---

## 2. Memory Map ([`be6502/bus.py`](./be6502/bus.py))

| Address Range | Size | Hardware / Use | Notes |
| :--- | :--- | :--- | :--- |
| `$0000–$00FF` | 256 B | **Zero Page** | Fast addressing; monitor saves/restores `$F0–$F7` on freeze/Go |
| `$0100–$01FF` | 256 B | **6502 Stack** | Hardware stack |
| `$0200–$02FF` | 256 B | **Monitor Scratch** | `$0200–$027F` input buffer; `$0280–$02FF` saved registers/state |
| `$0300–$3FFF` | ~15.25 KB | **User RAM / BASIC** | Free RAM for machine code & BASIC programs |
| `$4000–$4FFF` | 4 KB | **Unmapped** | Reads `$00` |
| `$5000–$5FFF` | 4 KB | **6551 ACIA (UART)** ([`be6502/acia.py`](./be6502/acia.py)) | Mirrored every 4 bytes: `$5000` Data, `$5001` Status, `$5002` Cmd, `$5003` Ctrl |
| `$6000–$7FFF` | 8 KB | **6522 VIA** ([`be6502/via.py`](./be6502/via.py)) | Mirrored every 16 bytes: `$6000–$6003` Ports/DDR, `$6004–$6009` T1/T2, `$600A–$600F` SR/ACR/PCR/IFR/IER |
| `$8000–$A0C5` | ~8.2 KB | **Microsoft BASIC** | Cold start at `$8000` |
| `$A0C6–$BFFF` | ~7.8 KB | **Free ROM** | Available for future expansion |
| `$C000–$D57B` | ~5.4 KB | **Action Replay Monitor** | Monitor code, `S`/`L`/`V` tape commands, W65C02S disassembler/assembler |
| `$D57C–$DFFF` | ~2.6 KB | **Free ROM** | Available for future expansion |
| `$E000–$E620` | ~1.5 KB | **be6502 KERNAL** ([`be6502/roms/kernal.asm`](./be6502/roms/kernal.asm)) | Serial, HD44780 LCD, VIA Pulse Datasette & BASIC `LOAD`/`SAVE` |
| `$E621–$FFBF` | ~6.4 KB | **Free ROM** | Available for future KERNAL expansion |
| `$FFC0–$FFF5` | 54 B | **KERNAL Jump Table** | Fixed `JMP` entry points callable by any program |
| `$FFFA–$FFFF` | 6 B | **6502 Vectors** | `NMI=$C049` (Freeze), `RESET=$C000`, `IRQ/BRK=$C07E` |

---

## 3. Monitor Commands

| Command | Description | Example |
| :--- | :--- | :--- |
| **`?`** | Show command help | `?` |
| **`B`** | Boot Microsoft BASIC (`$8000`) | `B` |
| **`R [reg val]`** | View registers (`PC A X Y SP NV-BDIZC`) or modify one (`PC`, `A`, `X`, `Y`, `SP`, `P`) | `R`<br>`R A 42`<br>`R PC 0300` |
| **`M [start] [end]`** | Hex + ASCII memory dump (16 bytes/line). Omit `end` for 128 bytes; press `M` again to continue | `M 0300 033F`<br>`M` |
| **`: addr data...`** *(or `>`)* | Write hex bytes and/or `"ASCII"` strings starting at `addr` | `: 0300 A9 41 8D 00 50 00`<br>`> 0310 "HELLO" 0D 0A 00` |
| **`D [start] [end]`** | Disassemble W65C02S instructions (resolves branch targets). Omit `end` for 16 lines | `D 0300 0310`<br>`D C000` |
| **`A addr [instr]`** | Assemble W65C02S instructions. With `instr`: one-shot. Without `instr`: interactive mode (empty line exits) | `A 0300 LDA #$41`<br>`A 0300` |
| **`G [addr]`** | Go / execute at `addr` (returns to monitor on `RTS` or `BRK`). Omit `addr` to resume from `BRK`/`NMI` freeze | `G 0300`<br>`G` |
| **`F start end val`** | Fill memory range (inclusive) with byte `val` | `F 0400 04FF 00` |
| **`T start end dest`** | Transfer/copy memory range (handles overlapping regions safely) | `T 0300 031F 0500` |
| **`C start end dest`** | Compare `start..end` against `dest`, printing differences | `C 0300 031F 0500` |
| **`H start end pat...`** | Hunt/search memory for hex bytes or an `"ASCII"` string | `H 8000 A000 "MEMORY"`<br>`H 0300 03FF A9 41` |
| **`S start end [name]`** | Save memory range to virtual Datasette tape (VIA `PA0–PA2`) | `S 0300 03FF "DEMO"`<br>`S 0300 033F TEST` |
| **`L [addr]`** | Load from virtual tape (uses saved start address unless `addr` overrides) | `L`<br>`L 0500` |
| **`V [addr]`** | Verify virtual tape contents against RAM | `V`<br>`V 0500` |

---

## 4. Quick Example: Assemble & Run a Program

At the `.` prompt, assemble a tiny program at `$0300` that prints `A` to the serial port and hits `BRK` (each line overtypes in place and prompts the next `.A xxxx ` address; press Enter on a blank `.A xxxx` line to return to `.`):

```text
.A 0300 LDA #$41
.A 0302 STA $5000
.A 0305 BRK
.A 0306
.D 0300 0305
.G 0300
```

It will print `A`, hit `BRK`, and drop right back into the monitor with `*BRK*` and the captured registers (`A=41`, `PC=0305`).

---

## 5. Starting Microsoft BASIC

1. At the `.` prompt, type:
   ```text
   B
   ```
2. At **`MEMORY SIZE?`**, press **Enter** (or type a decimal limit if you want to reserve top RAM).
3. At **`TERMINAL WIDTH?`**, press **Enter**.
4. You're in BASIC:
   ```basic
   10 FOR I = 1 TO 5
   20 PRINT "HELLO FROM 6502!"; I
   30 NEXT I
   RUN
   ```
5. Save and reload BASIC programs using the virtual Datasette:
   ```basic
   SAVE "DEMO"
   NEW
   LOAD
   LIST
   RUN
   ```
6. To return to the monitor from BASIC, reset the Pico (or call `emu.cpu.nmi()` from the REPL to freeze and inspect BASIC's RAM/registers, then type `G` to resume).

---

## 6. KERNAL Jump Table (`$FFC0–$FFF5`)

Any 6502 program can call the KERNAL through these fixed entry points (Zero Page `$F8–$FF` is automatically saved/restored to `$02F8–$02FF`):

| Address | Routine | Calling Convention |
| :--- | :--- | :--- |
| **`$FFC0`** | `LCD_INIT` | Initialize 16×2 HD44780 LCD on VIA (`PORTB`, `PA5–PA7`) |
| **`$FFC3`** | `LCD_CMD` | Send LCD command byte in `A` |
| **`$FFC6`** | `CHKKEY` | Non-blocking ACIA read: `C=1` + char in `A`, or `C=0` |
| **`$FFC9`** | `PUTSTR` | Print null-terminated string at `X` (lo) / `Y` (hi) to ACIA |
| **`$FFCC`** | `PUTHEX` | Print `A` as two hex digits to ACIA |
| **`$FFCF`** | `CHRIN` | Blocking read char from ACIA → `A` |
| **`$FFD2`** | `CHROUT` | Write char in `A` to ACIA |
| **`$FFD5`** | `TAPE_LOAD` | Load from virtual tape (`$02C0–$02DF` params; `C=1` on error) |
| **`$FFD8`** | `TAPE_SAVE` | Save `$02C0–$02C3` (`start..end`) + `$02D0` name to virtual tape |
| **`$FFDB`** | `TAPE_VERIFY` | Verify virtual tape against RAM (`C=1` on error/mismatch) |
| **`$FFDE`** | `PUTCRLF` | Print `CR` + `LF` to ACIA |
| **`$FFE1`** | `LCD_PUTCH` | Write ASCII char in `A` to LCD |
| **`$FFE4`** | `LCD_PUTSTR` | Print null-terminated string at `X` (lo) / `Y` (hi) to LCD |
| **`$FFE7`** | `LCD_CLEAR` | Clear LCD and home cursor |
| **`$FFEA`** | `LCD_GOTO` | Set LCD cursor: `X` = col (`0–15`), `Y` = row (`0–1`) |
| **`$FFED`** | `BASIC_LOAD` | Microsoft BASIC `LOAD` handler |
| **`$FFF0`** | `BASIC_SAVE` | Microsoft BASIC `SAVE` handler |
| **`$FFF3`** | `MONITOR` | Warm entry to Action Replay Monitor |

### Virtual Datasette Hardware & Storage ([`be6502/tape.py`](./be6502/tape.py))

* **VIA Pins:** `PA0` Motor, `PA1` Write pulse (rising edge), `PA2` Record/Play, `PA3` Sense (`0` = tape ready, `1` = no tape / EOT), `CA1` Read pulse (falling edge), Timer 1 for pulse-width measurement (`180` / `380` / `640` CPU cycles).
* **Storage:** Saves `.tap` pulse files to `tapes/` whenever the filesystem is writable, and automatically falls back to an in-RAM virtual cassette bank when `CIRCUITPY` is USB-mounted read-only. From the REPL, switch cassettes with `emu.tape.insert("game.tap")` or inspect with `emu.tape.list_tapes()`.
