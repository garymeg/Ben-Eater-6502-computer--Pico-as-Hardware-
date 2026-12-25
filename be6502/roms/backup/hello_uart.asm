; Sample Ben Eater 6502 (W65C02S) UART ROM for vasm:
;   vasm6502_oldstyle -Fbin -dotdir -wdc02 -o hello_uart.bin hello_uart.asm

ACIA_DATA   = $5000
ACIA_STATUS = $5001
ACIA_CMD    = $5002
ACIA_CTRL   = $5003

  .org $8000

reset:
  ldx #$ff
  txs

  lda #$00
  sta ACIA_STATUS   ; Programmed reset
  lda #$1f
  sta ACIA_CTRL     ; 19200 baud, 8N1
  lda #$0b
  sta ACIA_CMD      ; No parity, no IRQ

  ldx #$00
banner_loop:
  lda msg,x
  beq main_loop
  jsr tx_char
  inx
  bra banner_loop

main_loop:
  lda ACIA_STATUS
  and #$08          ; RDRF (receive data ready)
  beq main_loop
  lda ACIA_DATA
  cmp #$0d          ; Enter / CR?
  beq newline
  jsr tx_char
  bra main_loop

newline:
  lda #$0d
  jsr tx_char
  lda #$0a
  jsr tx_char
  lda #$3e          ; '>'
  jsr tx_char
  lda #$20          ; ' '
  jsr tx_char
  bra main_loop

tx_char:
  pha
tx_wait:
  lda ACIA_STATUS
  and #$10          ; TDRE (transmit buffer empty)
  beq tx_wait
  pla
  sta ACIA_DATA
  rts

msg:
  .byte $0d, $0a, "Ben Eater 6502 (W65C02S) Ready!", $0d, $0a, "> ", $00

  .org $fffa
  .word reset       ; NMI
  .word reset       ; RESET
  .word reset       ; IRQ
