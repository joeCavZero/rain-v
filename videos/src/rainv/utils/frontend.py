"""Leitura do front-end no traço (``videos/data/t1_frontend.json``) para o EP02.

Tudo aqui vem dos grupos padrão e ``x_*`` do traço (classe **observado**),
exceto o que estas funções calculam a partir deles (classe **derivado**):

* quais células da fila estão ocupadas (intervalo circular ``head``…``head +
  ocupação − 1``); o ``storage`` guarda lixo antigo nas demais;
* "vagas" = 8 − ocupação;
* texto de uma instrução (desmontagem da palavra da ROM; alvo = PC + imediato);
* índices ``PC[5:2]`` (BTB) e ``PC[7:2]`` (contador) e a tag ``PC[31:6]``.

Convenção de tempo (visual-style §7, M7): os valores de um ciclo *c* são os
que estão na tela durante *c*; ``push``/``pop``/treino de *c* são aplicados
no tique que encerra *c* e aparecem a partir de *c + 1*.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rainv.trace import Trace
from rainv.utils import rv32

DATA = Path(__file__).resolve().parents[3] / "data" / "t1_frontend.json"
QUEUE_DEPTH = 8
BTB_ENTRIES = 16
BP_ENTRIES = 64
KIND_NAMES = {0: "condicional", 1: "JAL", 2: "JALR"}

PROVENANCE = {
    "fetch_pc": "observado", "slot_pc": "derivado", "slot_word": "observado", "instr_text": "derivado",
    "queue_occupancy": "observado", "queue_head": "observado", "queue_tail": "observado",
    "queue_push_amount": "observado", "queue_pop_amount": "observado", "queue_entry": "observado",
    "queue_cell_valid": "derivado", "queue_free": "derivado",
    "btb_hit": "observado", "counter_taken": "observado", "slot_taken": "observado", "keep": "observado",
    "push_mask": "observado", "pc_load": "observado",
    "btb_entry": "observado", "btb_index": "derivado", "btb_tag": "derivado", "bp_index": "derivado",
    "counter_state": "observado", "train_event": "observado",
}


def btb_index(pc: int) -> int:
    return (pc >> 2) & (BTB_ENTRIES - 1)


def btb_tag(pc: int) -> int:
    return pc >> 6


def bp_index(pc: int) -> int:
    return (pc >> 2) & (BP_ENTRIES - 1)


def bits(lanes: list[bool]) -> str:
    """[L0..L3] → "0011" (lane 3 à esquerda, como nos documentos)."""
    return "".join("1" if b else "0" for b in reversed(lanes))


@dataclass(frozen=True)
class Slot:
    lane: int
    pc: int
    word: int
    valid: bool
    btb_hit: bool
    btb_target: int
    btb_kind: int | None
    counter_taken: bool
    taken: bool  # slot_taken
    kept: bool  # keep_slots
    pushed: bool  # entra na fila na borda que encerra o ciclo


@dataclass(frozen=True)
class Entry:
    cell: int
    pc: int
    word: int
    predicted_taken: bool
    predicted_target: int


@dataclass(frozen=True)
class TrainEvent:
    cycle: int  # ciclo em que o desvio é resolvido; a escrita vale a partir de cycle + 1
    lane: int
    pc: int
    taken: bool
    predicted_taken: bool
    counter_before: int
    counter_after: int
    btb_write: bool
    btb_target: int | None


class FrontEndTrace:
    def __init__(self, path: Path = DATA):
        self.trace = Trace.load(path)
        self.doc = self.trace.doc
        self.rom = {w["pc"]: w["word"] for w in self.doc["program"]}
        for rec in self.doc["cycles"]:
            for g in ("x_fetch", "x_queue", "x_train", "x_predictor", "x_btb"):
                if g not in rec:
                    raise ValueError(f"{path.name}: ciclo {rec['cycle']} sem o grupo {g} (gere com --frontend)")

    def rec(self, c: int) -> dict:
        return self.trace.cycle(c)

    # ---- instruções -------------------------------------------------------------
    def instr(self, pc: int) -> rv32.Instr:
        return rv32.decode(self.rom[pc], pc)

    def asm(self, pc: int) -> str:
        """Texto da instrução como na ROM: ``nop`` para addi x0,x0,0; alvos absolutos em desvios."""
        i = self.instr(pc)
        if i.mnemonic == "addi" and i.rd == 0 and i.rs1 == 0 and i.imm == 0:
            return "nop"
        if i.kind == "branch":
            return f"{i.mnemonic} x{i.rs1}, x{i.rs2}, 0x{pc + i.imm:02X}"
        if i.mnemonic == "jal":
            return f"jal x{i.rd}, 0x{pc + i.imm:02X}"
        return i.text()

    def mnemonic(self, pc: int) -> str:
        return self.asm(pc).split()[0]

    # ---- busca --------------------------------------------------------------------
    def fetch_pc(self, c: int) -> int:
        return self.rec(c)["fetch"]["pc"]

    def fetch_enable(self, c: int) -> bool:
        return self.rec(c)["fetch"]["enable"]

    def slots(self, c: int) -> list[Slot]:
        r, f = self.rec(c), self.rec(c)["x_fetch"]
        pc0 = r["fetch"]["pc"]
        out = []
        for g in range(4):
            pc = pc0 + 4 * g
            out.append(Slot(g, pc, self.rom.get(pc, 0x13), f["slot_valid"][g], f["btb_hit"][g],
                            f["btb_target"][g], f["btb_kind"][g], f["counter_taken"][g], f["slot_taken"][g],
                            f["keep"][g], f["push"][g]))
        return out

    def push_mask(self, c: int) -> str:
        return bits(self.rec(c)["x_fetch"]["push"])

    def predicted_mask(self, c: int) -> str:
        return bits(self.rec(c)["fetch"]["predicted_taken"])

    def pc_load(self, c: int) -> tuple[bool, int]:
        f = self.rec(c)["x_fetch"]
        return f["pc_load"], f["pc_load_value"]

    # ---- fila ---------------------------------------------------------------------
    def occupancy(self, c: int) -> int:
        return self.rec(c)["queue"]["occupancy"]

    def pointers(self, c: int) -> tuple[int, int]:
        q = self.rec(c)["x_queue"]
        return q["head"], q["tail"]

    def push_pop(self, c: int) -> tuple[int, int]:
        q = self.rec(c)["x_queue"]
        return q["push_amount"], q["pop_amount"]

    def can_push(self, c: int) -> bool:
        return self.rec(c)["x_queue"]["can_push"]

    def valid_cells(self, c: int) -> list[int]:
        """Células ocupadas em ordem de idade (mais antiga primeiro) — derivado."""
        head, _ = self.pointers(c)
        return [(head + i) % QUEUE_DEPTH for i in range(self.occupancy(c))]

    def entries(self, c: int) -> list[Entry]:
        """Só as entradas válidas (o resto do ``storage`` é lixo antigo e nunca é mostrado)."""
        raw = self.rec(c)["x_queue"]["entries"]
        out = []
        for k in self.valid_cells(c):
            e = raw[k]
            if e["pc"] is None:
                raise ValueError(f"ciclo {c}: célula {k} ocupada com PC indefinido")
            out.append(Entry(k, e["pc"], e["word"], e["predicted_taken"], e["predicted_target"]))
        return out

    def window(self, c: int) -> list[int | None]:
        r = self.rec(c)["window"]
        return [pc if v else None for pc, v in zip(r["pc"], r["valid"])]

    # ---- preditor -----------------------------------------------------------------
    def counter(self, c: int, pc: int) -> int:
        return self.rec(c)["x_predictor"]["counters"][bp_index(pc)]

    def btb_row(self, c: int, index: int) -> dict:
        b = self.rec(c)["x_btb"]
        valid = b["valid"][index]
        return {"index": index, "valid": valid, "tag": b["tag"][index] if valid else None,
                "target": b["target"][index] if valid else None, "kind": b["kind"][index] if valid else None}

    def train_events(self, pc: int | None = None) -> list[TrainEvent]:
        """Atualizações do contador observadas (``x_train.predictor_update``), em ordem de ciclo."""
        out = []
        cycles = [r["cycle"] for r in self.doc["cycles"]]
        for c in cycles[:-1]:
            t = self.rec(c)["x_train"]
            for g in range(4):
                if not t["predictor_update"][g] or (pc is not None and t["pc"][g] != pc):
                    continue
                lane_pc = t["pc"][g]
                before, after = self.counter(c, lane_pc), self.counter(c + 1, lane_pc)
                out.append(TrainEvent(c, g, lane_pc, t["taken"][g], self._predicted(c, g, lane_pc),
                                      before, after, t["btb_update"][g],
                                      t["target"][g] if t["btb_update"][g] else None))
        return out

    def _predicted(self, c: int, lane: int, pc: int) -> bool:
        """Previsão gravada na entrada da instrução resolvida na lane ``lane`` do ciclo ``c``.

        A emissão é em ordem e por prefixo: a lane *g* de EX no ciclo ``c`` é a
        posição *g* da janela do ciclo ``c − 1`` (a *g*-ésima entrada mais antiga).
        """
        ents = self.entries(c - 1)
        if lane >= len(ents) or ents[lane].pc != pc:
            raise ValueError(f"ciclo {c}: lane {lane} (0x{pc:X}) não corresponde à janela do ciclo {c - 1}")
        return ents[lane].predicted_taken
