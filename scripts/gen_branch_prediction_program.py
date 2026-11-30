#!/usr/bin/env python3
"""Gera o programa e o resultado de referencia do teste
tests/branch_prediction_integration_tb.v.

Uso (a partir da raiz do repositorio):
    python3 scripts/gen_branch_prediction_program.py

Saidas (versionadas; o teste nao depende de Python para rodar):
    inputs/branch_prediction_program.hex        ROM de instrucoes
    inputs/branch_prediction_expected_trace.hex PCs retirados, em ordem
    inputs/branch_prediction_expected_state.hex x0..x31, M[0x100], M[0x104]

O "golden model" e um simulador ISA sequencial simples (sem pipeline,
sem predicao): o hardware precisa retirar exatamente a mesma sequencia de
PCs e chegar ao mesmo estado arquitetural.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMEM_WORDS = 64
HALT_LABEL = "halt"


# ------------------------------------------------------------ montador
def r_type(f7, rs2, rs1, f3, rd, op):
    return (f7 << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def i_type(imm, rs1, f3, rd, op):
    return ((imm & 0xFFF) << 20) | (rs1 << 15) | (f3 << 12) | (rd << 7) | op


def s_type(imm, rs2, rs1, f3, op):
    imm &= 0xFFF
    return ((imm >> 5) << 25) | (rs2 << 20) | (rs1 << 15) | (f3 << 12) | ((imm & 0x1F) << 7) | op


def b_type(imm, rs2, rs1, f3):
    imm &= 0x1FFF
    return (((imm >> 12) & 1) << 31) | (((imm >> 5) & 0x3F) << 25) | (rs2 << 20) | \
        (rs1 << 15) | (f3 << 12) | (((imm >> 1) & 0xF) << 8) | (((imm >> 11) & 1) << 7) | 0x63


def j_type(imm, rd):
    imm &= 0x1FFFFF
    return (((imm >> 20) & 1) << 31) | (((imm >> 1) & 0x3FF) << 21) | \
        (((imm >> 11) & 1) << 20) | (((imm >> 12) & 0xFF) << 12) | (rd << 7) | 0x6F


BRANCH_F3 = {"beq": 0, "bne": 1, "blt": 4, "bge": 5, "bltu": 6, "bgeu": 7}

# (label | None, mnemonico, operandos..., comentario); "@0xNN" reposiciona o PC
PROGRAM = [
    ("start", "addi", 6, 0, 3,        "x6 = 3 (iteracoes do laco externo)"),
    (None,    "addi", 10, 0, 0x100,   "x10 = base de dados"),
    (None,    "addi", 2, 0, 4,        "x2 = 4 (iteracoes do laco interno)"),
    (None,    "addi", 20, 0, 0,       ""),
    ("outer", "addi", 1, 0, 0,        "0x10 i = 0"),
    (None,    "lw",   28, 10, 0,      "le a soma da iteracao anterior"),
    (None,    "add",  29, 29, 28,     ""),
    (None,    "addi", 0, 0, 0,        "nop"),
    ("inner", "add",  3, 3, 1,        "0x20 soma += i"),
    (None,    "addi", 1, 1, 1,        "i++"),
    (None,    "sw",   3, 10, 0,       "M[0x100] = soma"),
    (None,    "blt",  1, 2, "inner",  "0x2C slot 3: laco interno (T,T,T,NT)"),
    (None,    "addi", 20, 20, 1,      "0x30 conta saidas do laco interno"),
    (None,    "beq",  0, 0, "fwd",    "0x34 slot 1: sempre tomado"),
    (None,    "sw",   2, 10, 4,       "0x38 caminho errado: NUNCA pode escrever M[0x104]"),
    (None,    "addi", 23, 0, 99,      "0x3C caminho errado: NUNCA pode escrever x23"),
    ("fwd",   "jal",  5, "func",      "0x40 slot 0: chamada 1"),
    (None,    "andi", 9, 6, 1,        "x9 = paridade de x6"),
    (None,    "beq",  9, 0, "even",   "0x48 slot 2: alterna (NT,T,NT)"),
    (None,    "jal",  5, "func",      "0x4C slot 3: chamada 2 (retorno diferente)"),
    ("even",  "addi", 6, 6, -1,       "0x50 x6--"),
    (None,    "beq",  6, 2, "never",  "0x54 slot 1: nunca tomado (2 desvios no grupo)"),
    (None,    "bne",  6, 0, "outer",  "0x58 slot 2: laco externo (T,T,NT)"),
    (None,    "addi", 30, 30, 1,      "0x5C executa exatamente 1 vez (apos saida)"),
    (None,    "lw",   31, 10, 0,      "x31 = soma final"),
    (None,    "jal",  0, "halt",      ""),
    ("never", "addi", 23, 0, 77,      "nunca executado"),
    ("halt",  "jal",  0, "halt",      "laco infinito de parada"),
    ("@0x80", None),
    ("func",  "addi", 25, 25, 1,      "0x80 conta chamadas"),
    (None,    "slli", 26, 25, 2,      ""),
    (None,    "add",  27, 27, 26,     ""),
    (None,    "jalr", 0, 5, 0,        "0x8C slot 3: retorno (alvo alterna)"),
]


def assemble():
    labels = {}
    pc = 0
    placed = []
    for entry in PROGRAM:
        label = entry[0]
        if label and label.startswith("@"):
            pc = int(label[1:], 16)
            continue
        if label:
            labels[label] = pc
        placed.append((pc, entry))
        pc += 4
    words = [0x00000013] * IMEM_WORDS
    comments = [""] * IMEM_WORDS
    for pc, entry in placed:
        _, mn, *ops = entry
        comment = ops.pop()            # toda entrada termina com o comentario
        word = encode(mn, ops, pc, labels)
        words[pc // 4] = word
        comments[pc // 4] = f"{mn} {', '.join(str(o) for o in ops)}" + (f"  ; {comment}" if comment else "")
    return words, comments, labels


def encode(mn, ops, pc, labels):
    def target(x):
        return labels[x] - pc if isinstance(x, str) else x
    if mn == "addi":
        rd, rs1, imm = ops
        return i_type(imm, rs1, 0, rd, 0x13)
    if mn == "andi":
        rd, rs1, imm = ops
        return i_type(imm, rs1, 7, rd, 0x13)
    if mn == "slli":
        rd, rs1, sh = ops
        return i_type(sh, rs1, 1, rd, 0x13)
    if mn == "add":
        rd, rs1, rs2 = ops
        return r_type(0, rs2, rs1, 0, rd, 0x33)
    if mn == "lw":
        rd, rs1, imm = ops
        return i_type(imm, rs1, 2, rd, 0x03)
    if mn == "sw":
        rs2, rs1, imm = ops
        return s_type(imm, rs2, rs1, 2, 0x23)
    if mn in BRANCH_F3:
        rs1, rs2, t = ops
        return b_type(target(t), rs2, rs1, BRANCH_F3[mn])
    if mn == "jal":
        rd, t = ops
        return j_type(target(t), rd)
    if mn == "jalr":
        rd, rs1, imm = ops
        return i_type(imm, rs1, 0, rd, 0x67)
    raise ValueError(mn)


# ------------------------------------------------------------ simulador ISA
def sext(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


def simulate(words, halt_pc, max_steps=10000):
    regs = [0] * 32
    mem = {}
    pc = 0
    trace = []
    for _ in range(max_steps):
        if pc == halt_pc:
            return regs, mem, trace
        ins = words[pc // 4]
        trace.append(pc)
        op = ins & 0x7F
        rd = (ins >> 7) & 0x1F
        f3 = (ins >> 12) & 7
        rs1 = (ins >> 15) & 0x1F
        rs2 = (ins >> 20) & 0x1F
        a, b = regs[rs1], regs[rs2]
        nxt = (pc + 4) & 0xFFFFFFFF
        wr = None
        if op == 0x13:
            imm = sext(ins >> 20, 12)
            if f3 == 0:
                wr = a + imm
            elif f3 == 7:
                wr = a & (imm & 0xFFFFFFFF)
            elif f3 == 1:
                wr = a << ((ins >> 20) & 0x1F)
        elif op == 0x33:
            wr = a + b
        elif op == 0x03:
            wr = mem.get((a + sext(ins >> 20, 12)) & 0xFFFFFFFF, 0)
        elif op == 0x23:
            imm = sext(((ins >> 25) << 5) | ((ins >> 7) & 0x1F), 12)
            mem[(a + imm) & 0xFFFFFFFF] = b
        elif op == 0x63:
            imm = sext((((ins >> 31) & 1) << 12) | (((ins >> 7) & 1) << 11) |
                       (((ins >> 25) & 0x3F) << 5) | (((ins >> 8) & 0xF) << 1), 13)
            sa, sb = sext(a, 32), sext(b, 32)
            taken = {0: a == b, 1: a != b, 4: sa < sb, 5: sa >= sb, 6: a < b, 7: a >= b}[f3]
            if taken:
                nxt = (pc + imm) & 0xFFFFFFFF
        elif op == 0x6F:
            imm = sext((((ins >> 31) & 1) << 20) | (((ins >> 12) & 0xFF) << 12) |
                       (((ins >> 20) & 1) << 11) | (((ins >> 21) & 0x3FF) << 1), 21)
            wr = pc + 4
            nxt = (pc + imm) & 0xFFFFFFFF
        elif op == 0x67:
            wr = pc + 4
            nxt = (a + sext(ins >> 20, 12)) & 0xFFFFFFFE
        else:
            raise ValueError(f"opcode {op:#x} em {pc:#x}")
        if wr is not None and rd != 0:
            regs[rd] = wr & 0xFFFFFFFF
        pc = nxt
    raise RuntimeError("programa nao chegou ao halt")


def main():
    words, comments, labels = assemble()
    regs, mem, trace = simulate(words, labels[HALT_LABEL])
    inputs = os.path.join(ROOT, "inputs")
    with open(os.path.join(inputs, "branch_prediction_program.hex"), "w") as f:
        f.write("// Gerado por scripts/gen_branch_prediction_program.py - nao editar.\n")
        for i, w in enumerate(words):
            f.write(f"{w:08x} // 0x{i*4:02X} {comments[i]}\n".rstrip() + "\n")
    with open(os.path.join(inputs, "branch_prediction_expected_trace.hex"), "w") as f:
        f.write(f"// {len(trace)} instrucoes retiradas; halt em 0x{labels[HALT_LABEL]:x}\n")
        for pc in trace:
            f.write(f"{pc:08x}\n")
    with open(os.path.join(inputs, "branch_prediction_expected_state.hex"), "w") as f:
        f.write("// x0..x31, M[0x100], M[0x104], quantidade de PCs no traco, PC do halt\n")
        for r in regs:
            f.write(f"{r:08x}\n")
        f.write(f"{mem.get(0x100, 0):08x}\n{mem.get(0x104, 0):08x}\n")
        f.write(f"{len(trace):08x}\n{labels[HALT_LABEL]:08x}\n")
    print(f"{len(trace)} instrucoes, halt em 0x{labels[HALT_LABEL]:x}, labels={labels}")


if __name__ == "__main__":
    main()
