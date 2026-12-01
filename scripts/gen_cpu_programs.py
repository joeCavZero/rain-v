#!/usr/bin/env python3
"""Programas RV32I de teste/benchmark da CPU completa e resultado de
referencia gerado por um simulador ISA sequencial independente.

Uso (a partir da raiz do repositorio):
    python3 scripts/gen_cpu_programs.py

Para cada programa <nome> gera (versionados; os testes nao precisam de Python):
    inputs/cpu/<nome>.hex        ROM de instrucoes (IMEM_WORDS palavras)
    inputs/cpu/<nome>.trace.hex  PCs aposentados, em ordem (sem o halt)
    inputs/cpu/<nome>.state.hex  x0..x31, DMEM[0..DMEM_WORDS-1],
                                 tamanho do traco, PC do halt

Convencao de parada: `jal x0, 0` (laco sobre si mesmo). O simulador para
ao chegar nele; a CPU precisa aposentar exatamente o traco e depois o halt.
Memoria de dados (Harvard) comeca zerada.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "inputs", "cpu")
IMEM_WORDS = 256
DMEM_WORDS = 256
NOP = 0x00000013

# ------------------------------------------------------------ codificacao
R_OPS = {  # funct7, funct3
    "add": (0x00, 0), "sub": (0x20, 0), "sll": (0x00, 1), "slt": (0x00, 2),
    "sltu": (0x00, 3), "xor": (0x00, 4), "srl": (0x00, 5), "sra": (0x20, 5),
    "or": (0x00, 6), "and": (0x00, 7),
}
I_OPS = {"addi": 0, "slti": 2, "sltiu": 3, "xori": 4, "ori": 6, "andi": 7}
SHIFT_I = {"slli": (0x00, 1), "srli": (0x00, 5), "srai": (0x20, 5)}
LOADS = {"lb": 0, "lh": 1, "lw": 2, "lbu": 4, "lhu": 5}
STORES = {"sb": 0, "sh": 1, "sw": 2}
BRANCHES = {"beq": 0, "bne": 1, "blt": 4, "bge": 5, "bltu": 6, "bgeu": 7}


def reg(r):
    assert isinstance(r, int) and 0 <= r < 32, r
    return r


def i_type(imm, rs1, f3, rd, op):
    assert -2048 <= imm < 2048, imm
    return ((imm & 0xFFF) << 20) | (reg(rs1) << 15) | (f3 << 12) | (reg(rd) << 7) | op


def encode(ins, pc, labels):
    mn, *a = ins

    def off(x):
        return (labels[x] if isinstance(x, str) else x) - pc
    if mn in R_OPS:
        f7, f3 = R_OPS[mn]
        rd, rs1, rs2 = a
        return (f7 << 25) | (reg(rs2) << 20) | (reg(rs1) << 15) | (f3 << 12) | (reg(rd) << 7) | 0x33
    if mn in I_OPS:
        rd, rs1, imm = a
        return i_type(imm, rs1, I_OPS[mn], rd, 0x13)
    if mn in SHIFT_I:
        f7, f3 = SHIFT_I[mn]
        rd, rs1, sh = a
        return (f7 << 25) | ((sh & 0x1F) << 20) | (reg(rs1) << 15) | (f3 << 12) | (reg(rd) << 7) | 0x13
    if mn in LOADS:
        rd, rs1, imm = a
        return i_type(imm, rs1, LOADS[mn], rd, 0x03)
    if mn in STORES:
        rs2, rs1, imm = a
        imm &= 0xFFF
        return ((imm >> 5) << 25) | (reg(rs2) << 20) | (reg(rs1) << 15) | \
            (STORES[mn] << 12) | ((imm & 0x1F) << 7) | 0x23
    if mn in BRANCHES:
        rs1, rs2, t = a
        imm = off(t) & 0x1FFF
        return (((imm >> 12) & 1) << 31) | (((imm >> 5) & 0x3F) << 25) | (reg(rs2) << 20) | \
            (reg(rs1) << 15) | (BRANCHES[mn] << 12) | (((imm >> 1) & 0xF) << 8) | \
            (((imm >> 11) & 1) << 7) | 0x63
    if mn == "jal":
        rd, t = a
        imm = off(t) & 0x1FFFFF
        return (((imm >> 20) & 1) << 31) | (((imm >> 1) & 0x3FF) << 21) | \
            (((imm >> 11) & 1) << 20) | (((imm >> 12) & 0xFF) << 12) | (reg(rd) << 7) | 0x6F
    if mn == "jalr":
        rd, rs1, imm = a
        return i_type(imm, rs1, 0, rd, 0x67)
    if mn == "lui":
        rd, imm20 = a
        return ((imm20 & 0xFFFFF) << 12) | (reg(rd) << 7) | 0x37
    if mn == "auipc":
        rd, imm20 = a
        return ((imm20 & 0xFFFFF) << 12) | (reg(rd) << 7) | 0x17
    raise ValueError(mn)


def assemble(program):
    """program: lista de strings (labels, terminam em ':') e tuplas."""
    labels, placed, pc = {}, [], 0
    for item in program:
        if isinstance(item, str):
            labels[item.rstrip(":")] = pc
        else:
            placed.append((pc, item))
            pc += 4
    assert pc <= IMEM_WORDS * 4, "programa maior que a ROM"
    words = [NOP] * IMEM_WORDS
    text = [""] * IMEM_WORDS
    for pc, ins in placed:
        words[pc // 4] = encode(ins, pc, labels)
        text[pc // 4] = " ".join(str(x) for x in ins)
    return words, text, labels


# ------------------------------------------------------------ simulador ISA
def sext(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v


def simulate(words, max_steps=200000):
    regs = [0] * 32
    mem = bytearray(DMEM_WORDS * 4)
    pc, trace = 0, []
    M = 0xFFFFFFFF
    for _ in range(max_steps):
        ins = words[pc // 4]
        if ins == 0x0000006F:                     # jal x0, 0 = halt
            return regs, mem, trace, pc
        trace.append(pc)
        op, rd = ins & 0x7F, (ins >> 7) & 0x1F
        f3, f7 = (ins >> 12) & 7, ins >> 25
        a, b = regs[(ins >> 15) & 0x1F], regs[(ins >> 20) & 0x1F]
        imm_i = sext(ins >> 20, 12)
        nxt, wr = (pc + 4) & M, None
        if op == 0x33:
            sa, sb, sh = sext(a, 32), sext(b, 32), b & 0x1F
            wr = {(0, 0): a + b, (0x20, 0): a - b, (0, 1): a << sh, (0, 2): int(sa < sb),
                  (0, 3): int(a < b), (0, 4): a ^ b, (0, 5): a >> sh,
                  (0x20, 5): sa >> sh, (0, 6): a | b, (0, 7): a & b}[(f7, f3)]
        elif op == 0x13:
            sh = (ins >> 20) & 0x1F
            wr = {0: a + imm_i, 2: int(sext(a, 32) < imm_i), 3: int(a < (imm_i & M)),
                  4: a ^ (imm_i & M), 6: a | (imm_i & M), 7: a & (imm_i & M),
                  1: a << sh}.get(f3)
            if f3 == 5:
                wr = (sext(a, 32) >> sh) if f7 == 0x20 else (a >> sh)
        elif op == 0x03:
            addr = (a + imm_i) & M
            size = {0: 1, 1: 2, 2: 4, 4: 1, 5: 2}[f3]
            assert addr % size == 0 and addr + size <= len(mem), f"load {addr:#x} em {pc:#x}"
            val = int.from_bytes(mem[addr:addr + size], "little")
            wr = sext(val, size * 8) if f3 in (0, 1) else val
        elif op == 0x23:
            imm = sext(((ins >> 25) << 5) | ((ins >> 7) & 0x1F), 12)
            addr = (a + imm) & M
            size = {0: 1, 1: 2, 2: 4}[f3]
            assert addr % size == 0 and addr + size <= len(mem), f"store {addr:#x} em {pc:#x}"
            mem[addr:addr + size] = (b & ((1 << (size * 8)) - 1)).to_bytes(size, "little")
        elif op == 0x63:
            imm = sext((((ins >> 31) & 1) << 12) | (((ins >> 7) & 1) << 11) |
                       (((ins >> 25) & 0x3F) << 5) | (((ins >> 8) & 0xF) << 1), 13)
            sa, sb = sext(a, 32), sext(b, 32)
            if {0: a == b, 1: a != b, 4: sa < sb, 5: sa >= sb, 6: a < b, 7: a >= b}[f3]:
                nxt = (pc + imm) & M
        elif op == 0x6F:
            imm = sext((((ins >> 31) & 1) << 20) | (((ins >> 12) & 0xFF) << 12) |
                       (((ins >> 20) & 1) << 11) | (((ins >> 21) & 0x3FF) << 1), 21)
            wr, nxt = pc + 4, (pc + imm) & M
        elif op == 0x67:
            wr, nxt = pc + 4, (a + imm_i) & M & ~1
        elif op == 0x37:
            wr = ins & 0xFFFFF000
        elif op == 0x17:
            wr = pc + (ins & 0xFFFFF000)
        else:
            raise ValueError(f"opcode {op:#x} em {pc:#x}")
        if wr is not None and rd:
            regs[rd] = wr & M
        pc = nxt
    raise RuntimeError("programa nao chegou ao halt")


# ------------------------------------------------------------ programas
HALT = [("jal", 0, "halt_loop"), "halt_loop:", ("jal", 0, "halt_loop")]


def prog_independent():
    """192 ADDI; a instrucao i depende da i-16 (4 grupos antes): sem RAW
    dentro do grupo nem bolha de dado. Mede a largura maxima (IPC -> 4)."""
    p = []
    for i in range(192):
        r = 1 + (i % 16)
        p.append(("addi", r, r, (i % 7) + 1))
    return p + HALT


def prog_raw_chain():
    """128 ADDI encadeados em x1: cada um le o anterior (RAW). Emissao
    serializada: IPC ~ 1 mesmo com forwarding."""
    return [("addi", 1, 1, 1) for _ in range(128)] + [("add", 2, 1, 1)] + HALT


def prog_memory():
    """Stores/loads de palavra, meia palavra e byte, load-use e
    store->load entre estagios."""
    return [
        ("addi", 10, 0, 0x100), ("addi", 1, 0, 0), ("addi", 2, 0, 24),
        "fill:",
        ("slli", 3, 1, 2), ("add", 4, 10, 3), ("mul_free_addi", 5, 1, 3), ("sw", 5, 4, 0),
        ("addi", 1, 1, 1), ("blt", 1, 2, "fill"),
        ("addi", 1, 0, 0), ("addi", 6, 0, 0),
        "sum:",
        ("slli", 3, 1, 2), ("add", 4, 10, 3), ("lw", 7, 4, 0), ("add", 6, 6, 7),
        ("addi", 1, 1, 1), ("blt", 1, 2, "sum"),
        ("sw", 6, 10, -4),
        ("lui", 8, 0x12345), ("addi", 8, 8, 0x678),
        ("sw", 8, 0, 0x200), ("lb", 11, 0, 0x200), ("lbu", 12, 0, 0x203),
        ("lh", 13, 0, 0x202), ("lhu", 14, 0, 0x200),
        ("addi", 9, 0, -1), ("sb", 9, 0, 0x205), ("sh", 9, 0, 0x20A),
        ("lw", 15, 0, 0x204), ("lw", 16, 0, 0x208),
        ("sw", 6, 0, 0x210), ("lw", 17, 0, 0x210), ("add", 18, 17, 17),
        ("lw", 19, 0, 0x210), ("sw", 19, 0, 0x214), ("lw", 20, 0, 0x214),
    ] + HALT


def prog_loop():
    """Lacos aninhados com desvios previsiveis (4 x 40 iteracoes)."""
    return [
        ("addi", 2, 0, 40), ("addi", 9, 0, 4), ("addi", 10, 0, 0x100),
        "outer:",
        ("addi", 1, 0, 0),
        "inner:",
        ("add", 3, 3, 1), ("addi", 1, 1, 1), ("xor", 4, 4, 3), ("blt", 1, 2, "inner"),
        ("sw", 3, 10, 0), ("addi", 9, 9, -1), ("bne", 9, 0, "outer"),
        ("sw", 4, 10, 4),
    ] + HALT


def prog_alternating():
    """Desvio que alterna T/NT a cada iteracao: o contador bimodal erra."""
    return [
        ("addi", 2, 0, 64), ("addi", 1, 0, 0),
        "loop:",
        ("andi", 5, 1, 1), ("beq", 5, 0, "even"),
        ("addi", 6, 6, 1), ("jal", 0, "next"),
        "even:",
        ("addi", 7, 7, 3),
        "next:",
        ("addi", 1, 1, 1), ("blt", 1, 2, "loop"),
        ("sw", 6, 0, 0x100), ("sw", 7, 0, 0x104),
    ] + HALT


def prog_mixed():
    """Bubble sort de 16 palavras com chamada de funcao (JAL/JALR) para a
    troca, seguido de checksum. Mistura ALU, memoria e desvios."""
    p = [("addi", 10, 0, 0x100), ("addi", 2, 0, 16), ("addi", 1, 0, 0),
         ("addi", 5, 0, 1234)]
    p += ["init:",
          ("slli", 3, 1, 2), ("add", 4, 10, 3),
          ("slli", 6, 5, 5), ("xor", 5, 5, 6), ("srli", 6, 5, 7), ("xor", 5, 5, 6),
          ("andi", 7, 5, 255), ("sw", 7, 4, 0),
          ("addi", 1, 1, 1), ("blt", 1, 2, "init"),
          ("addi", 11, 2, -1),                       # i = n-1
          "outer:",
          ("addi", 1, 0, 0),                         # j = 0
          "inner:",
          ("slli", 3, 1, 2), ("add", 4, 10, 3),
          ("lw", 6, 4, 0), ("lw", 7, 4, 4),
          ("bge", 7, 6, "noswap"),
          ("jal", 31, "swap"),
          "noswap:",
          ("addi", 1, 1, 1), ("blt", 1, 11, "inner"),
          ("addi", 11, 11, -1), ("bne", 11, 0, "outer"),
          ("addi", 1, 0, 0), ("addi", 12, 0, 0),
          "check:",
          ("slli", 3, 1, 2), ("add", 4, 10, 3), ("lw", 6, 4, 0),
          ("slli", 12, 12, 1), ("add", 12, 12, 6),
          ("addi", 1, 1, 1), ("blt", 1, 2, "check"),
          ("sw", 12, 10, 64),
          ("jal", 0, "halt_loop"),
          "swap:",
          ("sw", 7, 4, 0), ("sw", 6, 4, 4), ("addi", 13, 13, 1), ("jalr", 0, 31, 0),
          "halt_loop:", ("jal", 0, "halt_loop")]
    return p


def lower(program):
    """Pseudo-instrucoes do gerador."""
    out = []
    for item in program:
        if isinstance(item, tuple) and item[0] == "mul_free_addi":
            _, rd, rs, k = item                     # rd = rs*k + 1 (k pequeno)
            out += [("add", rd, rs, 0)] + [("add", rd, rd, rs)] * (k - 1) + [("addi", rd, rd, 1)]
        else:
            out.append(item)
    return out


def prog_hazards():
    """Casos de hazard dirigidos (cada bloco comentado)."""
    nop = ("addi", 0, 0, 0)
    return [
        ("addi", 20, 0, 0x55), ("sw", 20, 0, 0x100),      # M[0x100] = 0x55
        ("addi", 21, 0, 0x66), ("sw", 21, 0, 0x104),      # M[0x104] = 0x66
        nop, nop,
        # 1. WAW no mesmo grupo, a escrita mais jovem e um load (sem dado em EX):
        #    o leitor seguinte precisa do load, nao do addi.
        ("addi", 5, 0, 7), ("lw", 5, 0, 0x100), ("add", 6, 5, 5), ("sw", 6, 0, 0x108),
        # 2. load em EX e escrita mais antiga do mesmo rd em MEM/WB.
        ("addi", 8, 0, 3), nop, nop, nop,
        ("lw", 8, 0, 0x104), nop, nop, nop,
        ("add", 9, 8, 8), ("sw", 9, 0, 0x10C),
        # 3. x0 nunca muda, nem encaminhado.
        ("addi", 0, 0, 5), ("add", 10, 0, 0), ("lui", 0, 0x12345), ("or", 11, 0, 20),
        # 4. link do JAL usado logo no destino; JALR de volta.
        ("jal", 1, "func"),
        ("add", 12, 1, 0),
        # 5. store -> load no mesmo grupo e entre estagios; load-use em cadeia.
        ("addi", 13, 0, 0x77), ("sw", 13, 0, 0x110), ("lw", 14, 0, 0x110), ("add", 15, 14, 14),
        ("lw", 16, 0, 0x110), ("lw", 17, 16, 0x100 - 0x77), ("add", 18, 17, 16),
        # 6. ALU variada (sinal, deslocamentos, comparacoes, AUIPC/LUI).
        ("addi", 22, 0, -8), ("srai", 23, 22, 1), ("srli", 24, 22, 28), ("slt", 25, 22, 0),
        ("sltu", 26, 22, 0), ("sub", 27, 0, 22), ("sll", 28, 27, 27), ("sra", 29, 22, 27),
        ("auipc", 30, 1), ("lui", 31, 0xFFFFF), ("xori", 19, 31, -1), ("slti", 4, 22, -7),
        ("sltiu", 3, 22, 5), ("and", 2, 22, 27), ("ori", 7, 2, 0x700),
        ("jal", 0, "halt_loop"),
        "func:",
        ("addi", 1, 1, 4), ("jalr", 0, 1, -4),     # volta para o add apos o jal
        "halt_loop:", ("jal", 0, "halt_loop"),
    ]


PROGRAMS = {
    "hazards": prog_hazards,
    "independent": prog_independent,
    "raw_chain": prog_raw_chain,
    "memory": prog_memory,
    "loop": prog_loop,
    "alternating": prog_alternating,
    "mixed": prog_mixed,
}


def main():
    os.makedirs(OUT, exist_ok=True)
    for name, build in PROGRAMS.items():
        words, text, _ = assemble(lower(build()))
        regs, mem, trace, halt_pc = simulate(words)
        with open(os.path.join(OUT, f"{name}.hex"), "w") as f:
            f.write(f"// {name}: gerado por scripts/gen_cpu_programs.py - nao editar\n")
            for i, w in enumerate(words):
                f.write(f"{w:08x}" + (f" // 0x{i*4:03X} {text[i]}" if text[i] else "") + "\n")
        with open(os.path.join(OUT, f"{name}.trace.hex"), "w") as f:
            f.write(f"// {len(trace)} instrucoes aposentadas antes do halt\n")
            f.writelines(f"{pc:08x}\n" for pc in trace)
        with open(os.path.join(OUT, f"{name}.state.hex"), "w") as f:
            f.write("// x0..x31, DMEM[0..255], tamanho do traco, PC do halt\n")
            f.writelines(f"{r:08x}\n" for r in regs)
            f.writelines(f"{int.from_bytes(mem[i*4:i*4+4], 'little'):08x}\n"
                         for i in range(DMEM_WORDS))
            f.write(f"{len(trace):08x}\n{halt_pc:08x}\n")
        print(f"{name:12s} {len(trace):5d} instrucoes, halt em 0x{halt_pc:x}")


if __name__ == "__main__":
    main()
