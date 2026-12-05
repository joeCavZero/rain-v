"""TracePlayer: estados por ciclo (quem está em cada estágio) a partir de um traço validado.

Modelo (conferido contra o próprio traço a cada ciclo — divergência gera
``TraceModelError``, nunca um valor inventado):

* Fetch no ciclo c: se ``fetch.enable``, o grupo começa em ``fetch.pc`` e
  vai até o slot previsto tomado (``fetch.predicted_taken``), inclusive.
* Fila no ciclo c+1: se houve ``branch.mispredict`` em c, vazia (flush);
  senão, fila(c) sem as ``issue.valid`` entradas emitidas, mais o grupo de
  Fetch de c. Tamanho conferido com ``queue.occupancy``; PCs das 4 primeiras
  conferidos com ``window.pc``.
* Execute em c+1: as emitidas em c, lanes 0..k-1 (nada após mispredict).
  Conferido com ``ex.valid``/``ex.pc``.
* Memory/Writeback em c+1: as lanes de Execute em c que não estão em
  ``branch.kill_mask``. Conferido com ``mem.valid``/``mem.pc``.

Cada instrução em voo recebe um identificador estável ``"<PC>@<ciclo de fetch>"``.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from rainv.trace import LANES, MISSING, Trace
from rainv.utils.rv32 import Instr, decode


class TraceModelError(RuntimeError):
    pass


@dataclass
class CycleState:
    cycle: int
    fetch: list[str] = field(default_factory=list)  # por slot (lane)
    queue: list[str] = field(default_factory=list)  # head primeiro
    exec: list[str | None] = field(default_factory=lambda: [None] * LANES)
    memwb: list[str | None] = field(default_factory=lambda: [None] * LANES)

    @property
    def window(self) -> list[str]:
        return self.queue[:LANES]

    def where(self, uid: str) -> tuple[str, int] | None:
        for stage in ("fetch", "queue", "exec", "memwb"):
            slots = getattr(self, stage)
            if uid in slots:
                return stage, slots.index(uid)
        return None

    def uids(self) -> set[str]:
        return {u for s in (self.fetch, self.queue, self.exec, self.memwb) for u in s if u}


def uid_pc(uid: str) -> int:
    return int(uid.split("@")[0], 16)


class TracePlayer:
    def __init__(self, trace: Trace):
        self.trace = trace
        self._rom = trace.rom()
        self.states: dict[int, CycleState] = {}
        self._build()

    # ---- consultas -----------------------------------------------------
    def state(self, cycle: int) -> CycleState:
        if cycle not in self.states:
            raise KeyError(f"ciclo {cycle} fora do traço")
        return self.states[cycle]

    def instr(self, uid_or_pc) -> Instr:
        pc = uid_pc(uid_or_pc) if isinstance(uid_or_pc, str) else uid_or_pc
        if pc not in self._rom:
            raise TraceModelError(f"PC 0x{pc:X} fora da ROM gravada no traço")
        return decode(self._rom[pc], pc)

    def get(self, cycle: int, path: str):
        value = self.trace.get(cycle, path)
        if value is MISSING:
            raise TraceModelError(f"campo {path} ausente no ciclo {cycle}")
        return value

    def issued(self, cycle: int) -> list[str]:
        valid = self.get(cycle, "issue.valid")
        return [u for u, v in zip(self.state(cycle).window, valid) if v]

    def first_blocked_lane(self, cycle: int) -> int | None:
        """Primeira lane válida da janela que não foi emitida (o bloqueio in-order)."""
        st = self.state(cycle)
        valid = self.get(cycle, "issue.valid")
        for lane in range(len(st.window)):
            if not valid[lane]:
                return lane
        return None

    def raw_producer(self, cycle: int, lane: int) -> tuple[int, int] | None:
        """(lane produtora, registrador) da dependência RAW de ``lane`` dentro
        da janela — só se ``issue.raw_group`` marca a lane. Decodificado da ROM."""
        if not self.get(cycle, "issue.raw_group")[lane]:
            return None
        window = self.state(cycle).window
        consumer = self.instr(window[lane])
        for older in range(lane - 1, -1, -1):
            w = self.instr(window[older]).writes
            if w is not None and w in consumer.reads:
                return older, w
        raise TraceModelError(f"ciclo {cycle}: raw_group marca a lane {lane} mas nenhum produtor na janela")

    def register_writes(self, cycle: int) -> dict[int, int]:
        """Escritas no banco feitas na borda que ENCERRA ``cycle`` (rd -> valor; x0 ignorado)."""
        en = self.get(cycle, "wb.write_enable")
        rd = self.get(cycle, "wb.rd")
        data = self.get(cycle, "wb.data")
        out = {}
        for lane in range(LANES):  # ordem crescente: a lane mais nova prevalece (register_bank.v:39-42)
            if en[lane] and rd[lane]:
                out[rd[lane]] = data[lane]
        return out

    # ---- construção ----------------------------------------------------
    def _fetch_group(self, c: int) -> list[str]:
        if not self.get(c, "fetch.enable"):
            return []
        pc = self.get(c, "fetch.pc")
        taken = self.get(c, "fetch.predicted_taken")
        group = []
        for slot in range(LANES):
            group.append(f"{pc + 4 * slot:02X}@{c}")
            if taken[slot]:
                break
        return group

    def _check(self, c: int, st: CycleState) -> None:
        occ = self.get(c, "queue.occupancy")
        if len(st.queue) != occ:
            raise TraceModelError(f"ciclo {c}: fila modelada com {len(st.queue)}, traço diz {occ}")
        wv, wpc = self.get(c, "window.valid"), self.get(c, "window.pc")
        for lane in range(LANES):
            has = lane < len(st.queue)
            if bool(wv[lane]) != has or (has and uid_pc(st.queue[lane]) != wpc[lane]):
                raise TraceModelError(f"ciclo {c}: janela lane {lane} diverge do traço")
        for stage, prefix in (("exec", "ex"), ("memwb", "mem")):
            v, pcs = self.get(c, f"{prefix}.valid"), self.get(c, f"{prefix}.pc")
            slots = getattr(st, stage)
            for lane in range(LANES):
                if bool(v[lane]) != (slots[lane] is not None) or (slots[lane] and uid_pc(slots[lane]) != pcs[lane]):
                    raise TraceModelError(f"ciclo {c}: {stage} lane {lane} diverge do traço")

    def _build(self) -> None:
        t = self.trace
        st = CycleState(t.first_cycle)
        if self.get(t.first_cycle, "queue.occupancy") or any(self.get(t.first_cycle, "ex.valid")):
            raise TraceModelError("o traço precisa começar com o pipeline vazio (ciclo 0 após o reset)")
        st.fetch = self._fetch_group(t.first_cycle)
        self._check(t.first_cycle, st)
        self.states[t.first_cycle] = st
        for c in range(t.first_cycle, t.last_cycle):
            prev = self.states[c]
            nxt = CycleState(c + 1)
            flush = bool(self.get(c, "branch.mispredict"))
            issued = self.issued(c)
            kill = self.get(c, "branch.kill_mask")
            nxt.memwb = [u if (u and not kill[i]) else None for i, u in enumerate(prev.exec)]
            if not flush:
                nxt.exec = issued + [None] * (LANES - len(issued))
                nxt.queue = prev.queue[len(issued):] + prev.fetch
            nxt.fetch = self._fetch_group(c + 1)
            self._check(c + 1, nxt)
            self.states[c + 1] = nxt
