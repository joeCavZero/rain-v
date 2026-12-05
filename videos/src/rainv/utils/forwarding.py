"""Forwarding, escrita superada e stall load-use nos traços do EP05.

Dois traços, cada um com a sua origem (nunca misturados):

* ``t1_forwarding.json`` — T1 (ROM de ``tests/central_processing_unit_tb.v``), tracer
  ``+frontend +decode +execute +forward``; os grupos comuns são idênticos a ``t1_execute.json``;
* ``t2_forwarding.json`` — T2, programa ``hazards`` (``inputs/cpu/hazards.hex``, gerado por
  ``scripts/gen_cpu_programs.py``), mesmo tracer; conferido contra ``hazards.trace.hex`` e
  ``hazards.state.hex`` (``extract_trace.py --check-program``).

``x_forward`` traz as 8 fontes de escrita em voo de ``central_processing_unit.v:139-163``
(fonte 0 = a mais jovem: 0..3 = Execute L3..L0, 4..7 = Memory/Writeback L3..L0), as
pendências da ``hazard_detection_unit``, os acertos do ``forwarding_unit``, as leituras do
banco e os operandos escolhidos; ``x_regfile`` o banco x0..x31 (classe **observado**).

O que este módulo recalcula (classe **derivado**) a partir dos grupos independentes do traço
(``ex``/``x_exec``, ``wb``, ``x_decode`` e a ROM) é conferido contra o sinal observado;
uma divergência levanta ``ValueError``:

* fontes: ``source_write`` (``ex_valid & reg_write & rd ≠ x0`` em EX; ``write_enable`` em
  Mem/WB), ``source_rd``, ``source_data`` e ``source_has_data`` (EX: não é load —
  ``central_processing_unit.v:144``);
* ``superseded[p]`` — existe ``q < p`` escrevendo o mesmo ``rd`` (linhas 156-160);
  ``pending_source = write & ~superseded``; ``forward_source = pending & has_data``
  (tem de dar ``forward.source``);
* ``pending_rs1/rs2`` — algum operando lido casa com uma fonte pendente (``hazard_detection_unit.v``);
* o mux (``forwarding_unit.v:32-45``): fontes em ordem 0 → 7, a primeira que casa vence
  (``!hit``); sem acerto, o valor do banco; tem de dar ``hit_rs*`` e ``rs*_value``;
* ``bank_rs*`` = ``x_regfile[rs]`` (x0 lê 0) e o banco do ciclo seguinte = banco + escritas
  de ``wb`` (a escrita vale na borda que encerra o ciclo; ``register_bank.v:36-45``);
* ``rs*_resolved = ~uses | hit | ~pending`` (``forwarding_unit.v:51-52``) tem de dar ``x_issue``;
* o operando escolhido no ciclo ``c`` é o que a lane usa em Execute no ciclo ``c + 1``
  (registrador ID/EX: ``x_exec.rs*_value``).

Listas ``[L0, L1, L2, L3]`` (L0 = mais antiga); listas de fontes ``[0..7]``.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rainv.utils import rv32
from rainv.utils.decode_issue import bits  # noqa: F401  (reexportado)
from rainv.utils.execute import LANES, ExecuteTrace

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
T1 = DATA_DIR / "t1_forwarding.json"
T2 = DATA_DIR / "t2_forwarding.json"
SOURCES = 8
EX_SOURCES = range(0, 4)
MEM_SOURCES = range(4, 8)

PROVENANCE = {
    "window": "observado", "ex": "observado", "mem": "observado", "source_write": "observado (conferido)",
    "source_rd": "observado (conferido)", "source_data": "observado (conferido)",
    "has_data": "observado (conferido)", "superseded": "observado (conferido)",
    "forward_source": "observado (conferido)", "pending_rs": "observado (conferido)",
    "hit": "observado (conferido)", "bank": "observado (conferido)", "operand": "observado (conferido)",
    "resolved": "observado (conferido)", "issue_valid": "observado", "regfile": "observado",
    "stall_length": "derivado", "producer": "derivado",
}


def source_lane(p: int) -> int:
    """``localparam LANE = 3 - g``: a fonte ``p`` vem da lane ``3 - (p % 4)``."""
    return 3 - (p % 4)


def source_stage(p: int) -> str:
    return "exec" if p < 4 else "memwb"


def source_index(stage: str, lane: int) -> int:
    return (3 - lane) + (0 if stage == "exec" else 4)


@dataclass(frozen=True)
class Source:
    index: int                 # 0..7 (0 = escrita mais jovem)
    stage: str                 # exec | memwb
    lane: int
    pc: int | None             # instrução que escreve (None se a fonte não escreve)
    write: bool                # source_write
    rd: int
    has_data: bool             # source_has_data
    data: int
    superseded: bool
    pending: bool              # pending_source
    forward: bool              # forward_source


@dataclass(frozen=True)
class Operand:
    lane: int
    which: str                 # rs1 | rs2
    reg: int
    used: bool                 # uses_rs*
    bank: int                  # valor lido do banco (porta de leitura)
    pending: bool              # pending_rs* (há escrita em voo não superada)
    source: int | None         # fonte que venceu o mux (None: banco)
    value: int                 # o que sai do mux (rs*_values)
    resolved: bool             # rs*_resolved


@dataclass(frozen=True)
class LoadUse:
    """Espera de uma lane por um load que ainda está em Execute."""
    lane_pc: int               # instrução bloqueada
    reg: int                   # registrador que ela lê
    load_pc: int               # o load (fonte de Execute sem dado)
    load_source: int           # índice da fonte (em Execute) do último load esperado
    stall_cycles: list[int]    # ciclos em que a lane esperou na janela
    resume_cycle: int          # ciclo em que foi emitida
    resume_source: int         # fonte (em Mem/WB) que entregou o dado
    value: int                 # dado encaminhado
    full_stall: list[bool]     # por ciclo de espera: nada foi emitido (stall_request)?

    @property
    def length(self) -> int:
        return len(self.stall_cycles)


def asm_hex(ins: rv32.Instr) -> str:
    """Texto de ``rv32`` com o deslocamento de load/store em hexadecimal (``lw x5, 0x100(x0)``)."""
    if ins.kind in ("load", "store") and ins.imm is not None and abs(ins.imm) >= 16:
        base = f"x{ins.rs1}"
        reg = f"x{ins.rd}" if ins.kind == "load" else f"x{ins.rs2}"
        off = f"-0x{-ins.imm:X}" if ins.imm < 0 else f"0x{ins.imm:X}"
        return f"{ins.mnemonic} {reg}, {off}({base})"
    return ins.text()


class ForwardingTrace(ExecuteTrace):
    """Execute (EP04) + fontes de forwarding, banco completo e RAM 0x100–0x11C (EP05)."""

    def __init__(self, path: Path = T2):
        super().__init__(path)
        for rec in self.doc["cycles"]:
            for g in ("x_forward", "x_regfile", "x_dmem"):
                if g not in rec:
                    raise ValueError(f"{path.name}: ciclo {rec['cycle']} sem o grupo {g} (gere com --forward)")
        self.name = path.stem
        for c in self.cycles:
            self._check_forward(c)

    # ---- texto -----------------------------------------------------------------------
    def text(self, pc: int) -> str:
        return asm_hex(self.instr(pc))

    def is_load(self, pc: int) -> bool:
        return self.instr(pc).kind == "load"

    # ---- fontes (recalculadas) --------------------------------------------------------
    def _derived_sources(self, c: int) -> list[dict]:
        r = self.rec(c)
        ex, x, wb = r["ex"], r["x_exec"], r["wb"]
        out = []
        for p in range(SOURCES):
            lane = source_lane(p)
            if p < 4:
                valid = bool(ex["valid"][lane])
                pc = ex["pc"][lane] if valid else None
                rd = x["rd"][lane]
                write = bool(valid and x["reg_write"][lane] and rd != 0)
                # ex_mem_read é registrado mesmo em lane inválida: vale a palavra que está no ID/EX
                word = x["instruction"][lane]
                has_data = not (word is not None and rv32.decode(word).kind == "load")
                data = ex["result"][lane]
            else:
                write = bool(wb["write_enable"][lane])
                m = r["mem"]
                pc = m["pc"][lane] if m["valid"][lane] else None
                rd, data, has_data = wb["rd"][lane], wb["data"][lane], True
            out.append({"pc": pc, "write": write, "rd": rd, "has_data": has_data, "data": data})
        for p in range(SOURCES):
            out[p]["superseded"] = any(out[q]["write"] and out[p]["write"] and out[q]["rd"] == out[p]["rd"]
                                       for q in range(p))
            out[p]["pending"] = out[p]["write"] and not out[p]["superseded"]
            out[p]["forward"] = out[p]["pending"] and out[p]["has_data"]
        return out

    def sources(self, c: int) -> list[Source]:
        f = self.rec(c)["x_forward"]
        der = self._derived_sources(c)
        return [Source(p, source_stage(p), source_lane(p), der[p]["pc"], bool(f["write"][p]), f["rd"][p],
                       bool(f["has_data"][p]), f["data"][p], bool(f["superseded"][p]), bool(f["pending"][p]),
                       bool(self.forward_source(c)[p])) for p in range(SOURCES)]

    def forward_source(self, c: int) -> list[bool]:
        v = self.rec(c)["forward"]["source"]
        return [bool((v >> p) & 1) for p in range(SOURCES)]

    def source_of(self, c: int, stage: str, lane: int) -> Source:
        return self.sources(c)[source_index(stage, lane)]

    def writers(self, c: int, reg: int) -> list[Source]:
        """Fontes que escrevem ``reg`` neste ciclo, da mais jovem para a mais antiga."""
        return [s for s in self.sources(c) if s.write and s.rd == reg]

    # ---- operandos -------------------------------------------------------------------
    def operand(self, c: int, lane: int, which: str) -> Operand:
        r = self.rec(c)
        d, f = r["x_decode"], r["x_forward"]
        reg = d[which][lane]
        used = bool(d[f"uses_{which}"][lane])
        src = None
        if f[f"hit_{which}"][lane]:
            src = next(s.index for s in self.sources(c) if s.forward and s.rd == reg and s.rd != 0)
        return Operand(lane, which, reg, used, f[f"bank_{which}"][lane], bool(f[f"pending_{which}"][lane]), src,
                       f[f"{which}_value"][lane], bool(r["x_issue"][f"{which}_resolved"][lane]))

    def regfile(self, c: int) -> list[int]:
        return list(self.rec(c)["x_regfile"])

    def bank_writes(self, c: int) -> list[tuple[int, int]]:
        """Escritas aplicadas na borda que encerra o ciclo ``c`` (``wb``)."""
        return self.writes(c)

    def dmem(self, c: int, addr: int) -> int:
        dm = self.rec(c)["x_dmem"]
        k = (addr - dm["base"]) // 4
        if not 0 <= k < len(dm["words"]) or addr % 4:
            raise ValueError(f"endereço {addr:#x} fora da janela traçada da RAM")
        return dm["words"][k]

    # ---- eventos ---------------------------------------------------------------------
    def superseded_cycles(self) -> list[int]:
        return [c for c in self.cycles if any(s.superseded for s in self.sources(c))]

    def blocked_by_load(self, c: int, lane: int) -> tuple[int, int] | None:
        """``(fonte, registrador)`` se a lane está bloqueada por uma escrita pendente de load em Execute."""
        if not self.lanes(c)[lane].valid:
            return None
        for which in ("rs1", "rs2"):
            op = self.operand(c, lane, which)
            if op.used and not op.resolved:
                for s in self.sources(c):
                    if s.pending and not s.has_data and s.rd == op.reg:
                        return s.index, op.reg
        return None

    def load_uses(self) -> list[LoadUse]:
        """Toda espera por load: ciclos de espera, retomada e quem entregou o dado."""
        out, seen = [], set()
        for c in self.cycles:
            for lane in range(LANES):
                hit = self.blocked_by_load(c, lane)
                if hit is None:
                    continue
                pc = self.lanes(c)[lane].pc
                if pc in seen:
                    continue
                seen.add(pc)
                src, reg = hit
                load_pc = self.sources(c)[src].pc
                stalls, full, last_reg, last_src = [], [], reg, src
                k = c
                while True:
                    ln = next((ln for ln in self.lanes(k) if ln.valid and ln.pc == pc), None)
                    if ln is None:
                        raise ValueError(f"ciclo {k}: {pc:#x} saiu da janela sem ser emitido")
                    if ln.issued:
                        break
                    stalls.append(k)
                    full.append(self.stall(k))
                    blk = self.blocked_by_load(k, ln.lane)
                    if blk is not None:
                        last_src, last_reg = blk
                    k += 1
                    if k not in self.cycles:
                        raise ValueError(f"{pc:#x} não é emitido até o fim do traço")
                # na emissão, o registrador do último load esperado chega pelo forwarding
                ops = [self.operand(k, ln.lane, w) for w in ("rs1", "rs2")]
                srcs = [op.source for op in ops if op.used and op.reg == last_reg]
                if not srcs or srcs[0] is None:
                    raise ValueError(f"ciclo {k}: {pc:#x} emitido sem forwarding de x{last_reg}")
                rs = srcs[0]
                load_pc = self.sources(stalls[-1])[last_src].pc
                out.append(LoadUse(pc, last_reg, load_pc, last_src, stalls, k, rs, self.sources(k)[rs].data, full))
        return out

    # ---- conferências ------------------------------------------------------------------
    def _check_forward(self, c: int) -> None:
        r = self.rec(c)
        f, d = r["x_forward"], r["x_decode"]
        der = self._derived_sources(c)
        for key in ("write", "has_data", "superseded", "pending"):
            obs = [bool(b) for b in f[key]]
            if obs != [s[key] for s in der]:
                raise ValueError(f"{self.name} ciclo {c}: source {key} {obs} ≠ recalculado")
        for p in range(SOURCES):
            if der[p]["write"] and (f["rd"][p] != der[p]["rd"] or f["data"][p] != der[p]["data"]):
                raise ValueError(f"{self.name} ciclo {c}: fonte {p} rd/dado ≠ registrador do estágio")
            if der[p]["write"] and der[p]["rd"] == 0:
                raise ValueError(f"{self.name} ciclo {c}: fonte {p} escreve x0")
        if [s["forward"] for s in der] != self.forward_source(c):
            raise ValueError(f"{self.name} ciclo {c}: forward_source ≠ pending & has_data")
        regs = self.regfile(c)
        if regs[0] != 0:
            raise ValueError(f"{self.name} ciclo {c}: x0 ≠ 0")
        # porta de leitura do banco, pendências e o mux de prioridade
        for which in ("rs1", "rs2"):
            for i in range(LANES):
                reg, used = d[which][i], bool(d[f"uses_{which}"][i])
                if f[f"bank_{which}"][i] != (regs[reg] if reg else 0):
                    raise ValueError(f"{self.name} ciclo {c} L{i}: banco[{which}] ≠ x_regfile[x{reg}]")
                pend = bool(used and reg != 0 and any(s["pending"] and s["rd"] == reg for s in der))
                if pend != bool(f[f"pending_{which}"][i]):
                    raise ValueError(f"{self.name} ciclo {c} L{i}: pending_{which} ≠ recalculado")
                value, hit = f[f"bank_{which}"][i], False
                for p in range(SOURCES):
                    s = der[p]
                    if s["forward"] and s["rd"] != 0 and used and not hit and reg == s["rd"]:
                        value, hit = s["data"], True
                if hit != bool(f[f"hit_{which}"][i]) or value != f[f"{which}_value"][i]:
                    raise ValueError(f"{self.name} ciclo {c} L{i}: mux de {which} ≠ prioridade 0 → 7")
                resolved = (not used) or hit or (not pend)
                if resolved != bool(r["x_issue"][f"{which}_resolved"][i]):
                    raise ValueError(f"{self.name} ciclo {c} L{i}: {which}_resolved ≠ ~uses | hit | ~pending")
        nxt = c + 1
        if nxt in self.cycles:
            # escrita só na borda: banco(c+1) = banco(c) + escritas de wb(c), lane mais nova por último
            after = list(regs)
            for rd, v in self.writes(c):
                if rd:
                    after[rd] = v
            if after != self.regfile(nxt):
                raise ValueError(f"{self.name} ciclo {c}: banco do ciclo {nxt} ≠ banco + escritas da borda")
            # ID/EX: o operando escolhido agora é o que a lane usa em Execute no ciclo seguinte
            issued = self.issue_mask(c)
            nx = self.rec(nxt)
            if not self.mispredict(c):
                if [bool(v) for v in nx["ex"]["valid"]] != issued:
                    raise ValueError(f"{self.name} ciclo {c}: ex_valid({nxt}) ≠ issue_valid({c})")
                for i in range(LANES):
                    if issued[i] and (nx["x_exec"]["rs1_value"][i] != f["rs1_value"][i]
                                      or nx["x_exec"]["rs2_value"][i] != f["rs2_value"][i]):
                        raise ValueError(f"{self.name} ciclo {c} L{i}: operandos em EX({nxt}) ≠ mux({c})")
