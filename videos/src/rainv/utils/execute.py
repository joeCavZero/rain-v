"""Leitura de Execute e da recuperação de desvios no traço (``videos/data/t1_execute.json``) para o EP04.

O traço é o T1 gerado com ``--frontend --decode --execute`` (``tools/extract_trace.py``):
os grupos padrão são idênticos aos de ``t1_canonical.json``; ``x_exec`` traz o
registrador ID/EX e as entradas/saídas de cada lane, ``x_recovery`` o
``branch_recovery``, ``x_mem`` o registrador EX/MEM e ``x_regs`` o banco
x0..x15 (classe **observado**).

O que este módulo calcula (classe **derivado**) é conferido contra o sinal
observado correspondente; uma divergência levanta ``ValueError``:

* ``alu(op, a, b)`` — a ALU de ``arithmetic_logic_unit.v`` para as operações
  usadas pelo traço; tem de dar ``x_exec.alu_result``;
* ``result`` da lane — ``execution_lane.v:69-73`` (``wb_sel``); tem de dar ``ex.result``;
* ``prediction(c, lane)`` — próximo PC previsto × real (``branch_recovery.v:43-49``);
  o erro tem de dar ``x_recovery.lane_mispredict`` e ``branch.mispredict``;
* ``kill_mask`` — lanes mais jovens que a primeira com erro (``branch_recovery.v:69-72``);
  tem de dar ``branch.kill_mask``; ``ex_effective = ex_valid & ~kill_mask``
  (``central_processing_unit.v:252``) tem de dar ``x_exec.effective`` e o
  ``mem.valid`` do ciclo seguinte.

Listas ``[L0, L1, L2, L3]`` (L0 = mais antiga); ``bits()`` escreve com a lane
3 à esquerda, como o RTL (``4'b1100`` = L2 e L3).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rainv.utils.decode_issue import DecodeIssueTrace, bits  # noqa: F401  (bits reexportado)

DATA = Path(__file__).resolve().parents[3] / "data" / "t1_execute.json"
LANES = 4
MASK32 = 0xFFFFFFFF

# arithmetic_logic_unit.v:16-37 (op → nome); só ADD aparece no trecho do T1 usado pelo EP04
ALU_OPS = {0: "ADD", 1: "SUB", 2: "SLL", 3: "SLT", 4: "SLTU", 5: "XOR", 6: "SRL", 7: "SRA", 8: "OR", 9: "AND",
           10: "MUL", 11: "MULH", 12: "MULHSU", 13: "MULHU"}
# branch_unit.v:21-28
BRANCH_TYPES = {0: None, 1: "BEQ", 2: "BNE", 3: "BLT", 4: "BGE", 5: "BLTU", 6: "BGEU", 7: "JAL", 8: "JALR"}
# execution_lane.v:31-32 (wb_sel 1 = dado de load, trocado no write back)
WB_SEL = {0: "ALU", 1: "load", 2: "PC+4", 3: "imediato"}

PROVENANCE = {
    "ex_pc": "observado", "ex_valid": "observado", "instr_text": "derivado", "alu_op": "observado",
    "operand_a": "observado", "operand_b": "observado", "alu_result": "observado", "result": "observado",
    "taken": "observado", "target": "observado", "predicted_taken": "observado", "predicted_next": "derivado",
    "actual_next": "derivado", "mispredict": "observado", "kill_mask": "observado", "effective": "observado",
    "correct_pc": "observado", "mem_valid": "observado", "write_enable": "observado", "regs": "observado",
    "penalty": "derivado",
}


def _s32(v: int) -> int:
    return v - (1 << 32) if v & 0x80000000 else v


def alu(op: int, a: int, b: int) -> int:
    """``arithmetic_logic_unit.v`` (operações base e MUL*)."""
    sh = b & 31
    if op == 0:
        return (a + b) & MASK32
    if op == 1:
        return (a - b) & MASK32
    if op == 2:
        return (a << sh) & MASK32
    if op == 3:
        return int(_s32(a) < _s32(b))
    if op == 4:
        return int(a < b)
    if op == 5:
        return a ^ b
    if op == 6:
        return a >> sh
    if op == 7:
        return (_s32(a) >> sh) & MASK32
    if op == 8:
        return a | b
    if op == 9:
        return a & b
    if op == 10:
        return (a * b) & MASK32
    if op == 11:
        return ((_s32(a) * _s32(b)) >> 32) & MASK32
    if op == 12:
        return ((_s32(a) * b) >> 32) & MASK32
    if op == 13:
        return ((a * b) >> 32) & MASK32
    raise ValueError(f"alu_op {op} desconhecido")


def kill_from(lane_mispredict: list[bool]) -> list[bool]:
    """``branch_recovery.v:69-72``: lane *i* morre se alguma lane mais antiga (j < i) errou."""
    return [any(lane_mispredict[:i]) for i in range(LANES)]


@dataclass(frozen=True)
class ExecLane:
    lane: int
    valid: bool
    pc: int | None
    text: str | None
    op: str | None             # nome da operação da ALU
    a: int | None              # operand_a
    b: int | None              # operand_b
    alu_result: int | None
    result: int | None         # ex_result (o que segue para Mem/WB)
    wb_source: str | None      # ALU / PC+4 / imediato / load
    rd: int | None             # registrador escrito (None se reg_write = 0 ou rd = x0)
    branch: str | None         # BEQ, BLT… (None se não for controle)
    taken: bool
    target: int | None
    predicted_taken: bool
    killed: bool               # kill_mask
    effective: bool            # ex_valid & ~kill_mask


@dataclass(frozen=True)
class Prediction:
    lane: int
    pc: int
    predicted_taken: bool
    predicted_next: int
    actual_taken: bool
    actual_next: int

    @property
    def mispredict(self) -> bool:
        return self.predicted_next != self.actual_next


@dataclass(frozen=True)
class Penalty:
    resolve_cycle: int         # ciclo em que o erro é detectado (Execute)
    correct_pc: int
    empty_cycles: list[int]    # ciclos com Execute vazio entre a detecção e a chegada
    arrival_cycle: int         # 1º ciclo em que a instrução certa está em Execute
    arrival_lane: int

    @property
    def delay(self) -> int:
        return self.arrival_cycle - self.resolve_cycle


class ExecuteTrace(DecodeIssueTrace):
    """Front-end + decode/issue + execute/recuperação do mesmo traço."""

    def __init__(self, path: Path = DATA):
        super().__init__(path)
        for rec in self.doc["cycles"]:
            for g in ("x_exec", "x_recovery", "x_mem", "x_regs"):
                if g not in rec:
                    raise ValueError(f"{path.name}: ciclo {rec['cycle']} sem o grupo {g} (gere com --execute)")
        for rec in self.doc["cycles"]:
            self._check_exec(rec["cycle"])

    @property
    def cycles(self) -> list[int]:
        return [r["cycle"] for r in self.doc["cycles"]]

    # ---- Execute -----------------------------------------------------------------------
    def ex_valid(self, c: int) -> list[bool]:
        return [bool(v) for v in self.rec(c)["ex"]["valid"]]

    def ex_lanes(self, c: int) -> list[ExecLane]:
        r = self.rec(c)
        ex, x = r["ex"], r["x_exec"]
        kill = self.kill_mask(c)
        out = []
        for i in range(LANES):
            valid = bool(ex["valid"][i])
            pc = ex["pc"][i] if valid else None
            br = BRANCH_TYPES.get(x["branch_type"][i]) if valid else None
            rd = x["rd"][i] if (valid and x["reg_write"][i] and x["rd"][i]) else None
            out.append(ExecLane(
                lane=i, valid=valid, pc=pc, text=self.asm(pc) if valid else None,
                op=ALU_OPS[x["alu_op"][i]] if valid else None,
                a=x["operand_a"][i] if valid else None, b=x["operand_b"][i] if valid else None,
                alu_result=x["alu_result"][i] if valid else None, result=ex["result"][i] if valid else None,
                wb_source=WB_SEL[x["wb_sel"][i]] if valid else None, rd=rd, branch=br,
                taken=bool(ex["taken"][i]) if valid else False,
                target=x["target"][i] if (valid and br) else None,
                predicted_taken=bool(x["predicted_taken"][i]) if valid else False,
                killed=kill[i], effective=bool(x["effective"][i])))
        return out

    def ex_pcs(self, c: int) -> list[int | None]:
        return [ln.pc for ln in self.ex_lanes(c)]

    def immediate(self, c: int, lane: int) -> int:
        return self.rec(c)["x_exec"]["immediate"][lane]

    def operands_raw(self, c: int, lane: int) -> tuple[int, int]:
        """rs1/rs2 lidos (pós-forwarding) que entram na branch unit (``rs1_fwd``/``rs2_fwd``)."""
        x = self.rec(c)["x_exec"]
        return x["rs1_value"][lane], x["rs2_value"][lane]

    # ---- recuperação -------------------------------------------------------------------
    def prediction(self, c: int, lane: int) -> Prediction:
        ln = self.ex_lanes(c)[lane]
        if not ln.valid:
            raise ValueError(f"ciclo {c} lane {lane}: sem instrução em Execute")
        x = self.rec(c)["x_exec"]
        seq = (ln.pc + 4) & MASK32
        pnext = x["predicted_target"][lane] if ln.predicted_taken else seq
        anext = ln.target if ln.taken else seq
        return Prediction(lane, ln.pc, ln.predicted_taken, pnext, ln.taken, anext)

    def lane_mispredict(self, c: int) -> list[bool]:
        return [bool(b) for b in self.rec(c)["x_recovery"]["lane_mispredict"]]

    def mispredict(self, c: int) -> bool:
        return bool(self.rec(c)["branch"]["mispredict"])

    def mispredict_lane(self, c: int) -> int:
        return self.rec(c)["x_recovery"]["mispredict_lane"]

    def correct_pc(self, c: int) -> int:
        return self.rec(c)["branch"]["target"]

    def kill_mask(self, c: int) -> list[bool]:
        return [bool(b) for b in self.rec(c)["branch"]["kill_mask"]]

    def effective(self, c: int) -> list[bool]:
        return [bool(b) for b in self.rec(c)["x_exec"]["effective"]]

    def mispredict_cycles(self) -> list[int]:
        return [c for c in self.cycles if self.mispredict(c)]

    def penalty(self, c: int) -> Penalty:
        """Da detecção (ciclo ``c``) até a instrução certa (``correct_pc``) estar em Execute."""
        if not self.mispredict(c):
            raise ValueError(f"ciclo {c} sem erro de previsão")
        target = self.correct_pc(c)
        empty = []
        for k in self.cycles:
            if k <= c:
                continue
            pcs = self.ex_pcs(k)
            if target in pcs:
                return Penalty(c, target, empty, k, pcs.index(target))
            if any(self.ex_valid(k)):
                raise ValueError(f"ciclo {k}: Execute ocupado antes de {target:#x} chegar")
            empty.append(k)
        raise ValueError(f"{target:#x} nunca chega a Execute depois do ciclo {c}")

    # ---- Mem/WB e banco ------------------------------------------------------------------
    def mem_lanes(self, c: int) -> list[dict]:
        r = self.rec(c)
        m, x, wb = r["mem"], r["x_mem"], r["wb"]
        return [{"lane": i, "valid": bool(m["valid"][i]), "pc": m["pc"][i], "rd": x["rd"][i],
                 "reg_write": bool(x["reg_write"][i]), "result": x["result"][i],
                 "write_enable": bool(wb["write_enable"][i])} for i in range(LANES)]

    def writes(self, c: int) -> list[tuple[int, int]]:
        wb = self.rec(c)["wb"]
        return [(wb["rd"][i], wb["data"][i]) for i in range(LANES) if wb["write_enable"][i]]

    def reg(self, c: int, r: int) -> int:
        return self.rec(c)["x_regs"][r]

    def writes_to(self, r: int) -> list[tuple[int, int]]:
        """``(ciclo, valor)`` de toda escrita no registrador ``r`` (borda que encerra o ciclo)."""
        return [(c, v) for c in self.cycles for rd, v in self.writes(c) if rd == r]

    # ---- conferências --------------------------------------------------------------------
    def _check_exec(self, c: int) -> None:
        r = self.rec(c)
        ex, x = r["ex"], r["x_exec"]
        for i in range(LANES):
            if not ex["valid"][i]:
                continue
            a, b, op = x["operand_a"][i], x["operand_b"][i], x["alu_op"][i]
            if alu(op, a, b) != x["alu_result"][i]:
                raise ValueError(f"ciclo {c} lane {i}: ALU {ALU_OPS[op]}({a}, {b}) ≠ alu_result {x['alu_result'][i]}")
            ws = x["wb_sel"][i]
            expect = {2: (ex["pc"][i] + 4) & MASK32, 3: x["immediate"][i]}.get(ws, x["alu_result"][i])
            if expect != ex["result"][i]:
                raise ValueError(f"ciclo {c} lane {i}: result ≠ seleção wb_sel {ws}")
        lm = [bool(ex["valid"][i]) and self.prediction(c, i).mispredict for i in range(LANES)]
        if lm != self.lane_mispredict(c):
            raise ValueError(f"ciclo {c}: previsto × real {bits(lm)} ≠ lane_mispredict {bits(self.lane_mispredict(c))}")
        if any(lm) != self.mispredict(c):
            raise ValueError(f"ciclo {c}: mispredict incoerente")
        if kill_from(lm) != self.kill_mask(c):
            raise ValueError(f"ciclo {c}: kill_mask {bits(self.kill_mask(c))} ≠ lanes mais jovens que o erro")
        eff = [bool(v and not k) for v, k in zip(ex["valid"], self.kill_mask(c))]
        if eff != self.effective(c):
            raise ValueError(f"ciclo {c}: ex_effective ≠ ex_valid & ~kill_mask")
        if any(lm):
            first = lm.index(True)
            if first != self.mispredict_lane(c) or self.prediction(c, first).actual_next != self.correct_pc(c):
                raise ValueError(f"ciclo {c}: lane vencedora / PC correto incoerentes")
        nxt = c + 1
        if nxt in self.cycles and [bool(v) for v in self.rec(nxt)["mem"]["valid"]] != eff:
            raise ValueError(f"ciclo {c}: mem.valid do ciclo {nxt} ≠ ex_effective")
        for m in self.mem_lanes(c):
            if m["write_enable"] and not (m["valid"] and m["reg_write"]):
                raise ValueError(f"ciclo {c} lane {m['lane']}: escrita sem lane válida")
