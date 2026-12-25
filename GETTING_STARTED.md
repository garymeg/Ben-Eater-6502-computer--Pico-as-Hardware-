# be6502 Getting Started Guide

Quick reference for the **Ben Eater 6502 Computer Emulator** running the combined Action Replay 65C02 Monitor + Microsoft BASIC ROM ([`roms/ar_basic.bin`](./roms/ar_basic.bin)).

---

## 1. Booting & Connecting

1. Power or reset the Pico. With `WAIT_FOR_PUTTY = True` in [`config.py`](./config.py), the emulator waits for PuTTY (or another serial terminal) to connect to the **second COM port** (`usb_cdc.data`).
2. Once connected, you'll see the monitor banner and `.` prompt:
   ```text
   ACTION REPLAY 65C02 MONITOR
   ? FOR HELP  |  B FOR BASIC
   .
   ```
   *(Commands are case-insensitive.)*

---

## 2. Memory Map ([`bus.py`](./bus.py))

| Address Range | Size | Hardware / Use | Notes |
| :--- | :--- | :--- | :--- |
| `$0000–$00FF` | 256 B | **Zero Page** | Fast addressing; monitor saves/restores `$F0–$F7` on freeze/Go |
| `$0100–$01FF` | 256 B | **6502 Stack** | Hardware stack |
| `$0200–$02FF` | 256 B | **Monitor Scratch** | `$0200–$027F` input buffer; `$0280–$02FF` saved registers/state |
| `$0300–$3FFF` | ~15.25 KB | **User RAM / BASIC** | Free RAM for machine code & BASIC programs |
| `$4000–$4FFF` | 4 KB | **Unmapped** | Reads `$00` |
| `$5000–$5FFF` | 4 KB | **6551 ACIA (UART)** ([`acia.py`](./acia.py)) | Mirrored every 4 bytes: `$5000` Data, `$5001` Status, `$5002` Cmd, `$5003` Ctrl |
| `$6000–$7FFF` | 8 KB | **6522 VIA** ([`via.py`](./via.py)) | Mirrored every 16 bytes: `$6000–$6003` Ports/DDR, `$6004–$6009` T1/T2, `$600A–$600F` SR/ACR/PCR/IFR/IER |
| `$8000–$A0C5` | ~8.2 KB | **Microsoft BASIC** | Cold start at `$8000` |
| `$A0C6–$BFFF` | ~7.8 KB | **Free ROM** | Available for future expansion |
| `$C000–$D127` | ~4.3 KB | **Action Replay Monitor** | Monitor code & W65C02S disassembler/assembler tables |
| `$D128–$FFF9` | ~11.7 KB | **Free ROM** | Available for future expansion |
| `$FFFA–$FFFF` | 6 B | **6502 Vectors** | `NMI=$C046` (Freeze), `RESET=$C000`, `IRQ/BRK=$C07B` |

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

---

## 4. Quick Example: Assemble & Run a Program

At the `.` prompt, assemble a tiny program at `$0300` that prints `A` to the serial port and hits `BRK`:

```text
.A 0300
0300: LDA #$41
0302: STA $5000
0305: BRK
0306:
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
5. To return to the monitor from BASIC, reset the Pico (or call `emu.cpu.nmi()` from the REPL to freeze and inspect BASIC's RAM/registers, then type `G` to resume).
