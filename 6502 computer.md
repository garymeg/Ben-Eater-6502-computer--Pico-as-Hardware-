I want to build my own 6502 based computer emulator

Building your own 6502 computer emulator is a brilliant project—especially since the 6502 is famously clean and small, with only 56 legal instructions and a handful of registers. Plus, there's nothing quite like watching a tiny virtual machine boot up and execute code you wrote yourself.

Since you're designing the whole "computer" around it (not just a bare CPU), breaking it down into modular, testable layers makes the build much smoother.

1. Choose Your Stack
Since you don't need cycle-accurate C64 demo timing on day one, Python is a great fit for prototyping the CPU logic and building a live register/memory debugger (with pygame for video output, or rich/textual for a crisp terminal monitor). If you later want blazing speed or to run it on a microcontroller, porting a working 6502 loop to C/C++ is straightforward once your logic is proven.

2. Core Architecture (The Minimum Viable Computer)
Start with a dead-simple memory map so you can get a Hello World running before worrying about complex video chips:

RAM ($0000–$7FFF): 32 KB array of bytes (bytearray(0x10000) is easiest for the full 64 KB address space).

Memory-Mapped I/O ($8000–$80FF): Writing a byte to $8000 could print an ASCII character to the console, and reading $8001 could check a keyboard buffer.

ROM ($C000–$FFFF): 16 KB space for your OS/monitor or test program, with the reset vector at $FFFC–$FFFD.

3. Build Order (Test as You Go)
The Registers & Bus: Create a CPU class with A, X, Y, SP (stack pointer), PC (program counter), and P (status flags: N V - B D I Z C). Add read(addr) and write(addr, val) methods to route memory access.

The Fetch-Decode-Execute Loop: Read the opcode at PC, increment PC, look up the instruction and addressing mode in a dictionary/lookup table (much cleaner and easier to maintain than a giant if/elif chain), and execute it.

Start with a Core Subset: Don't implement all 151 official opcodes at once. Start with just LDA, LDX, LDY, STA, ADC, SBC, INX, INY, BNE, BEQ, JMP, JSR, RTS, and BRK across Immediate, Zero Page, and Absolute addressing modes. That's enough to run real loops and print text.

Validate with Klaus Dormann's 6502 Functional Test: Once you add the rest of the official opcodes, run Klaus Dormann's classic functional test ROM. If your emulator loops at the "success" trap address, your 6502 core is rock-solid.

Add Peripherals: Hook up a virtual display (like a simple memory-mapped character grid or a 256×240 framebuffer in Pygame) and a timer/keyboard interrupt (IRQ/NMI).

A Quick Decision Before We Dive Into Code
How do you want to kick this off?

I want to emulate the 'ben eater' diy computer as i cant afford the kit to build it with import duty on top of full kit price.

Import duty and VAT on US kits to the UK makes it painfully expensive—emulating it is a brilliant way to follow along with Ben's entire video series for free, and you get the bonus of being able to single-step through his code with a live view of the buses and registers.

Because Ben Eater's 6502 computer is wonderfully minimal (just a CPU, RAM, ROM, a VIA chip, and an LCD), it maps cleanly into a Python emulator.

1. The Ben Eater Memory Map
In your emulator's bus (read(addr) / write(addr, val)), you'll route addresses to match Ben's exact 74HC00 address decoding:   
TRobertson

Address Range	Size	Hardware Component	Notes
$0000 – $3FFF	16 KB	62256 RAM	Zero page ($0000–$00FF), stack ($0100–$01FF), and general RAM.
$4000 – $5FFF	8 KB	Unmapped / Reserved	Open bus (Ben leaves this gap for future expansion).
$6000 – $7FFF	8 KB	65C22 VIA	Repeats/mirrors every 16 bytes (addr & 0x600F). Ben uses $6000–$6003 (PORTB, PORTA, DDRB, DDRA).
$8000 – $FFFF	32 KB	28C256 EEPROM (ROM)	Read-only. Reset vector is at $FFFC–$FFFD.
2. The Peripherals You Need to Emulate
To run Ben's actual binary ROMs unmodified, you only need to simulate two pieces of hardware behind $6000–$6003:

65C22 VIA (Versatile Interface Adapter): At its simplest, just store four 8-bit registers:

$6000 (PORTB): Connected to the LCD's 8 data pins (D0–D7).

$6001 (PORTA): Bits 7, 6, and 5 are wired to the LCD's E (Enable), RW (Read/Write), and RS (Register Select) pins.

$6002 (DDRB) & $6003 (DDRA): Data Direction Registers (input vs. output).

HD44780 16×2 LCD Display: Whenever Ben's code writes to PORTA and toggles the E pin (bit 7) from 0 to 1 (or 1 to 0), your emulator checks RS and RW:

RS=0, RW=0: Execute an LCD command (like 0x01 clear screen, 0x38 8-bit mode, 0x0C display on).

RS=1, RW=0: Write the byte currently sitting on PORTB as an ASCII character to a 2×16 text buffer.

RS=0, RW=1: Return 0x00 (not busy) when Ben's code polls the LCD busy flag.

(Note: Ben uses a W65C02S, not the original NMOS 6502. Most of his early videos only use classic 6502 opcodes, so starting with a standard 6502 core is fine—just add PHX, PHY, PLX, PLY, BRA, and STZ if you run his later ROMs.)

3. Follow Along with Your Own Toolchain
You can follow his exact video workflow on your PC:

Write or copy Ben's assembly code (or use vasm / KickAssembler / ca65).

Assemble it into a raw 32 KB .bin file padded with 0xEA (NOP), placing the reset vector at offset $7FFC (which maps to $FFFC).

Load that .bin straight into your emulator's $8000–$FFFF ROM array.

Would you like me to write a complete, runnable Python starter script that implements the Ben Eater memory map, a minimal 65C02 core, the 65C22 VIA, and a 16×2 LCD right in your terminal (or Pygame)?

Before we develope it i have a pico zero ( mini raspberry pivo) with a vga connector board,

im planning on using his uart final build.

would it be possible to build it in circuit python using this vga as a terminal screen and circuitpythons hid to read a keyboard?

Yes, you can build that, and it's actually a really neat idea—with one important hardware caveat about the USB keyboard.

Here is how each piece fits together on a Pico Zero + VGA board running CircuitPython:

1. The VGA Output (picodvi / displayio)
CircuitPython has built-in support for driving VGA/DVI signals directly from the RP2040/RP2350's PIO pins (depending on your exact board—assuming it's a standard resistor-ladder VGA board).

You can use displayio combined with terminalio to turn the VGA monitor into a crisp text terminal (e.g., 80×30 or 40×30 characters).

Your emulated 6551 ACIA (UART) chip simply sends any written byte straight to terminalio so it prints on the VGA screen.

2. The USB Keyboard Caveat (Device vs. Host)
Here is the catch with CircuitPython's standard usb_hid:

usb_hid is for emulating a keyboard (making the Pico look like a keyboard when plugged into a PC), not for reading a USB keyboard plugged into the Pico.

To read a physical USB keyboard plugged straight into the Pico, CircuitPython has to act as a USB Host (usb.core / adafruit_usb_host_descriptors).

The snag: The Pico Zero only has one USB port. If you plug a USB keyboard into it, you lose your live CIRCUITPY drive and serial console while the keyboard is attached (though you can still do it if you use a USB-C OTG adapter and supply external power, or a Pico with a second PIO-USB port).

The easier alternatives:

Serial over USB (Recommended for dev): Plug the Pico Zero into your PC as normal, use the VGA monitor as the 6502's screen, and type into the Pico's USB serial console (e.g., Thonny, PuTTY, or VS Code) to send keystrokes to the emulated UART.

PS/2 Keyboard: If you have an old PS/2 keyboard (or a cheap PS/2 breakout), you can read it with just 2 GPIO pins (Data and Clock) and keep your USB port free for CIRCUITPY and power.

I2C/UART Keyboard: A tiny card-sized I2C keyboard (like a CardKB) wires up in 4 pins and keeps USB completely free.

3. Speed & Performance in CircuitPython
Running a 6502 emulator in pure CircuitPython is completely doable for Ben Eater's UART / Wozmon / MS BASIC builds:

On an RP2040/RP2350, a well-written Python 6502 loop (using a flat bytearray for RAM/ROM and direct table lookups instead of heavy object creation inside the loop) will typically run around 20 kHz to 80 kHz equivalent.

For typing commands into Wozmon, running BASIC programs, and interacting with Ben's UART serial interface, that's plenty responsive—it'll actually feel a lot like using a vintage terminal!

4. Mapping Ben's UART Build (6551 ACIA)
In Ben Eater's final UART build, he adds a W65C51N ACIA at $5000–$5003:

$5000 (Data): Reading grabs a character from your keyboard buffer; writing prints a character to your VGA terminal.

$5001 (Status): Return bit 4 set (0x10, Transmit Data Register Empty) so the 6502 knows it's always ready to send, and set bit 3 (0x08, Receive Data Register Full) whenever your keyboard buffer has a key waiting.

$5002 (Command) & $5003 (Control): Just store whatever byte the 6502 writes to them.

How are you thinking of handling the keyboard input? We can set it up to read from the USB Serial Console first (super easy to test), and leave the input function modular so you can swap in a USB-Host, PS/2, or I2C keyboard later.

Want me to build the CircuitPython 6502 + 6551 UART starter?

Yes
Im thinking, if we build this totally modular, can we build it to tye in to each of his videos? also if at the end, instead of vga why not just use putty for bidirectional coms?

Yes—using PuTTY is actually a much better idea than the VGA board, and it’s far closer to how Ben’s real final build works (he plugs a USB-to-serial cable into the 6551 ACIA and talks to it through a terminal emulator on his PC).

Even better: in CircuitPython, you can enable a second USB serial port (usb_cdc.data) in boot.py. That gives you:

COM Port 1 (usb_cdc.console): Your normal CircuitPython REPL, debug output, and live 6502 register/bus monitor.

COM Port 2 (usb_cdc.data): Connected straight to PuTTY, acting as the physical RX/TX pins of Ben's emulated 6551 ACIA. You can type into Wozmon or Microsoft BASIC in PuTTY while watching the 6502 debug trace on the other window.

(And you can always skip the VGA overhead on the Pico, which frees up a ton of RAM and CPU cycles so the 6502 emulator runs faster.)

How to Make It Modular (Tied to Ben's Videos)
Think of bus.py as your virtual breadboard and each .py file on the CIRCUITPY drive as an IC you plug into it. Every peripheral module just implements two simple methods: read(addr) and write(addr, val).

Here is how the file structure maps directly to Ben Eater's 6502 series:

File / Module	Hardware Chip	Ben Eater Video Milestone
cpu.py	W65C02S	Part 1–2: Bare CPU reading EA (NOP) off the data bus & running from ROM.
rom.py	28C256 EEPROM ($8000–$FFFF)	Part 2–3: Loading your assembled .bin files and the reset vector at $FFFC.
ram.py	62256 RAM ($0000–$3FFF)	Part 4–5: Adding RAM for variables, the stack ($0100), and JSR/RTS subroutines.
via.py	65C22 VIA ($6000–$7FFF)	Part 3 & 6: PORTA/PORTB and DDRA/DDRB for blinking LEDs (printed as binary in the console).
lcd.py	HD44780 16×2 LCD	Part 4–5: Plugged onto the VIA's pins. Renders a 2×16 text box right in your REPL console when Hello, world! runs.
acia.py	W65C51N UART ($5000–$5003)	Final Videos: Plugs directly into usb_cdc.data for bidirectional PuTTY comms (Wozmon & MS BASIC).
bus.py	74HC00 Glue Logic	Routes addresses to whichever chips you currently have "plugged in."
code.py	The Breadboard & Clock	Lets you enable/disable chips, load a ROM, and single-step or run at full speed.
Why This Works So Well on a Pico
In code.py, you effectively have a "video stage" switch. When you're watching the early videos, you only attach rom and via. When you get to the LCD video, you attach lcd to via. When you reach the end, you attach acia and open PuTTY. Your 6502 CPU core never has to change.

Would you like to start with Stage 1 (boot.py + bus.py + rom.py + cpu.py) so you can get a clean, working 65C02 stepping through NOPs and simple loops on your Pico first?

Im now thinking, the pico can jave lines gpio 2 - 10 as data bus 0 - 7 for leds, lcd display data lines then other gpio for lcd en rw cmd lines this way before we get to using uart ic we can still follow along exactly

That’s actually a brilliant hybrid approach—you get the real hardware feel of Ben Eater’s blinking LEDs and physical 16×2 LCD on a breadboard, while the Pico handles the 65C02 CPU, RAM, ROM, and address decoding inside CircuitPython.

1. Pin Mapping (Pico Zero → Breadboard)
Using GP2 through GP9 (that’s 8 pins—GP2–GP10 would be 9 pins) keeps your data bus neat and contiguous:

Pico Zero Pins	Virtual 65C22 VIA Pin	Breadboard Connection
GP2 – GP9	PORTB (PB0–PB7)	8 LEDs (with resistors) and LCD D0–D7
GP10	PORTA Bit 7 (PA7)	LCD E (Enable)
GP11	PORTA Bit 6 (PA6)	LCD RW (Read/Write)
GP12	PORTA Bit 5 (PA5)	LCD RS (Register Select)
2. Two Important Hardware Safety Checks
⚠️ WARNING: 3.3V Logic vs. 5V LCDs
Standard HD44780 16×2 LCDs are 5V devices, while the Raspberry Pi Pico's GPIOs are strictly 3.3V and not 5V-tolerant.

Output (RW = 0, writing to LCD): Usually fine if the LCD is powered from 5V (VBUS), as 3.3V is typically above the LCD's logic-high threshold.

Input (RW = 1, reading the busy flag): The LCD will output 5V back onto D0–D7, which can permanently damage your Pico's GPIOs.

Safe fix: Either use a 3.3V LCD, use a bidirectional level shifter, or tie the LCD's RW pin straight to GND on the breadboard and let your via.py / lcd.py module fake the "not busy" flag (0x00) in software whenever Ben's code polls it.

Also, for the 8 LEDs on GP2–GP9, use 330 Ω–1 kΩ current-limiting resistors in series so they don't draw too much current from the Pico pins or drag the voltage down while the LCD is reading them.

3. How This Fits Into Our Modular Build
Because we’re designing via.py as a clean drop-in module:

In software-only mode: via.py prints PORTB as binary LEDs and renders the LCD in your terminal.

In hardware-hybrid mode: via.py drives GP2–GP9 and GP10–GP12 directly using digitalio whenever Ben's 6502 code writes to $6000 (PORTB) or $6001 (PORTA). You literally watch the real LEDs blink on your desk as the emulated CPU executes STA $6000!

Thinking about his videos, stage 1, blinky lights, they are on the address bus not data and data is tied to nop ($ea)

Good catch—you're spot on! In Part 1 of Ben Eater's 6502 video series, he wires LEDs to the address bus (A0–A15) and hardwires the data bus (D0–D7) to 11101010 ($EA, which is the NOP instruction). Every time the clock ticks, the 6502 reads NOP, does nothing, and increments the Program Counter (PC)—so the address bus counts up in binary (0000, 0001, 0002...).

Since you want to drive real LEDs on your Pico Zero, you have an easy way to match that exact Stage 1 experience without needing 24 GPIO pins:

1. Reusing GP2–GP9 for Stage 1 vs. Later Stages
Just like you move jumper wires on a breadboard between Ben's videos, your modular code.py can have a simple switch that routes whichever bus you're looking at to your 8 physical LEDs (GP2–GP9):

Stage 1 (Video 1 — NOP Sled): GP2–GP9 output the lower 8 bits of the Address Bus (A0–A7), while the virtual data bus returns $EA (NOP). You'll watch your 8 LEDs count up in binary at whatever clock speed you set (e.g., 1 Hz, 4 Hz, or single-step via a button).

Stage 2–3 (Videos 2–3 — ROM & VIA): Move those exact same LEDs conceptually to PORTB ($6000) of the 65C22 VIA, and the 6502 starts driving them from your code (STA $6000).

Stage 4+ (LCD): Keep GP2–GP9 as PORTB (D0–D7 on the LCD) and use GP10–GP12 for E, RW, and RS.

2. Why This Works So Well
In Stage 1, you can also print the full 16-bit address bus (A0–A15) and the hardcoded $EA data bus in your CircuitPython serial console (just like Ben's Arduino Mega monitor in the video!). That way:

The breadboard LEDs show A0–A7 ticking up in binary.

The serial console shows the full A15..A0  D7..D0  r  $XXXX  EA trace—including the reset sequence reading $FFFC–$FFFD (which returns $EAEA, so the CPU jumps to $EAEA and starts counting up from there!).

Ready for me to write the Stage 1 CircuitPython files (cpu.py, bus.py, rom.py, and code.py) with GP2–GP9 wired as the A0–A7 address bus LEDs and the data bus tied to $EA?

