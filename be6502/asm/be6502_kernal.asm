// ============================================================================
// be6502 KERNAL & Hardware Definitions for KickAssembler
// ============================================================================
// Usage in your own KickAssembler program:
//
//   #import "be6502_kernal.asm"
//   * = USER_RAM "Main"
//   main:
//       jsr KRN_LCD_INIT
//       :LcdPrintStr(msg)
//       :PrintStr(msg)
//       jsr KRN_PUTCRLF
//       rts                     // Returns cleanly to Monitor when run via G 0300
//   msg:
//       .text "HELLO BE6502!"
//       .byte 0
// ============================================================================

#importonce
.cpu _65c02

// ----------------------------------------------------------------------------
// Memory Map Constants
// ----------------------------------------------------------------------------
.const ZP_START        = $0000  // Zero Page ($0000-$00FF; KERNAL preserves $F8-$FF)
.const STACK_START     = $0100  // Hardware Stack ($0100-$01FF)
.const MON_SCRATCH     = $0200  // Monitor / KERNAL Page 2 workspace ($0200-$02FF)
.const USER_RAM        = $0300  // Free User RAM ($0300-$3FFF, ~15.25 KB)
.const RAM_END         = $3FFF

.const BASIC_START     = $8000  // Microsoft BASIC cold start
.const MON_START       = $C000  // Action Replay 65C02 Monitor
.const KERNAL_START    = $E000  // be6502 KERNAL implementation

// ----------------------------------------------------------------------------
// Optional BE6502 VIC / CRTC Video Chip ($4000-$4FFF, 4 KB)
// ----------------------------------------------------------------------------
.const VIC_SCREEN      = $4000  // 40x25 Screen RAM ($4000-$43E7; bit7=0 ROM, 1 RAM)
.const VIC_COLOR       = $4400  // 40x25 Color RAM  ($4400-$47E7; lo=FG, hi=BG)
.const VIC_CHARRAM     = $4800  // Custom Charset RAM ($4800-$4BFF; 128 x 8B, $80-$FF)
.const VIC_CTRL        = $4C00  // b0=EN, b1=2x(30x20), b2=VBL_IRQ, b3=CUR_EN, b4=BLINK, b5=MIRROR_SER
.const VIC_BORDER      = $4C01  // Border color index (0..15)
.const VIC_BGCOL       = $4C02  // Default background / clear color (0..15)
.const VIC_STATUS      = $4C03  // R: b7=VBLANK IRQ (read clears), b0=in VBLANK
.const VIC_FRAME       = $4C04  // R: Free-running frame counter (0..255)
.const VIC_CUR_X       = $4C05  // Hardware cursor X (0..39)
.const VIC_CUR_Y       = $4C06  // Hardware cursor Y (0..24)
.const VIC_CMD         = $4C07  // W: 1=CLS, 2=SCROLL, 3=ROM_HI, 4=ROM_LO, 5=INV_LO, 6=REDRAW
.const VIC_FGCOL       = $4C08  // Default foreground color (0..15)
.const VIC_PUTCH       = $4C09  // W: Print ASCII char at (CUR_X, CUR_Y) w/ wrap & scroll
.const VIC_PALETTE     = $4C10  // 16 x 3B RGB888 palette ($4C10-$4C3F)
.const VIC_SPRITES     = $4C40  // 8 x 8B hardware sprites ($4C40-$4C7F)

// VIC Sprite field offsets (add to VIC_SPRITES + sprite_index * 8)
.const SPR_X_LO        = 0
.const SPR_X_HI        = 1
.const SPR_Y           = 2
.const SPR_GLYPH       = 3      // $00-$7F ROM or $80-$FF Custom Charset RAM
.const SPR_COLOR       = 4      // Foreground color (0..15; 0 pixels transparent)
.const SPR_FLAGS       = 5      // b0=EN, b1=2x, b2=FLIP_H, b3=FLIP_V

// VIC_CMD command values
.const VIC_CMD_CLS     = $01
.const VIC_CMD_SCROLL  = $02
.const VIC_CMD_ROM_HI  = $03    // Copy default upper-128 graphics ROM -> $4800-$4BFF
.const VIC_CMD_ROM_LO  = $04    // Copy lower-128 ASCII ROM -> $4800-$4BFF
.const VIC_CMD_INV_LO  = $05    // Copy inverted lower-128 ASCII ROM -> $4800-$4BFF
.const VIC_CMD_REDRAW  = $06

// Classic Commodore 64 default palette indices
.const COL_BLACK       = 0
.const COL_WHITE       = 1
.const COL_RED         = 2
.const COL_CYAN        = 3
.const COL_PURPLE      = 4
.const COL_GREEN       = 5
.const COL_BLUE        = 6
.const COL_YELLOW      = 7
.const COL_ORANGE      = 8
.const COL_BROWN       = 9
.const COL_LTRED       = 10
.const COL_DKGREY      = 11
.const COL_MDGREY      = 12
.const COL_LTGREEN     = 13
.const COL_LTBLUE      = 14
.const COL_LTGREY      = 15

// ----------------------------------------------------------------------------
// 6551 ACIA (UART) Hardware Registers ($5000-$5FFF, mirrored every 4 bytes)
// ----------------------------------------------------------------------------
.const ACIA_DATA       = $5000  // Read = RX byte, Write = TX byte
.const ACIA_STATUS     = $5001  // Read = Status (clears IRQ), Write = Soft Reset
.const ACIA_CMD        = $5002  // Command Register (Bit 1: 0=RX IRQ on, 1=off)
.const ACIA_CTRL       = $5003  // Control Register

.const ACIA_RDRF       = $08    // Bit 3: Receive Data Register Full
.const ACIA_TDRE       = $10    // Bit 4: Transmit Data Register Empty
.const ACIA_IRQ        = $80    // Bit 7: Interrupt Request occurred

// ----------------------------------------------------------------------------
// 6522 VIA Hardware Registers ($6000-$7FFF, mirrored every 16 bytes)
// ----------------------------------------------------------------------------
.const VIA_ORB         = $6000  // Port B Output/Input (LCD D0-D7)
.const VIA_ORA         = $6001  // Port A Output/Input (with CA1/CA2 handshake)
.const VIA_DDRB        = $6002  // Data Direction B
.const VIA_DDRA        = $6003  // Data Direction A
.const VIA_T1CL        = $6004  // Timer 1 Counter Low (R) / Latch Low (W)
.const VIA_T1CH        = $6005  // Timer 1 Counter High (W loads & starts)
.const VIA_T1LL        = $6006  // Timer 1 Latch Low
.const VIA_T1LH        = $6007  // Timer 1 Latch High
.const VIA_T2CL        = $6008  // Timer 2 Counter Low (R) / Latch Low (W)
.const VIA_T2CH        = $6009  // Timer 2 Counter High (W loads & starts)
.const VIA_SR          = $600A  // Shift Register
.const VIA_ACR         = $600B  // Auxiliary Control Register
.const VIA_PCR         = $600C  // Peripheral Control Register
.const VIA_IFR         = $600D  // Interrupt Flag Register
.const VIA_IER         = $600E  // Interrupt Enable Register
.const VIA_ORA_NH      = $600F  // Port A Output/Input (no handshake)

// VIA Port A bit assignments
.const TAPE_MOTOR      = $01    // PA0 (out): 1 = motor ON, 0 = stop & auto-rewind
.const TAPE_WRITE      = $02    // PA1 (out): rising edge writes pulse to .tap
.const TAPE_REC        = $04    // PA2 (out): 1 = record, 0 = playback
.const TAPE_SENSE      = $08    // PA3 (in) : 0 = tape ready, 1 = no tape / EOT
.const LCD_RS          = $20    // PA5 (out): LCD Register Select (0=cmd, 1=data)
.const LCD_RW          = $40    // PA6 (out): LCD Read/Write
.const LCD_E           = $80    // PA7 (out): LCD Enable strobe

// ----------------------------------------------------------------------------
// Fixed KERNAL Jump Table ($FFC0-$FFF5)
// All public routines preserve Zero Page $F8-$FF automatically.
// ----------------------------------------------------------------------------
.const KRN_LCD_INIT    = $FFC0  // Init 16x2 HD44780 LCD (8-bit, 2-line, clear)
.const KRN_LCD_CMD     = $FFC3  // Send LCD command byte in A
.const KRN_CHKKEY      = $FFC6  // Non-blocking ACIA key check: C=1 + A, else C=0
.const KRN_PUTSTR      = $FFC9  // Print null-term string at X(lo)/Y(hi) to ACIA
.const KRN_PUTHEX      = $FFCC  // Print A as 2 uppercase hex digits to ACIA
.const KRN_CHRIN       = $FFCF  // Blocking read char from ACIA -> A
.const KRN_CHROUT      = $FFD2  // Write char in A to ACIA
.const KRN_TAPE_LOAD   = $FFD5  // Load from virtual tape (C=0 OK, C=1 error)
.const KRN_TAPE_SAVE   = $FFD8  // Save [K_START..K_END] to virtual tape
.const KRN_TAPE_VERIFY = $FFDB  // Verify virtual tape vs RAM (C=0 OK, C=1 error)
.const KRN_PUTCRLF     = $FFDE  // Print CR + LF to ACIA
.const KRN_LCD_PUTCH   = $FFE1  // Print ASCII char in A to HD44780 LCD
.const KRN_LCD_PUTSTR  = $FFE4  // Print null-term string at X(lo)/Y(hi) to LCD
.const KRN_LCD_CLEAR   = $FFE7  // Clear LCD and home cursor
.const KRN_LCD_GOTO    = $FFEA  // Set LCD cursor: X=col (0..15), Y=row (0..1)
.const KRN_BASIC_LOAD  = $FFED  // Microsoft BASIC LOAD entry
.const KRN_BASIC_SAVE  = $FFF0  // Microsoft BASIC SAVE entry
.const KRN_MONITOR     = $FFF3  // Warm entry to Action Replay Monitor

// ----------------------------------------------------------------------------
// KERNAL Tape Parameters & Header Buffer ($02C0-$02EF)
// ----------------------------------------------------------------------------
.const K_START_L       = $02C0  // Start addr lo (SAVE in / LOAD override or out)
.const K_START_H       = $02C1  // Start addr hi
.const K_END_L         = $02C2  // Inclusive end addr lo (SAVE in / LOAD out)
.const K_END_H         = $02C3  // Inclusive end addr hi
.const K_FTYPE         = $02C4  // File type: K_FTYPE_BIN or K_FTYPE_BASIC
.const K_FLAGS         = $02C5  // Bit 0: override load addr; Bit 1: verify mode
.const K_ERR           = $02C6  // Last tape status/error code
.const K_LEN_L         = $02C7  // Byte length lo
.const K_LEN_H         = $02C8  // Byte length hi
.const K_HDR_TYPE      = $02C9  // Readback: file type from tape header
.const K_HDR_ST_L      = $02CA  // Readback: saved start addr lo
.const K_HDR_ST_H      = $02CB  // Readback: saved start addr hi
.const K_HDR_LN_L      = $02CC  // Readback: saved length lo
.const K_HDR_LN_H      = $02CD  // Readback: saved length hi
.const K_NAME          = $02D0  // 16-byte null-padded filename to write ($02D0-$02DF)
.const K_HDR_NAME      = $02E0  // 16-byte null-term filename read back ($02E0-$02EF)

// File types, flags, and error codes
.const K_FTYPE_BIN     = $01
.const K_FTYPE_BASIC   = $02

.const K_FLG_OVERRIDE  = $01    // Load to K_START instead of header's address
.const K_FLG_VERIFY    = $02    // Compare tape against RAM without writing

.const K_ERR_OK        = $00
.const K_ERR_NOTAPE    = $01    // No tape loaded / PA3 high
.const K_ERR_SYNC      = $02    // Sync lost or unexpected end-of-tape
.const K_ERR_CRC       = $03    // Header or data checksum mismatch
.const K_ERR_VERIFY    = $04    // RAM differs from tape during verify

// ----------------------------------------------------------------------------
// Convenience Macros
// ----------------------------------------------------------------------------

// Print a null-terminated string to ACIA serial terminal
.macro PrintStr(addr) {
    ldx #<addr
    ldy #>addr
    jsr KRN_PUTSTR
}

// Print a null-terminated string to the HD44780 LCD
.macro LcdPrintStr(addr) {
    ldx #<addr
    ldy #>addr
    jsr KRN_LCD_PUTSTR
}

// Move HD44780 LCD cursor to (col 0..15, row 0..1)
.macro LcdGoto(col, row) {
    ldx #col
    ldy #row
    jsr KRN_LCD_GOTO
}

// Save inclusive memory range [startAddr..endAddr] to virtual tape as BIN
.macro TapeSave(startAddr, endAddr) {
    lda #<startAddr
    sta K_START_L
    lda #>startAddr
    sta K_START_H
    lda #<endAddr
    sta K_END_L
    lda #>endAddr
    sta K_END_H
    lda #K_FTYPE_BIN
    sta K_FTYPE
    jsr KRN_TAPE_SAVE
}

// Load from virtual tape into its original saved address (C=1 on error)
.macro TapeLoadAuto() {
    stz K_FLAGS
    jsr KRN_TAPE_LOAD
}

// Load from virtual tape into a specific target address (C=1 on error)
.macro TapeLoadAt(destAddr) {
    lda #<destAddr
    sta K_START_L
    lda #>destAddr
    sta K_START_H
    lda #K_FLG_OVERRIDE
    sta K_FLAGS
    jsr KRN_TAPE_LOAD
}
