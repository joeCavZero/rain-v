"""Desmontador mínimo RV32I + MUL/MULH/MULHSU/MULHU (o que o decoder do RAIN-V aceita).

Usado para obter o texto das instruções a partir das palavras da ROM
gravadas no traço — o texto exibido nunca é digitado à mão. Formato igual
ao de ``docs/videos/reference-traces.md``: ``addi x1, x0, 1``; desvios com
alvo absoluto (``beq x0, x0, 0x24``).
"""

from __future__ import annotations

from dataclasses import dataclass


def _sext(value: int, bits: int) -> int:
    sign = 1 << (bits - 1)
    return (value & (sign - 1)) - (value & sign)


@dataclass(frozen=True)
class Instr:
    pc: int
    word: int
    mnemonic: str
    rd: int | None = None
    rs1: int | None = None
    rs2: int | None = None
    imm: int | None = None
    kind: str = "alu"  # alu | load | store | branch | jump | upper | illegal

    @property
    def writes(self) -> int | None:
        """Registrador escrito (None para x0, stores e desvios)."""
        return self.rd if self.rd else None

    @property
    def reads(self) -> tuple[int, ...]:
        return tuple(r for r in (self.rs1, self.rs2) if r is not None)

    def _ops(self) -> list[str]:
        x = lambda r: f"x{r}"
        k = self.kind
        if k == "illegal":
            return [f"0x{self.word:08x}"]
        if k == "branch":
            return [x(self.rs1), x(self.rs2), f"0x{(self.pc + self.imm) & 0xFFFFFFFF:X}"]
        if k == "jump" and self.mnemonic == "jal":
            return [x(self.rd), f"0x{(self.pc + self.imm) & 0xFFFFFFFF:X}"]
        if k in ("load",) or self.mnemonic == "jalr":
            return [x(self.rd), f"{self.imm}({x(self.rs1)})"]
        if k == "store":
            return [x(self.rs2), f"{self.imm}({x(self.rs1)})"]
        if k == "upper":
            return [x(self.rd), f"0x{(self.imm >> 12) & 0xFFFFF:X}"]
        if self.rs2 is not None:
            return [x(self.rd), x(self.rs1), x(self.rs2)]
        return [x(self.rd), x(self.rs1), str(self.imm)]

    def text(self, compact: bool = False) -> str:
        """``addi x1, x0, 1`` ou, compacto, ``addi x1,x0,1``."""
        return f"{self.mnemonic} " + ("," if compact else ", ").join(self._ops())

    def short(self) -> str:
        """Forma curta dos tokens pequenos: ``addi x1`` (mnemônico + destino)."""
        ops = self._ops()
        return f"{self.mnemonic} {ops[0]}"


_OP_IMM = {0: "addi", 2: "slti", 3: "sltiu", 4: "xori", 6: "ori", 7: "andi"}
_OP = {(0, 0): "add", (0, 0x20): "sub", (1, 0): "sll", (2, 0): "slt", (3, 0): "sltu",
       (4, 0): "xor", (5, 0): "srl", (5, 0x20): "sra", (6, 0): "or", (7, 0): "and",
       (0, 1): "mul", (1, 1): "mulh", (2, 1): "mulhsu", (3, 1): "mulhu"}
_BRANCH = {0: "beq", 1: "bne", 4: "blt", 5: "bge", 6: "bltu", 7: "bgeu"}
_LOAD = {0: "lb", 1: "lh", 2: "lw", 4: "lbu", 5: "lhu"}
_STORE = {0: "sb", 1: "sh", 2: "sw"}


def decode(word: int, pc: int = 0) -> Instr:
    op = word & 0x7F
    rd = (word >> 7) & 0x1F
    f3 = (word >> 12) & 7
    rs1 = (word >> 15) & 0x1F
    rs2 = (word >> 20) & 0x1F
    f7 = word >> 25
    imm_i = _sext(word >> 20, 12)
    if op == 0x13:
        if f3 == 1 and f7 == 0:
            return Instr(pc, word, "slli", rd, rs1, None, rs2)
        if f3 == 5 and f7 in (0, 0x20):
            return Instr(pc, word, "srli" if f7 == 0 else "srai", rd, rs1, None, rs2)
        if f3 in _OP_IMM:
            return Instr(pc, word, _OP_IMM[f3], rd, rs1, None, imm_i)
    elif op == 0x33 and (f3, f7) in _OP:
        return Instr(pc, word, _OP[(f3, f7)], rd, rs1, rs2)
    elif op == 0x37:
        return Instr(pc, word, "lui", rd, imm=word & 0xFFFFF000, kind="upper")
    elif op == 0x17:
        return Instr(pc, word, "auipc", rd, imm=word & 0xFFFFF000, kind="upper")
    elif op == 0x6F:
        imm = _sext(((word >> 31) << 20) | (((word >> 12) & 0xFF) << 12)
                    | (((word >> 20) & 1) << 11) | (((word >> 21) & 0x3FF) << 1), 21)
        return Instr(pc, word, "jal", rd, imm=imm, kind="jump")
    elif op == 0x67 and f3 == 0:
        return Instr(pc, word, "jalr", rd, rs1, None, imm_i, kind="jump")
    elif op == 0x63 and f3 in _BRANCH:
        imm = _sext(((word >> 31) << 12) | (((word >> 7) & 1) << 11)
                    | (((word >> 25) & 0x3F) << 5) | (((word >> 8) & 0xF) << 1), 13)
        return Instr(pc, word, _BRANCH[f3], None, rs1, rs2, imm, kind="branch")
    elif op == 0x03 and f3 in _LOAD:
        return Instr(pc, word, _LOAD[f3], rd, rs1, None, imm_i, kind="load")
    elif op == 0x23 and f3 in _STORE:
        imm = _sext(((word >> 25) << 5) | ((word >> 7) & 0x1F), 12)
        return Instr(pc, word, _STORE[f3], None, rs1, rs2, imm, kind="store")
    return Instr(pc, word, "ilegal", kind="illegal")
