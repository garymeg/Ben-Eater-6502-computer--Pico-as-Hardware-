"""
Minimal two-pass W65C02S assembler for building be6502 ROMs.
Supports standard 6502 + W65C02S instructions, labels, local/global symbols,
expressions (+, -, <, >), .org, .byte, .word, .ascii, .asciiz, .res.
"""

import re
import sys

# Opcode table: (MNEMONIC, MODE) -> opcode
# Modes: imp, acc, imm, zp, zpx, zpy, abs, abx, aby, ind, izx, izy, izp, iax, rel
OPCODES = {
    ("ADC", "imm"): 0x69, ("ADC", "zp"): 0x65, ("ADC", "zpx"): 0x75,
    ("ADC", "abs"): 0x6D, ("ADC", "abx"): 0x7D, ("ADC", "aby"): 0x79,
    ("ADC", "izx"): 0x61, ("ADC", "izy"): 0x71, ("ADC", "izp"): 0x72,

    ("AND", "imm"): 0x29, ("AND", "zp"): 0x25, ("AND", "zpx"): 0x35,
    ("AND", "abs"): 0x2D, ("AND", "abx"): 0x3D, ("AND", "aby"): 0x39,
    ("AND", "izx"): 0x21, ("AND", "izy"): 0x31, ("AND", "izp"): 0x32,

    ("ASL", "acc"): 0x0A, ("ASL", "imp"): 0x0A, ("ASL", "zp"): 0x06,
    ("ASL", "zpx"): 0x16, ("ASL", "abs"): 0x0E, ("ASL", "abx"): 0x1E,

    ("BCC", "rel"): 0x90, ("BCS", "rel"): 0xB0, ("BEQ", "rel"): 0xF0,
    ("BMI", "rel"): 0x30, ("BNE", "rel"): 0xD0, ("BPL", "rel"): 0x10,
    ("BRA", "rel"): 0x80, ("BVC", "rel"): 0x50, ("BVS", "rel"): 0x70,

    ("BIT", "imm"): 0x89, ("BIT", "zp"): 0x24, ("BIT", "zpx"): 0x34,
    ("BIT", "abs"): 0x2C, ("BIT", "abx"): 0x3C,

    ("BRK", "imp"): 0x00, ("CLC", "imp"): 0x18, ("CLD", "imp"): 0xD8,
    ("CLI", "imp"): 0x58, ("CLV", "imp"): 0xB8,

    ("CMP", "imm"): 0xC9, ("CMP", "zp"): 0xC5, ("CMP", "zpx"): 0xD5,
    ("CMP", "abs"): 0xCD, ("CMP", "abx"): 0xDD, ("CMP", "aby"): 0xD9,
    ("CMP", "izx"): 0xC1, ("CMP", "izy"): 0xD1, ("CMP", "izp"): 0xD2,

    ("CPX", "imm"): 0xE0, ("CPX", "zp"): 0xE4, ("CPX", "abs"): 0xEC,
    ("CPY", "imm"): 0xC0, ("CPY", "zp"): 0xC4, ("CPY", "abs"): 0xCC,

    ("DEC", "acc"): 0x3A, ("DEC", "imp"): 0x3A, ("DEA", "imp"): 0x3A,
    ("DEC", "zp"): 0xC6, ("DEC", "zpx"): 0xD6, ("DEC", "abs"): 0xCE, ("DEC", "abx"): 0xDE,
    ("DEX", "imp"): 0xCA, ("DEY", "imp"): 0x88,

    ("EOR", "imm"): 0x49, ("EOR", "zp"): 0x45, ("EOR", "zpx"): 0x55,
    ("EOR", "abs"): 0x4D, ("EOR", "abx"): 0x5D, ("EOR", "aby"): 0x59,
    ("EOR", "izx"): 0x41, ("EOR", "izy"): 0x51, ("EOR", "izp"): 0x52,

    ("INC", "acc"): 0x1A, ("INC", "imp"): 0x1A, ("INA", "imp"): 0x1A,
    ("INC", "zp"): 0xE6, ("INC", "zpx"): 0xF6, ("INC", "abs"): 0xEE, ("INC", "abx"): 0xFE,
    ("INX", "imp"): 0xE8, ("INY", "imp"): 0xC8,

    ("JMP", "abs"): 0x4C, ("JMP", "ind"): 0x6C, ("JMP", "iax"): 0x7C,
    ("JSR", "abs"): 0x20,

    ("LDA", "imm"): 0xA9, ("LDA", "zp"): 0xA5, ("LDA", "zpx"): 0xB5,
    ("LDA", "abs"): 0xAD, ("LDA", "abx"): 0xBD, ("LDA", "aby"): 0xB9,
    ("LDA", "izx"): 0xA1, ("LDA", "izy"): 0xB1, ("LDA", "izp"): 0xB2,

    ("LDX", "imm"): 0xA2, ("LDX", "zp"): 0xA6, ("LDX", "zpy"): 0xB6,
    ("LDX", "abs"): 0xAE, ("LDX", "aby"): 0xBE,

    ("LDY", "imm"): 0xA0, ("LDY", "zp"): 0xA4, ("LDY", "zpx"): 0xB4,
    ("LDY", "abs"): 0xAC, ("LDY", "abx"): 0xBC,

    ("LSR", "acc"): 0x4A, ("LSR", "imp"): 0x4A, ("LSR", "zp"): 0x46,
    ("LSR", "zpx"): 0x56, ("LSR", "abs"): 0x4E, ("LSR", "abx"): 0x5E,

    ("NOP", "imp"): 0xEA,

    ("ORA", "imm"): 0x09, ("ORA", "zp"): 0x05, ("ORA", "zpx"): 0x15,
    ("ORA", "abs"): 0x0D, ("ORA", "abx"): 0x1D, ("ORA", "aby"): 0x19,
    ("ORA", "izx"): 0x01, ("ORA", "izy"): 0x11, ("ORA", "izp"): 0x12,

    ("PHA", "imp"): 0x48, ("PHP", "imp"): 0x08, ("PHX", "imp"): 0xDA, ("PHY", "imp"): 0x5A,
    ("PLA", "imp"): 0x68, ("PLP", "imp"): 0x28, ("PLX", "imp"): 0xFA, ("PLY", "imp"): 0x7A,

    ("ROL", "acc"): 0x2A, ("ROL", "imp"): 0x2A, ("ROL", "zp"): 0x26,
    ("ROL", "zpx"): 0x36, ("ROL", "abs"): 0x2E, ("ROL", "abx"): 0x3E,

    ("ROR", "acc"): 0x6A, ("ROR", "imp"): 0x6A, ("ROR", "zp"): 0x66,
    ("ROR", "zpx"): 0x76, ("ROR", "abs"): 0x6E, ("ROR", "abx"): 0x7E,

    ("RTI", "imp"): 0x40, ("RTS", "imp"): 0x60,

    ("SBC", "imm"): 0xE9, ("SBC", "zp"): 0xE5, ("SBC", "zpx"): 0xF5,
    ("SBC", "abs"): 0xED, ("SBC", "abx"): 0xFD, ("SBC", "aby"): 0xF9,
    ("SBC", "izx"): 0xE1, ("SBC", "izy"): 0xF1, ("SBC", "izp"): 0xF2,

    ("SEC", "imp"): 0x38, ("SED", "imp"): 0xF8, ("SEI", "imp"): 0x78,

    ("STA", "zp"): 0x85, ("STA", "zpx"): 0x95, ("STA", "abs"): 0x8D,
    ("STA", "abx"): 0x9D, ("STA", "aby"): 0x99, ("STA", "izx"): 0x81,
    ("STA", "izy"): 0x91, ("STA", "izp"): 0x92,

    ("STP", "imp"): 0xDB,

    ("STX", "zp"): 0x86, ("STX", "zpy"): 0x96, ("STX", "abs"): 0x8E,
    ("STY", "zp"): 0x84, ("STY", "zpx"): 0x94, ("STY", "abs"): 0x8C,

    ("STZ", "zp"): 0x64, ("STZ", "zpx"): 0x74, ("STZ", "abs"): 0x9C, ("STZ", "abx"): 0x9E,

    ("TAX", "imp"): 0xAA, ("TAY", "imp"): 0xA8, ("TSX", "imp"): 0xBA,
    ("TXA", "imp"): 0x8A, ("TXS", "imp"): 0x9A, ("TYA", "imp"): 0x98,

    ("TRB", "zp"): 0x14, ("TRB", "abs"): 0x1C,
    ("TSB", "zp"): 0x04, ("TSB", "abs"): 0x0C,
    ("WAI", "imp"): 0xCB,
}

# W65C02S Rockwell bit manipulation & branch-on-bit instructions
for _bit in range(8):
    OPCODES[(f"RMB{_bit}", "zp")] = (_bit << 4) | 0x07
    OPCODES[(f"SMB{_bit}", "zp")] = (_bit << 4) | 0x87
    OPCODES[(f"BBR{_bit}", "zpr")] = (_bit << 4) | 0x0F
    OPCODES[(f"BBS{_bit}", "zpr")] = (_bit << 4) | 0x8F

BRANCHES = {"BCC", "BCS", "BEQ", "BMI", "BNE", "BPL", "BRA", "BVC", "BVS"}
BIT_BRANCHES = {f"BBR{b}" for b in range(8)} | {f"BBS{b}" for b in range(8)}


def strip_comment(line):
    in_str = False
    quote_ch = None
    for i, ch in enumerate(line):
        if in_str:
            if ch == quote_ch:
                in_str = False
        else:
            if ch in ('"', "'"):
                in_str = True
                quote_ch = ch
            elif ch == ';':
                return line[:i]
    return line


def split_csv(text):
    items = []
    cur = []
    in_str = False
    quote_ch = None
    for ch in text:
        if in_str:
            cur.append(ch)
            if ch == quote_ch:
                in_str = False
        else:
            if ch in ('"', "'"):
                in_str = True
                quote_ch = ch
                cur.append(ch)
            elif ch == ',':
                items.append("".join(cur).strip())
                cur = []
            else:
                cur.append(ch)
    if cur or text.endswith(","):
        items.append("".join(cur).strip())
    return items


class Assembler:
    def __init__(self, base_addr=0x8000, size=0x8000, fill=0x00):
        self.base_addr = base_addr
        self.size = size
        self.rom = bytearray([fill] * size)
        self.symbols = {}
        self.pc = base_addr

    def eval_expr(self, expr, allow_undef=False):
        expr = expr.strip()
        if not expr:
            raise ValueError("Empty expression")

        # Handle <lo and >hi prefix
        if expr.startswith("<"):
            val, ok = self.eval_expr(expr[1:], allow_undef)
            return (val & 0xFF, ok)
        if expr.startswith(">"):
            val, ok = self.eval_expr(expr[1:], allow_undef)
            return ((val >> 8) & 0xFF, ok)

        # Tokenize +, -, *, |, &, ^, ~, (, )
        # Replace $hex, %bin, 'c' literals, unary '*' (current PC), and symbol names
        tokens = re.findall(r"\$[0-9A-Fa-f]+|%[01]+|'[^']'|[A-Za-z_][A-Za-z0-9_]*|[0-9]+|[+\-*|&^~()]", expr)
        if not tokens:
            raise ValueError(f"Bad expression: {expr}")

        py_parts = []
        all_defined = True
        prev_op = True
        for tok in tokens:
            if tok == "*" and prev_op:
                py_parts.append(str(self.pc))
                prev_op = False
            elif tok.startswith("$"):
                py_parts.append(str(int(tok[1:], 16)))
                prev_op = False
            elif tok.startswith("%"):
                py_parts.append(str(int(tok[1:], 2)))
                prev_op = False
            elif len(tok) == 3 and tok.startswith("'") and tok.endswith("'"):
                py_parts.append(str(ord(tok[1])))
                prev_op = False
            elif tok[0].isdigit():
                py_parts.append(tok)
                prev_op = False
            elif tok in "+-*|&^~()":
                py_parts.append(tok)
                prev_op = (tok != ")")
            else:
                if tok in self.symbols:
                    py_parts.append(str(self.symbols[tok]))
                elif allow_undef:
                    all_defined = False
                    py_parts.append("0")
                else:
                    raise ValueError(f"Undefined symbol: {tok}")
                prev_op = False

        val = eval("".join(py_parts), {"__builtins__": None}, {})
        return (val & 0xFFFF, all_defined)

    def parse_operand(self, mnem, op_str, pass_num):
        op_str = op_str.strip()
        allow_undef = (pass_num == 1)

        if not op_str:
            return ("imp", 0)
        if op_str.upper() == "A" and (mnem, "acc") in OPCODES:
            return ("acc", 0)
        if mnem in BRANCHES:
            val, ok = self.eval_expr(op_str, allow_undef)
            return ("rel", val)
        if mnem in BIT_BRANCHES:
            parts = split_csv(op_str)
            if len(parts) != 2:
                raise ValueError(f"Expected zp,target for {mnem}: {op_str}")
            zp_val, _ = self.eval_expr(parts[0], allow_undef)
            tgt_val, _ = self.eval_expr(parts[1], allow_undef)
            return ("zpr", (zp_val & 0xFF, tgt_val))
        if op_str.startswith("#"):
            val, _ = self.eval_expr(op_str[1:], allow_undef)
            return ("imm", val & 0xFF)

        # Indirect modes: (expr,X), (expr),Y, (expr)
        m = re.match(r"^\((.+),\s*[Xx]\)$", op_str)
        if m:
            val, ok = self.eval_expr(m.group(1), allow_undef)
            if mnem == "JMP":
                return ("iax", val)
            return ("izx", val & 0xFF)

        m = re.match(r"^\((.+)\),\s*[Yy]$", op_str)
        if m:
            val, _ = self.eval_expr(m.group(1), allow_undef)
            return ("izy", val & 0xFF)

        m = re.match(r"^\((.+)\)$", op_str)
        if m:
            val, _ = self.eval_expr(m.group(1), allow_undef)
            if (mnem, "ind") in OPCODES:
                return ("ind", val)
            return ("izp", val & 0xFF)

        # Indexed modes: expr,X or expr,Y
        m = re.match(r"^(.+),\s*([XxYy])$", op_str)
        if m:
            idx = m.group(2).upper()
            val, ok = self.eval_expr(m.group(1), allow_undef)
            zp_mode = "zp" + idx.lower()
            ab_mode = "ab" + idx.lower()
            if ok and val <= 0xFF and (mnem, zp_mode) in OPCODES:
                return (zp_mode, val)
            return (ab_mode, val)

        # Plain expr: zp or abs
        val, ok = self.eval_expr(op_str, allow_undef)
        if ok and val <= 0xFF and (mnem, "zp") in OPCODES:
            return ("zp", val)
        return ("abs", val)

    def emit(self, byte_val):
        offset = self.pc - self.base_addr
        if 0 <= offset < self.size:
            self.rom[offset] = byte_val & 0xFF
        self.pc = (self.pc + 1) & 0xFFFF

    def assemble(self, source):
        lines = source.splitlines()
        # Run sizing passes until all symbols & label PCs converge (eliminates
        # forward-ZP phase errors across multi-file builds), then emit final bytes.
        max_sizing_passes = 4
        for sizing_pass in range(1, max_sizing_passes + 1):
            prev_symbols = dict(self.symbols)
            self._run_pass(lines, pass_num=1, check_phase=False)
            if sizing_pass > 1 and self.symbols == prev_symbols:
                break
        self._run_pass(lines, pass_num=2, check_phase=True)
        return self.rom

    def _run_pass(self, lines, pass_num, check_phase=False):
        self.pc = self.base_addr
        for lineno, raw_line in enumerate(lines, 1):
            line = strip_comment(raw_line).strip()
            if not line:
                continue

            # Equate: NAME = expr
            if "=" in line and not line.startswith("."):
                lhs, rhs = line.split("=", 1)
                name = lhs.strip()
                if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", name):
                    val, ok = self.eval_expr(rhs, allow_undef=(pass_num == 1))
                    if ok or name not in self.symbols:
                        self.symbols[name] = val
                    continue

            # Label(s): label: ...
            while True:
                m = re.match(r"^([A-Za-z_][A-Za-z0-9_]*):\s*(.*)$", line)
                if not m:
                    break
                lbl = m.group(1)
                if check_phase and lbl in self.symbols and self.symbols[lbl] != self.pc:
                    raise ValueError(
                        f"Line {lineno}: Phase error on label '{lbl}' "
                        f"(sizing=${self.symbols[lbl]:04X}, emit=${self.pc:04X})"
                    )
                self.symbols[lbl] = self.pc
                line = m.group(2).strip()
                if not line:
                    break
            if not line:
                continue

            # Directives
            if line.startswith("."):
                parts = line.split(None, 1)
                d = parts[0].lower()
                arg = parts[1].strip() if len(parts) > 1 else ""
                if d == ".org":
                    self.pc, _ = self.eval_expr(arg, allow_undef=False)
                elif d in (".byte", ".db"):
                    for item in split_csv(arg):
                        if (item.startswith('"') and item.endswith('"')) or (item.startswith("'") and item.endswith("'") and len(item) != 3):
                            s = item[1:-1].encode("latin1").decode("unicode_escape")
                            for ch in s:
                                if pass_num == 2:
                                    self.emit(ord(ch))
                                else:
                                    self.pc += 1
                        else:
                            v, _ = self.eval_expr(item, allow_undef=(pass_num == 1))
                            if pass_num == 2:
                                self.emit(v & 0xFF)
                            else:
                                self.pc += 1
                elif d in (".word", ".dw"):
                    for item in split_csv(arg):
                        v, _ = self.eval_expr(item, allow_undef=(pass_num == 1))
                        if pass_num == 2:
                            self.emit(v & 0xFF)
                            self.emit((v >> 8) & 0xFF)
                        else:
                            self.pc += 2
                elif d in (".ascii", ".asciiz"):
                    s = arg.strip()
                    if (s.startswith('"') and s.endswith('"')) or (s.startswith("'") and s.endswith("'")):
                        s = s[1:-1].encode("latin1").decode("unicode_escape")
                    for ch in s:
                        if pass_num == 2:
                            self.emit(ord(ch))
                        else:
                            self.pc += 1
                    if d == ".asciiz":
                        if pass_num == 2:
                            self.emit(0)
                        else:
                            self.pc += 1
                elif d == ".res":
                    n, _ = self.eval_expr(arg, allow_undef=False)
                    if pass_num == 2:
                        for _ in range(n):
                            self.emit(0)
                    else:
                        self.pc += n
                else:
                    raise ValueError(f"Line {lineno}: Unknown directive {d}")
                continue

            # Instruction
            parts = line.split(None, 1)
            mnem = parts[0].upper()
            op_str = parts[1].strip() if len(parts) > 1 else ""
            try:
                mode, val = self.parse_operand(mnem, op_str, pass_num)
            except Exception as e:
                raise ValueError(f"Line {lineno} ({raw_line.strip()}): {e}")

            if (mnem, mode) not in OPCODES:
                raise ValueError(f"Line {lineno}: Invalid opcode/mode {mnem} {mode} ({raw_line.strip()})")

            opcode = OPCODES[(mnem, mode)]
            if mode in ("imp", "acc"):
                size = 1
            elif mode in ("imm", "zp", "zpx", "zpy", "izx", "izy", "izp", "rel"):
                size = 2
            else:
                size = 3

            if pass_num == 2:
                self.emit(opcode)
                if size == 2:
                    if mode == "rel":
                        rel = val - self.pc - 1
                        if rel < -128 or rel > 127:
                            raise ValueError(f"Line {lineno}: Branch out of range ({rel})")
                        self.emit(rel & 0xFF)
                    else:
                        self.emit(val & 0xFF)
                elif size == 3:
                    if mode == "zpr":
                        zp_val, tgt_val = val
                        self.emit(zp_val & 0xFF)
                        rel = tgt_val - self.pc - 1
                        if rel < -128 or rel > 127:
                            raise ValueError(f"Line {lineno}: Branch out of range ({rel})")
                        self.emit(rel & 0xFF)
                    else:
                        self.emit(val & 0xFF)
                        self.emit((val >> 8) & 0xFF)
            else:
                self.pc = (self.pc + size) & 0xFFFF
