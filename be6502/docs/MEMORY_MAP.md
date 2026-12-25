# Mapping the BE6502 — Complete Memory Map Manual

Complete byte-for-byte memory map of the **BE6502** computer (`$0000–$FFFF`, decimal `0–65535`), covering Zero Page, Stack, Monitor/KERNAL workspace, User RAM, VIC Video Chip, 6551 ACIA, 6522 VIA, Microsoft BASIC, Action Replay Monitor, KERNAL Jump Table, and 6502 Vectors.

> **Tip for BASIC users:** Every table includes both **Hex (`$xxxx`)** for assembly/monitor and **Decimal** for `PEEK()` / `POKE`.

---

## 1. Master 64 KB Overview (`$0000–$FFFF`)

| Hex Range | Decimal Range | Size | Block | Description |
| :--- | :--- | ---: | :--- | :--- |
| **`$0000–$00FF`** | `0–255` | 256 B | **Zero Page** | Fast 8-bit addressed RAM (BASIC vars, input buffer, `CHRGET`, free user ZP, Monitor & KERNAL scratch) |
| **`$0100–$01FF`** | `256–511` | 256 B | **Hardware Stack** | 6502 CPU stack (`SP` grows downward from `$01FF` to `$0100`) |
| **`$0200–$02FF`** | `512–767` | 256 B | **Page 2 Workspace** | Action Replay Monitor input buffer, saved CPU registers, Hunt buffer, KERNAL tape params & ZP backups |
| **`$0300–$3FFF`** | `768–16383` | 15,616 B | **User RAM / BASIC** | Free RAM for machine-code programs and Microsoft BASIC program/variable/string storage |
| **`$4000–$4FFF`** | `16384–20479` | 4,096 B | **VIC / CRTC Video** | Optional memory-mapped 40×25 / 29×19 color video chip, hybrid ROM/RAM charset, palette & 8 sprites |
| **`$5000–$5FFF`** | `20480–24575` | 4,096 B | **6551 ACIA (UART)** | Serial I/O (`usb_cdc.data` / PuTTY), 4 registers mirrored every 4 bytes |
| **`$6000–$7FFF`** | `24576–32767` | 8,192 B | **6522 VIA** | Parallel I/O, Timers T1/T2, Shift Register, HD44780 LCD & Virtual Datasette; mirrored every 16 bytes |
| **`$8000–$A009`** | `32768–40969` | 8,202 B | **Microsoft BASIC ROM** | Pure-ASM Microsoft BASIC (`msbasic.asm`: fixed 16 KB boot, `LOAD`/`SAVE`, `NEWSTT2`, `FRM_ELEMENT` hooks, `Z14=$EF`) |
| **`$A00A–$A0FF`** | `40970–41215` | 246 B | **Free ROM** | Unused space between Microsoft BASIC and BASIC Extensions (`$EA` fill) |
| **`$A100–$ADDB`** | `41216–44507` | 3,292 B | **BASIC Extensions ROM** | Native `$hex`/`%bin` literals, `>$`/`<$`/`>%`/`<%` converters, `CALL`, BBC-style `[ ... ]` inline 65C02 assembler |
| **`$ADDC–$BFFF`** | `44508–49151` | 4,644 B | **Free ROM** | Unused ROM space (`$EA` fill) |
| **`$C000–$D57B`** | `49152–54651` | 5,500 B | **Action Replay Monitor** | Interactive monitor, W65C02S assembler/disassembler & tape commands |
| **`$D57C–$DFFF`** | `54652–57343` | 2,692 B | **Free ROM** | Unused ROM space (NOP-filled `$EA`) |
| **`$E000–$E620`** | `57344–58912` | 1,569 B | **be6502 KERNAL ROM** | Serial, HD44780 LCD, Virtual Datasette & BASIC `LOAD`/`SAVE` drivers |
| **`$E621–$FFBF`** | `58913–65471` | 6,559 B | **Free ROM** | Unused ROM space (NOP-filled `$EA`) |
| **`$FFC0–$FFF5`** | `65472–65525` | 54 B | **KERNAL Jump Table** | 18 fixed 3-byte `JMP` entry points callable by any program |
| **`$FFF6–$FFF9`** | `65526–65529` | 4 B | **Free ROM** | Reserved padding before vectors |
| **`$FFFA–$FFFF`** | `65530–65535` | 6 B | **6502 Vectors** | Hardware `NMI`, `RESET`, and `IRQ/BRK` 16-bit vectors |

---

## 2. Zero Page (`$0000–$00FF` / `0–255`)

Every single Zero Page byte (`$00–$FF`), grouped by pointers, buffers, and structs. When Microsoft BASIC is not running, `$00–$EF` is completely free for machine-code programs.

### BASIC Vectors & Line Input (`$00–$64`)

| Hex | Dec | Size | Symbol | Description |
| :--- | :--- | ---: | :--- | :--- |
| `$00–$02` | `0–2` | 3 B | `GORESTART` | `JMP $8348` — BASIC warm restart entry |
| `$03–$05` | `3–5` | 3 B | `GOSTROUT` | `JMP $8972` — BASIC null-terminated string print vector |
| `$06–$07` | `6–7` | 2 B | `GOAYINT` | Pointer (`$8F0C`) to BASIC float-to-16-bit-integer routine |
| `$08–$09` | `8–9` | 2 B | `GOGIVEAYF` | Pointer (`$90DF`) to BASIC 16-bit-integer-to-float routine |
| `$0A–$0C` | `10–12` | 3 B | `USR` | `JMP` instruction for BASIC `USR(x)` function (`POKE 11,lo: POKE 12,hi` to hook machine code) |
| `$0D` | `13` | 1 B | `Z15` | BASIC terminal column / print counter |
| `$0E` | `14` | 1 B | `POSX` | Current horizontal cursor column (`POS(0)`) |
| `$0F` | `15` | 1 B | `Z17` | BASIC terminal width limit (default `72` / `$48`) |
| `$10` | `16` | 1 B | `Z18` | BASIC comma-tab right margin (default `56` / `$38`) |
| `$11–$12` | `17–18` | 2 B | `LINNUM` / `TXPSV` | Current parsed 16-bit BASIC line number / saved text pointer |
| `$13–$5A` | `19–90` | 72 B | `INPUTBUFFER` | BASIC keyboard line input & tokenization buffer |
| `$5B` | `91` | 1 B | `CHARAC` | Temporary search character during BASIC parsing |
| `$5C` | `92` | 1 B | `ENDCHR` | String-end delimiter character (typically `"` `$22`) |
| `$5D` | `93` | 1 B | `EOLPNTR` | Index into `INPUTBUFFER` during tokenization |
| `$5E` | `94` | 1 B | `DIMFLG` | Flag distinguishing `DIM` allocation from variable lookup |
| `$5F–$60` | `95–96` | 2 B | `VALTYP` | Data type flag (`$00` = numeric, `$FF` = string) + subtype |
| `$61` | `97` | 1 B | `DATAFLG` | Tokenization flag for `DATA` / quoted text |
| `$62` | `98` | 1 B | `SUBFLG` | Subscript / `FN` evaluation flag |
| `$63` | `99` | 1 B | `INPUTFLG` | Input mode (`$00` = `INPUT`, `$40` = `GET`, `$98` = `READ`) |
| `$64` | `100` | 1 B | `CPRMASK` | Relational operator mask (`<`, `=`, `>`) |

### BASIC Pointers, Variables & Floating-Point Engine (`$65–$DE`)

| Hex | Dec | Size | Symbol | Description |
| :--- | :--- | ---: | :--- | :--- |
| `$65` | `101` | 1 B | `TEMPPT` | Pointer to next free slot in temporary string descriptor stack |
| `$66–$67` | `102–103` | 2 B | `LASTPT` | Address of most recently allocated temporary string descriptor |
| `$68–$70` | `104–112` | 9 B | `TEMPST` | Temporary string descriptor stack (3 × 3-byte descriptors) |
| `$71–$72` | `113–114` | 2 B | `INDEX` | General-purpose 16-bit utility pointer (used by `FIX_LINKS`, etc.) |
| `$73–$74` | `115–116` | 2 B | `DEST` | Secondary 16-bit pointer (string/memory copy destination) |
| `$75–$79` | `117–121` | 5 B | `RESULT` | 5-byte floating-point multiplication/division scratch |
| `$7A–$7B` | `122–123` | 2 B | `TXTTAB` | **Start of BASIC program text** (default `$0301`) |
| `$7C–$7D` | `124–125` | 2 B | `VARTAB` | **Start of BASIC simple variables** (= byte right after program end) |
| `$7E–$7F` | `126–127` | 2 B | `ARYTAB` | **Start of BASIC array storage** |
| `$80–$81` | `128–129` | 2 B | `STREND` | **End of BASIC arrays** (bottom of free BASIC RAM) |
| `$82–$83` | `130–131` | 2 B | `FRETOP` | **Bottom of BASIC string heap** (grows downward from `MEMSIZ`) |
| `$84–$85` | `132–133` | 2 B | `FRESPC` | Temporary pointer for string allocation |
| `$86–$87` | `134–135` | 2 B | `MEMSIZ` | **Top of BASIC RAM** (fixed at `$4000` on boot — 16 KB RAM) |
| `$88–$89` | `136–137` | 2 B | `CURLIN` | Currently executing BASIC line number (`$FFxx` = direct mode) |
| `$8A–$8B` | `138–139` | 2 B | `OLDLIN` | Previous BASIC line number (for `CONT`) |
| `$8C–$8D` | `140–141` | 2 B | `OLDTEXT` | Saved `TXTPTR` for `CONT` |
| `$8E–$8F` | `142–143` | 2 B | `Z8C` | Current `DATA` line number |
| `$90–$91` | `144–145` | 2 B | `DATPTR` | Pointer to next item for `READ` |
| `$92–$93` | `146–147` | 2 B | `INPTR` | Pointer to current `INPUT` / `READ` data buffer |
| `$94–$95` | `148–149` | 2 B | `VARNAM` | Current 2-character BASIC variable name |
| `$96–$97` | `150–151` | 2 B | `VARPNT` | Pointer to current variable's value in RAM |
| `$98–$99` | `152–153` | 2 B | `FORPNT` | Pointer to `FOR` loop variable / `LET` target |
| `$9A–$9B` | `154–155` | 2 B | `LASTOP` | Operator precedence / saved pointer during expression eval |
| `$9C` | `156` | 1 B | `CPRTYP` | Comparison type flag |
| `$9D–$9E` | `157–158` | 2 B | `FNCNAM` / `TEMP3` | `DEF FN` function pointer / temporary pointer |
| `$9F–$A1` | `159–161` | 3 B | `DSCPTR` | String descriptor pointer / scratch |
| `$A2–$A3` | `162–163` | 2 B | `DSCLEN` / `JMPADRS` | String length / indirect `JMP` target (`JMP ($00A3)`) |
| `$A4` | `164` | 1 B | `Z52` | Garbage collection / expression scratch |
| `$A5` | `165` | 1 B | `ARGEXTENSION` | Floating-point `ARG` rounding extension byte |
| `$A6` | `166` | 1 B | `TEMP1` | General 1-byte scratch |
| `$A7–$A8` | `167–168` | 2 B | `HIGHDS` | Block-transfer destination pointer (`BLTU`) |
| `$A9–$AA` | `169–170` | 2 B | `HIGHTR` | Block-transfer source pointer (`BLTU`) |
| `$AB` | `171` | 1 B | `TEMP2` | General 1-byte scratch |
| `$AC` | `172` | 1 B | `INDX` / `TMPEXP` | Array index / temporary exponent |
| `$AD` | `173` | 1 B | `EXPON` | ASCII-to-float decimal exponent |
| `$AE` | `174` | 1 B | `LOWTR` | Pointer/index scratch |
| `$AF` | `175` | 1 B | `EXPSGN` | Exponent sign flag |
| `$B0–$B4` | `176–180` | 5 B | `FAC` | **Floating-Point Accumulator #1** (1-byte exponent + 4-byte mantissa) |
| `$B5` | `181` | 1 B | `FACSIGN` | Sign byte of `FAC` (`$00` = positive, `$FF` = negative) |
| `$B6` | `182` | 1 B | `SERLEN` | Polynomial series term counter (`SIN`/`COS`/`ATN`/`EXP`/`LOG`) |
| `$B7` | `183` | 1 B | `SHIFTSIGNEXT` | Sign-extension / shift-out byte for `FAC` |
| `$B8–$BC` | `184–188` | 5 B | `ARG` | **Floating-Point Accumulator #2** (1-byte exponent + 4-byte mantissa) |
| `$BD` | `189` | 1 B | `ARGSIGN` | Sign byte of `ARG` |
| `$BE–$BF` | `190–191` | 2 B | `STRNG1` / `SGNCPR` | String utility pointer 1 / sign comparison result |
| `$C0–$C1` | `192–193` | 2 B | `STRNG2` | String utility pointer 2 |
| `$C2–$D9` | `194–217` | 24 B | `CHRGET` | Self-modifying BASIC character-fetch routine (`CHRGOT=$C8`, **`TXTPTR=$C9–$CA`**, `CHRGOT2=$CF`) |
| `$DA–$DE` | `218–222` | 5 B | `RNDSEED` | 5-byte floating-point random number seed (`RND`) |

### Free User Zero Page, Monitor & KERNAL Scratch (`$DF–$FF`)

| Hex | Dec | Size | Symbol | Description |
| :--- | :--- | ---: | :--- | :--- |
| **`$DF–$E0`** | `223–224` | 2 B | `BEX_P_L / BEX_P_H` | Inline assembler active 16-bit PC (synced with BASIC variable `P`) |
| **`$E1`** | `225` | 1 B | `BEX_OPT` | Inline assembler `OPT` flags (bit 0 = listing, bit 1 = pass 2 / errors) |
| **`$E2–$EE`** | `226–238` | 13 B | `BEX_*` | BASIC Extensions & inline assembler scratch (`BEX_PTR`, `BEX_VAL`, `BEX_T0..T3`, `BEX_M0..M2`, `BEX_MIDX`, `BEX_MODE`) |
| **`$EF`** | `239` | 1 B | `Z14` | BASIC Ctrl-O output-suppress flag *(relocated from `$65` to fix upstream `w65c816sxb` collision with `TEMPPT`)* |
| `$F0–$F1` | `240–241` | 2 B | `PTR_L / PTR_H` | Monitor primary 16-bit pointer *(saved to `$02F0–$02F1` on freeze, restored on `G`)* |
| `$F2–$F3` | `242–243` | 2 B | `PTR2_L / PTR2_H` | Monitor secondary 16-bit pointer *(saved/restored via `$02F2–$02F3`)* |
| `$F4–$F7` | `244–247` | 4 B | `ZP_T0..ZP_T3` | Monitor disassembler/parser temp bytes *(saved/restored via `$02F4–$02F7`)* |
| `$F8–$F9` | `248–249` | 2 B | `K_PTR_L / K_PTR_H` | KERNAL 16-bit data/string pointer *(auto-saved/restored via `$02F8–$02F9`)* |
| `$FA–$FB` | `250–251` | 2 B | `K_CNT_L / K_CNT_H` | KERNAL 16-bit byte counter *(auto-saved/restored via `$02FA–$02FB`)* |
| `$FC–$FD` | `252–253` | 2 B | `K_CRC_L / K_CRC_H` | KERNAL 16-bit tape checksum *(auto-saved/restored via `$02FC–$02FD`)* |
| `$FE–$FF` | `254–255` | 2 B | `K_T0 / K_T1` | KERNAL bit-shift & pulse temp bytes *(auto-saved/restored via `$02FE–$02FF`)* |

---

## 3. Hardware Stack (`$0100–$01FF` / `256–511`)

| Hex | Dec | Size | Description |
| :--- | :--- | ---: | :--- |
| `$0100–$01FF` | `256–511` | 256 B | 6502 hardware stack (`PHA`/`PLA`, `JSR`/`RTS`, `BRK`/`IRQ`/`NMI`/`RTI`). Monitor resets `SP = $FF`; BASIC initializes `SP = $FC` and stores `FOR`/`GOSUB` frames here. |

---

## 4. Page 2: Monitor & KERNAL Workspace (`$0200–$02FF` / `512–767`)

| Hex | Dec | Size | Symbol | Description |
| :--- | :--- | ---: | :--- | :--- |
| `$0200–$027F` | `512–639` | 128 B | `INBUF` | Monitor command-line input buffer (null-terminated) |
| `$0280–$0281` | `640–641` | 2 B | `SAV_PC_L / H` | Saved Program Counter (captured on `BRK`/`NMI`, edited by `R PC`) |
| `$0282` | `642` | 1 B | `SAV_A` | Saved Accumulator (`A`) |
| `$0283` | `643` | 1 B | `SAV_X` | Saved X Index (`X`) |
| `$0284` | `644` | 1 B | `SAV_Y` | Saved Y Index (`Y`) |
| `$0285` | `645` | 1 B | `SAV_SP` | Saved Stack Pointer (`SP`) |
| `$0286` | `646` | 1 B | `SAV_P` | Saved Processor Status (`NV-BDIZC`) |
| `$0287` | `647` | 1 B | `FREEZE_FLG` | `0` = normal, `1` = frozen via `BRK`/`NMI` (`G` resumes via `RTI`) |
| `$0288–$0289` | `648–649` | 2 B | `CUR_L / H` | Monitor current address cursor (used by `M`, `D`, `A`) |
| `$028A–$028B` | `650–651` | 2 B | `END_L / H` | Monitor end address parameter |
| `$028C–$028D` | `652–653` | 2 B | `DST_L / H` | Monitor destination address scratch |
| `$028E–$0293` | `654–659` | 6 B | `TMP0..TMP5` | Monitor command/hex-parser scratch bytes |
| `$0294` | `660` | 1 B | `IN_IDX` | Saved `INBUF` index during resident assembly |
| `$0295` | `661` | 1 B | `HUNT_LEN` | Length of current `H` search pattern (`1–32`) |
| `$0296` | `662` | 1 B | `ASM_MODE` | `0` = `.` command prompt, `1` = continuous `.A XXXX ` assembler mode |
| `$0297` | `663` | 1 B | `ASM_OVER` | `1` = prefix `.A ` and emit `ESC[K]` on next `DIS_ONE_LINE` |
| `$0298–$029A` | `664–666` | 3 B | `ASM_M0..M2` | Parsed 3-character mnemonic buffer |
| `$029B` | `667` | 1 B | `ASM_MIDX` | Matched mnemonic table index |
| `$029C` | `668` | 1 B | `ASM_OPMODE` | Parsed addressing mode ID (`0–14`) |
| `$029D–$029E` | `669–670` | 2 B | `ASM_VALL / H` | Parsed operand value (16-bit) |
| `$029F` | `671` | 1 B | `ASM_HASVAL` | `1` if instruction includes an operand |
| `$02A0–$02BF` | `672–703` | 32 B | `HUNT_BUF` | Pattern buffer for Monitor `H` (Hunt) command |
| `$02C0–$02C1` | `704–705` | 2 B | `K_START_L / H` | KERNAL tape start address (`SAVE` input / `LOAD` override or output) |
| `$02C2–$02C3` | `706–707` | 2 B | `K_END_L / H` | KERNAL tape inclusive end address (`SAVE` input / `LOAD` output) |
| `$02C4` | `708` | 1 B | `K_FTYPE` | Tape file type (`$01` = BIN, `$02` = BASIC) |
| `$02C5` | `709` | 1 B | `K_FLAGS` | Tape flags: bit 0 = override load addr (`K_START`), bit 1 = verify only |
| `$02C6` | `710` | 1 B | `K_ERR` | Tape status: `0`=OK, `1`=NO TAPE, `2`=SYNC/EOT, `3`=CHECKSUM, `4`=VERIFY MISMATCH |
| `$02C7–$02C8` | `711–712` | 2 B | `K_LEN_L / H` | Tape transfer byte count (`END - START + 1`) |
| `$02C9` | `713` | 1 B | `K_HDR_TYPE` | Readback: file type from tape header |
| `$02CA–$02CB` | `714–715` | 2 B | `K_HDR_ST_L / H` | Readback: original saved start address from tape header |
| `$02CC–$02CD` | `716–717` | 2 B | `K_HDR_LN_L / H` | Readback: saved byte length from tape header |
| `$02CE` | `718` | 1 B | `K_BITBUF` | Pre-fetched first bit after sync pulse |
| `$02CF` | `719` | 1 B | `K_HAS_BIT` | `1` if `K_BITBUF` holds bit 7 of next byte |
| `$02D0–$02DF` | `720–735` | 16 B | `K_NAME` | Null-padded filename written by `TAPE_SAVE` |
| `$02E0–$02EF` | `736–751` | 16 B | `K_HDR_NAME` | Null-terminated filename read back by `TAPE_LOAD` / `TAPE_VERIFY` |
| `$02F0–$02F7` | `752–759` | 8 B | `ZP_SAVE` | Monitor backup of Zero Page `$F0–$F7` |
| `$02F8–$02FF` | `760–767` | 8 B | `K_ZP_SAVE` | KERNAL backup of Zero Page `$F8–$FF` |

---

## 5. User RAM & Microsoft BASIC (`$0300–$3FFF` / `768–16383`)

| Hex | Dec | Size | Description |
| :--- | :--- | ---: | :--- |
| `$0300` | `768` | 1 B | Leading `$00` sentinel required immediately before BASIC `TXTTAB` |
| `$0301–$3FFF` | `769–16383` | 15,615 B | **Free User RAM.** In machine code, `$0300–$3FFF` (15,616 B) is all yours. In Microsoft BASIC: tokenized program grows upward from `TXTTAB` (`$0301`), followed by simple variables (`VARTAB`), arrays (`ARYTAB..STREND`), free space, and string storage growing downward from `MEMSIZ` (`$4000`). |

---

## 6. VIC / CRTC Video Chip (`$4000–$4FFF` / `16384–20479`)

Optional plug-in video chip (`ENABLE_VIC = True` in `be6502/config.py`; reads `$00` when disabled). Drives the ST7796S 480×320 SPI TFT in **Mode 1 (`29×19` @ 2× = 16×16 px chars, 8 px border — default)** or **Mode 0 (`40×25` @ 1× = 8×8 px chars, 80×60 border)**.

### Video Memory Banks (`$4000–$4BFF`)

| Hex | Dec | Size | Symbol | Description |
| :--- | :--- | ---: | :--- | :--- |
| **`$4000–$43E7`** | `16384–17383` | 1,000 B | `VIC_SCREEN` | **40×25 Screen RAM** (`addr = $4000 + row * 40 + col`). Values **`$00–$7F`** (bit 7 = 0) ALWAYS render from the fixed internal 128-glyph ASCII ROM. Values **`$80–$FF`** (bit 7 = 1) render from Custom Charset RAM (`$4800–$4BFF`). |
| `$43E8–$43FF` | `17384–17407` | 24 B | *Spare* | Unused screen RAM scratchpad (R/W) |
| **`$4400–$47E7`** | `17408–18407` | 1,000 B | `VIC_COLOR` | **40×25 Color RAM** (`addr = $4400 + row * 40 + col`). **Low nibble (`bits 0–3`)** = Foreground color (`0–15`); **High nibble (`bits 4–7`)** = Background color (`0–15`). Example: `$67` (`103`) = Yellow on Blue. |
| `$47E8–$47FF` | `18408–18431` | 24 B | *Spare* | Unused color RAM scratchpad (R/W) |
| **`$4800–$4BFF`** | `18432–19455` | 1,024 B | `VIC_CHARRAM` | **Custom Charset RAM (`$80–$FF`)** — 128 editable 8×8 glyphs, 8 bytes/glyph (`addr = $4800 + (char - $80) * 8`, bit 7 = leftmost pixel). Hard boot copies default upper-128 graphics ROM here (`$80–$8F` 2×2 blocks, `$90–$AF` box drawing, `$B0–$BF` shades/patterns, `$C0–$CF` game sprites, `$D0–$DF` bars, `$E0–$FF` reverse `@.._`). **Preserved across soft reset!** |

### VIC Control, Palette & Sprite Registers (`$4C00–$4C7F`)

| Hex | Dec | Size | Symbol | R/W | Description |
| :--- | :--- | ---: | :--- | :---: | :--- |
| **`$4C00`** | `19456` | 1 B | `VIC_CTRL` | R/W | **Control Register** (default `$3B` / `59`):<br>• Bit 0 (`$01`): Display Enable (`1` = on)<br>• Bit 1 (`$02`): Zoom (`0` = 40×25 @ 1×; `1` = 29×19 @ 2×)<br>• Bit 2 (`$04`): VBLANK IRQ Enable (`1` = assert CPU IRQ each frame)<br>• Bit 3 (`$08`): Hardware Cursor Enable<br>• Bit 4 (`$10`): Hardware Cursor Blink<br>• Bit 5 (`$20`): Mirror ACIA Serial TX to VIC console (`1` = on; clear to `0` for games) |
| **`$4C01`** | `19457` | 1 B | `VIC_BORDER` | R/W | **Border color index (`0–15`)**, default `14` (Light Blue) |
| **`$4C02`** | `19458` | 1 B | `VIC_BGCOL` | R/W | **Default background color (`0–15`)** used by `CLS`/`SCROLL`/`PUTCH`, default `6` (Blue) |
| **`$4C03`** | `19459` | 1 B | `VIC_STATUS` | R | **Status Register:** Bit 7 (`$80`) = VBLANK IRQ occurred (**reading clears Bit 7**); Bit 0 (`$01`) = currently in VBLANK |
| **`$4C04`** | `19460` | 1 B | `VIC_FRAME` | R | **Frame Counter (`0–255`)**, increments every `VIC_FRAME_CYCLES` (`16667` CPU cycles) |
| **`$4C05`** | `19461` | 1 B | `VIC_CUR_X` | R/W | Hardware console cursor column (`0–39`, wraps at `29` in 2× mode) |
| **`$4C06`** | `19462` | 1 B | `VIC_CUR_Y` | R/W | Hardware console cursor row (`0–24`, scrolls at `19` in 2× mode) |
| **`$4C07`** | `19463` | 1 B | `VIC_CMD` | W | **Hardware Command Register:**<br>• `$01`: Clear screen + home cursor<br>• `$02`: Scroll screen & color RAM up 1 row<br>• `$03`: Reload default upper-128 graphics ROM → `$4800–$4BFF`<br>• `$04`: Copy lower-128 ASCII ROM → `$4800–$4BFF`<br>• `$05`: Copy inverted lower-128 ASCII ROM → `$4800–$4BFF`<br>• `$06`: Force full display redraw |
| **`$4C08`** | `19464` | 1 B | `VIC_FGCOL` | R/W | **Default foreground color (`0–15`)** used by `CLS`/`PUTCH`/cursor, default `14` (Light Blue) |
| **`$4C09`** | `19465` | 1 B | `VIC_PUTCH` | W | **Hardware Console Print:** prints byte at `(CUR_X, CUR_Y)` with auto-wrap, auto-scroll, CR/LF/BS/FF, and VT100 `ESC[K]` |
| `$4C0A–$4C0F` | `19466–19471` | 6 B | *Reserved* | — | Reads `$00` |
| **`$4C10–$4C3F`** | `19472–19519` | 48 B | `VIC_PALETTE` | R/W | **16-Color RGB888 Palette** (`$4C10 + color*3` = R, `+1` = G, `+2` = B). Defaults to C64 Colodore palette:<br>`0` Black, `1` White, `2` Red, `3` Cyan, `4` Purple, `5` Green, `6` Blue, `7` Yellow, `8` Orange, `9` Brown, `10` LtRed, `11` DkGrey, `12` MdGrey, `13` LtGreen, `14` LtBlue, `15` LtGrey |
| **`$4C40–$4C7F`** | `19520–19583` | 64 B | `VIC_SPRITES` | R/W | **8 Hardware Sprites** (`base = $4C40 + n * 8`, `n = 0..7`):<br>• `+0`: `X_lo` (playfield pixel X low byte)<br>• `+1`: `X_hi` (bit 0 = playfield pixel X bit 8, range `0–319`)<br>• `+2`: `Y` (playfield pixel Y, range `0–199`)<br>• `+3`: `GLYPH` (`$00–$7F` ROM or `$80–$FF` Custom Charset RAM)<br>• `+4`: `COLOR` (`0–15` foreground; 0-bits are transparent)<br>• `+5`: `FLAGS` (bit 0 = Enable, bit 1 = 2× scale, bit 2 = Flip H, bit 3 = Flip V)<br>• `+6..+7`: Reserved scratch |
| `$4C80–$4FFF` | `19584–20479` | 896 B | *Reserved* | — | Unmapped expansion space (reads `$00`) |

---

## 7. W65C51N ACIA — Serial UART (`$5000–$5FFF` / `20480–24575`)

Registers mirror every 4 bytes (`addr & $03`). Connected to `usb_cdc.data` (second USB COM port for PuTTY) and optionally mirrored to VIC when `VIC_CTRL` bit 5 = `1`.

| Hex | Dec | Symbol | R/W | Description |
| :--- | :--- | :--- | :---: | :--- |
| **`$5000`** | `20480` | `ACIA_DATA` | R / W | **Read:** pop next received byte from RX buffer (`$00` if empty). **Write:** transmit byte over USB serial (and mirror to VIC if enabled). |
| **`$5001`** | `20481` | `ACIA_STATUS` | R / W | **Read:** Status register (and **clears Bit 7 IRQ**):<br>• Bit 3 (`$08`): `RDRF` — Receive Data Register Full (key ready)<br>• Bit 4 (`$10`): `TDRE` — Transmit Data Register Empty (always `1`)<br>• Bit 7 (`$80`): `IRQ` — RX interrupt occurred<br>**Write:** Programmed soft reset (clears RX buffer & IRQ, sets `ACIA_CMD = $02`, `ACIA_CTRL = $00`). |
| **`$5002`** | `20482` | `ACIA_CMD` | R / W | **Command Register** (reset default `$02`):<br>• Bit 1 (`$02`): `0` = RX IRQ enabled (asserts CPU IRQ when byte arrives), `1` = RX IRQ disabled (`$0B` used by Monitor/BASIC). |
| **`$5003`** | `20483` | `ACIA_CTRL` | R / W | **Control Register** (stored for compatibility; Monitor writes `$1F` = 19200 8N1). |

---

## 8. W65C22S VIA — Versatile Interface Adapter (`$6000–$7FFF` / `24576–32767`)

Registers mirror every 16 bytes (`addr & $0F`). Drives both the **HD44780 16×2 LCD** and the **Virtual Pulse-Width Datasette** without pin overlap.

| Hex | Dec | Symbol | R/W | Description |
| :--- | :--- | :--- | :---: | :--- |
| **`$6000`** | `24576` | `VIA_ORB` | R / W | **Port B** (`PB0–PB7` = LCD Data Bus `D0–D7`; reading/writing clears `IFR_CB1` & non-independent `IFR_CB2`) |
| **`$6001`** | `24577` | `VIA_ORA` | R / W | **Port A (with handshake)** — clears `IFR_CA1` & non-independent `IFR_CA2`:<br>• `PA0` (`$01`, out): Tape `MOTOR` (`1`=on, `0`=stop/commit/rewind)<br>• `PA1` (`$02`, out): Tape `WRITE` (rising edge records pulse)<br>• `PA2` (`$04`, out): Tape `REC` (`1`=record, `0`=play)<br>• `PA3` (`$08`, in): Tape `SENSE` (`0`=ready, `1`=no tape/EOT)<br>• `PA4` (`$10`): Free<br>• `PA5` (`$20`, out): LCD `RS` (`0`=cmd, `1`=data)<br>• `PA6` (`$40`, out): LCD `RW` (`0`=write, `1`=read)<br>• `PA7` (`$80`, out): LCD `E` (enable strobe) |
| **`$6002`** | `24578` | `VIA_DDRB` | R / W | Port B Data Direction (`1` = output, `0` = input) |
| **`$6003`** | `24579` | `VIA_DDRA` | R / W | Port A Data Direction (`1` = output, `0` = input) |
| **`$6004`** | `24580` | `VIA_T1CL` | R / W | **Read:** Timer 1 Counter Low (clears `IFR_T1`). **Write:** Timer 1 Latch Low. |
| **`$6005`** | `24581` | `VIA_T1CH` | R / W | **Read:** Timer 1 Counter High. **Write:** Latch High, loads `T1C = latch`, clears `IFR_T1`, starts T1. |
| **`$6006`** | `24582` | `VIA_T1LL` | R / W | Timer 1 Latch Low |
| **`$6007`** | `24583` | `VIA_T1LH` | R / W | Timer 1 Latch High (write clears `IFR_T1`) |
| **`$6008`** | `24584` | `VIA_T2CL` | R / W | **Read:** Timer 2 Counter Low (clears `IFR_T2`). **Write:** Timer 2 Latch Low. |
| **`$6009`** | `24585` | `VIA_T2CH` | R / W | **Read:** Timer 2 Counter High. **Write:** Loads `T2C`, clears `IFR_T2`, starts T2. |
| **`$600A`** | `24586` | `VIA_SR` | R / W | 8-bit Shift Register (clears `IFR_SR`, starts 8-cycle shift when enabled in `ACR`) |
| **`$600B`** | `24587` | `VIA_ACR` | R / W | **Auxiliary Control:** b0=PA latch, b1=PB latch, b2–4=SR mode, b5=T2 PB6 pulse count, b6=T1 free-run, b7=T1 PB7 toggle |
| **`$600C`** | `24588` | `VIA_PCR` | R / W | **Peripheral Control:** b0=CA1 edge (`0`=falling for Tape Read, `1`=rising), b1–3=CA2, b4=CB1, b5–7=CB2 |
| **`$600D`** | `24589` | `VIA_IFR` | R / W | **Interrupt Flag:** b0=CA2, b1=CA1 (Tape pulse), b2=SR, b3=CB2, b4=CB1, b5=T2, b6=T1, b7=Any enabled IRQ. Write 1-bits to clear. |
| **`$600E`** | `24590` | `VIA_IER` | R / W | **Interrupt Enable:** Write with bit 7=`1` to enable masked bits, bit 7=`0` to disable. Reads with bit 7=`1`. |
| **`$600F`** | `24591` | `VIA_ORA_NH` | R / W | Port A Output/Input **without** clearing `CA1`/`CA2` interrupt flags |

---

## 9. System ROM (`$8000–$FFFF` / `32768–65535`)

Loaded from `be6502/roms/ar_basic.bin` (read-only to the 6502; writes are ignored). Built 100% from native **KickAssembler v5.25** `.asm` sources in `be6502/asm/` (`ar_basic.asm` importing `msbasic.asm`, `ar_monitor.asm`, `opcode_tables.asm`, `kernal.asm`, `basic_ext.asm`) via `python -B be6502/roms/build_ar_rom.py` (outputs `.bin` into `be6502/roms/`).

### Microsoft BASIC (`$8000–$A009`, `msbasic.asm`)

| Hex | Dec | Size | Description |
| :--- | :--- | ---: | :--- |
| `$8000–$8002` | `32768–32770` | 3 B | Cold start vector (`JMP COLD_START`) |
| `$8003–$803E` | `32771–32830` | 60 B | Statement `TOKEN_ADDRESS_TABLE` (`handler - 1`); `LOAD` → `KRN_BAS_LOAD` (`$FFED`), `SAVE` → `KRN_BAS_SAVE` (`$FFF0`) |
| `$8087–$8257` | `32903–33367` | 465 B | BASIC keyword name table (`TOKEN_NAME_TABLE`) & operator/function tables |
| `$8258–$A009` | `33368–40969` | 7,602 B | BASIC interpreter core (`NEWSTT2` → `BEX_EXEC_STMT`; `FRM_ELEMENT` → `BEX_FRM_ELEM`; `COLD_START` fixed 16 KB `$4000` instant boot; `Z14 = $EF`) |
| `$A00A–$A0FF` | `40970–41215` | 246 B | **Free ROM** (`$EA` fill) |
| `$A100–$ADDB` | `41216–44507` | 3,292 B | **BASIC Extensions (`basic_ext.asm`)** — `$hex`/`%bin` literals, `>$`/`<$`/`>%`/`<%` converters, `CALL addr`, BBC-style `[ ... ]` two-pass W65C02S inline assembler |
| `$ADDC–$BFFF` | `44508–49151` | 4,644 B | **Free ROM** (`$EA` fill) |

### Action Replay 65C02 Monitor (`$C000–$D57B`)

| Hex | Dec | Description |
| :--- | :--- | :--- |
| `$C000` | `49152` | `MON_RESET` — Hardware reset entry (initializes ACIA & Monitor state, prints banner) |
| `$C049` | `49225` | `MON_NMI` — NMI Freeze handler (captures CPU regs & ZP `$F0–$F7`, prints `*NMI FREEZE*`) |
| `$C07E` | `49278` | `MON_IRQ` — IRQ / `BRK` handler (adjusts PC back 2 on `BRK`, prints `*BRK*` + regs) |
| `$C0CB` | `49355` | `MON_RTS_RET` — Return target when user code started with `G addr` executes `RTS` |
| `$C10D–$D57B` | `49421–54651` | Monitor command loop (`?`, `B`, `R`, `M`, `:`, `>`, `F`, `T`, `C`, `H`, `S`, `L`, `V`, `G`, `D`, `A`), W65C02S + Rockwell disassembler/assembler, strings, and opcode lookup tables (`MNEM_TBL`, `OP_MNEM`, `OP_MODE`) |
| `$D57C–$DFFF` | `54652–57343` | **Free ROM** (`$EA` fill) |

### be6502 KERNAL (`$E000–$E620`) & Fixed Jump Table (`$FFC0–$FFF5`)

All public KERNAL routines preserve Zero Page `$F8–$FF` automatically.

| Hex | Dec | Symbol | Calling Convention |
| :--- | :--- | :--- | :--- |
| `$E000–$E620` | `57344–58912` | *KERNAL Code* | Internal Serial, HD44780 LCD, Pulse-Width Datasette & BASIC `LOAD`/`SAVE` code |
| `$E621–$FFBF` | `58913–65471` | **Free ROM** | 6,559 B free for future KERNAL routines (`$EA` fill) |
| **`$FFC0`** | `65472` | `KRN_LCD_INIT` | Init 16×2 HD44780 LCD (8-bit, 2-line, clear) |
| **`$FFC3`** | `65475` | `KRN_LCD_CMD` | Send LCD command byte in `A` |
| **`$FFC6`** | `65478` | `KRN_CHKKEY` | Non-blocking ACIA read: `C=1` + byte in `A`, or `C=0` |
| **`$FFC9`** | `65481` | `KRN_PUTSTR` | Print null-terminated string at `X` (lo) / `Y` (hi) to ACIA |
| **`$FFCC`** | `65484` | `KRN_PUTHEX` | Print `A` as two uppercase hex digits to ACIA |
| **`$FFCF`** | `65487` | `KRN_CHRIN` | Blocking read byte from ACIA → `A` |
| **`$FFD2`** | `65490` | `KRN_CHROUT` | Write byte in `A` to ACIA (mirrors to VIC if `VIC_CTRL` b5=1) |
| **`$FFD5`** | `65493` | `KRN_TAPE_LOAD` | Load from Virtual Datasette (`$02C0–$02DF` params; `C=1` on error) |
| **`$FFD8`** | `65496` | `KRN_TAPE_SAVE` | Save `[K_START..K_END]` + `K_NAME` to Virtual Datasette |
| **`$FFDB`** | `65499` | `KRN_TAPE_VERIFY` | Verify Virtual Datasette against RAM (`C=1` on error/mismatch) |
| **`$FFDE`** | `65502` | `KRN_PUTCRLF` | Print `CR` (`$0D`) + `LF` (`$0A`) to ACIA |
| **`$FFE1`** | `65505` | `KRN_LCD_PUTCH` | Print ASCII byte in `A` to HD44780 LCD |
| **`$FFE4`** | `65508` | `KRN_LCD_PUTSTR` | Print null-terminated string at `X` (lo) / `Y` (hi) to LCD |
| **`$FFE7`** | `65511` | `KRN_LCD_CLEAR` | Clear HD44780 LCD and home cursor |
| **`$FFEA`** | `65514` | `KRN_LCD_GOTO` | Position LCD cursor: `X` = col (`0–15`), `Y` = row (`0–1`) |
| **`$FFED`** | `65517` | `KRN_BASIC_LOAD` | Microsoft BASIC `LOAD` handler |
| **`$FFF0`** | `65520` | `KRN_BASIC_SAVE` | Microsoft BASIC `SAVE` handler |
| **`$FFF3`** | `65523` | `KRN_MONITOR` | Warm entry to Action Replay Monitor (`MON_LOOP`) |

### 6502 Hardware Vectors (`$FFFA–$FFFF`)

| Hex | Dec | Vector | Value | Target |
| :--- | :--- | :--- | :--- | :--- |
| **`$FFFA–$FFFB`** | `65530–65531` | **NMI** | `$C049` | `MON_NMI` (Action Replay Freeze) |
| **`$FFFC–$FFFD`** | `65532–65533` | **RESET** | `$C000` | `MON_RESET` (System Boot) |
| **`$FFFE–$FFFF`** | `65534–65535` | **IRQ / BRK** | `$C07E` | `MON_IRQ` (Breakpoint / Hardware IRQ Handler) |
