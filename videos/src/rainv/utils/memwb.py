"""Memory/Writeback, RAM de dados e aposentadoria nos traços do EP06.

Dois traços, cada um com a sua origem (nunca misturados):

* ``t1_memory_writeback.json`` — T1 (ROM de ``tests/central_processing_unit_tb.v``), tracer
  ``+frontend +decode +execute +forward +memory``; os grupos comuns são idênticos a
  ``t1_forwarding.json``; o T1 não tem load nem store (usado na aposentadoria);
* ``t2_memory_writeback.json`` — T2, programa ``hazards`` (``inputs/cpu/hazards.hex``), mesmo
  tracer; conferido contra ``hazards.trace.hex``/``hazards.state.hex`` (``--check-program``).

``x_memwb`` traz, por lane, o registrador EX/MEM (``mem_read``/``mem_write``/``funct3``/
``store_data``/``wb_sel``), as saídas das 4 ``load_store_unit``, o ``safe_prefix``, os pedidos
e stores que chegam à RAM, ``address_valid``, o estágio 0 de cada porta de leitura (a palavra
da RAM antes do bypass), ``raw_words`` (o que a porta devolve), ``load_result``,
``out_of_range``, a ``exception_mask`` do writeback e ``perf_retired``; ``x_bypass`` os 6
acertos store→load (``memory_4wide.v:60-62``); ``x_ram`` as palavras não nulas da RAM
(classe **observado**).

Atenção: a RAM do RTL **não tem reset** (``memory_4wide.v:15``); o tracer zera as 256
palavras antes do programa, como ``tests/cpu_program_tb.v:67``. "RAM = 0" no início é
condição do banco de testes, não do hardware.

O que este módulo recalcula (classe **derivado**) é conferido contra o observado; uma
divergência levanta ``ValueError``:

* a ``load_store_unit`` (``load_store_unit.v:27-85``): endereço alinhado, máscara e palavra da
  store, ``access_valid``, ``misaligned``, ``illegal_op`` — com ``mem_read/mem_write`` já
  mascarados por ``lane_valid`` (``memory_subsystem_4wide.v:50-51``);
* ``address_valid`` (``memory_4wide.v:36-38``), ``raw_requests = access_valid & lane_valid``,
  ``lane_fault`` → ``safe_prefix`` → ``requests``/``stores``/``out_of_range``
  (``memory_subsystem_4wide.v:63-80, 100``); o árbitro não arbitra
  (``memory_arbiter.v:26-28``: ``grant = request_valid``);
* a porta de leitura de cada lane (``memory_4wide.v:57-70``): estágio 0 = RAM do ciclo; cada
  lane mais antiga, em ordem crescente, que faz store válida no mesmo endereço substitui os
  bytes habilitados; lane sem pedido lê 0; os 6 ``hit`` têm de dar ``x_bypass``;
* ``load_result`` (``load_store_unit.v:44-48`` e ``memory_subsystem_4wide.v:60-61``);
* a RAM do ciclo seguinte = RAM + stores do ciclo aplicadas da lane 0 à 3 (a mais jovem
  vence por byte; ``memory_4wide.v:75-85``);
* o writeback (``writeback_unit.v:29-38``): o dado escolhido por ``wb_sel`` (0/2/3 → o
  resultado de Execute, que no RTL entra nas três portas; 1 → ``load_result``;
  ``central_processing_unit.v:288-289``) tem de dar ``wb.data``; ``write_enable =
  valid & reg_write & ~exception & rd ≠ x0`` tem de dar ``wb.write_enable``;
* aposentadoria: ``retire.valid = mem.valid`` e ``retire.pc = mem.pc``
  (``central_processing_unit.v:293-294``); ``perf_retired(c+1) = perf_retired(c) +
  popcount(retire.valid(c))`` (linha 324).

Listas ``[L0, L1, L2, L3]`` (L0 = mais antiga).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from rainv.utils import rv32
from rainv.utils.execute import LANES, MASK32, WB_SEL
from rainv.utils.forwarding import ForwardingTrace, asm_hex

DATA_DIR = Path(__file__).resolve().parents[3] / "data"
T1 = DATA_DIR / "t1_memory_writeback.json"
T2 = DATA_DIR / "t2_memory_writeback.json"
RAM_WORDS = 256
BYPASS_PAIRS = [(1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2)]
LOAD_F3 = {0, 1, 2, 4, 5}
STORE_F3 = {0, 1, 2}

PROVENANCE = {
    "mem_lane": "observado", "address": "observado (conferido)", "byte_mask": "observado (conferido)",
    "store_word": "observado (conferido)", "request": "observado (conferido)", "store": "observado (conferido)",
    "ram_word": "observado (conferido)", "read_word": "observado (conferido)", "bypass": "observado (conferido)",
    "load_result": "observado (conferido)", "ram": "observado (conferido)", "wb_data": "observado (conferido)",
    "write_enable": "observado (conferido)", "retire": "observado (conferido)",
    "perf_retired": "observado (conferido)", "no_write_reason": "derivado", "ghost": "derivado",
}


def lsu(address: int, store_data: int, raw_word: int, funct3: int, rd: bool, wr: bool) -> dict:
    """``load_store_unit.v:27-85`` (entradas ``mem_read``/``mem_write`` já mascaradas pela lane)."""
    out = {"aligned": address & ~3 & MASK32, "store_word": 0, "mask": 0, "load": 0,
           "access_valid": False, "misaligned": False, "illegal": False}
    ok = False
    off = address & 3
    shifted = (raw_word >> (off * 8)) & MASK32
    byte, half = shifted & 0xFF, shifted & 0xFFFF
    if rd and wr:
        out["illegal"] = True
    elif rd:
        if funct3 in LOAD_F3:
            ok = True
            out["load"] = {0: (byte | (0xFFFFFF00 if byte & 0x80 else 0)),
                           1: (half | (0xFFFF0000 if half & 0x8000 else 0)),
                           2: raw_word, 4: byte, 5: half}[funct3]
            if funct3 in (1, 5) and address & 1:
                out["misaligned"] = True
            if funct3 == 2 and off:
                out["misaligned"] = True
        else:
            out["illegal"] = True
    elif wr:
        if funct3 in STORE_F3:
            ok = True
            if funct3 == 0:
                out["mask"] = (0b0001 << off) & 0xF
                out["store_word"] = ((store_data & 0xFF) << (off * 8)) & MASK32
            elif funct3 == 1:
                out["mask"] = (0b0011 << off) & 0xF
                out["store_word"] = ((store_data & 0xFFFF) << (off * 8)) & MASK32
            else:
                out["mask"] = 0xF
                out["store_word"] = store_data
            if funct3 == 1 and address & 1:
                out["misaligned"] = True
            if funct3 == 2 and off:
                out["misaligned"] = True
        else:
            out["illegal"] = True
    out["access_valid"] = bool((rd or wr) and ok and not out["misaligned"] and not out["illegal"])
    if not out["access_valid"]:
        out["mask"], out["store_word"], out["load"] = 0, 0, 0
    return out


def merge_bytes(word: int, data: int, mask: int) -> int:
    """Substitui em ``word`` os bytes de ``data`` habilitados em ``mask`` (bit b = byte b)."""
    for b in range(4):
        if (mask >> b) & 1:
            word = (word & ~(0xFF << (8 * b))) | (data & (0xFF << (8 * b)))
    return word & MASK32


@dataclass(frozen=True)
class MemLane:
    lane: int
    valid: bool                # mem_valid (sobreviveu a Execute)
    pc: int                    # mem_pc (registrado mesmo em lane inválida)
    text: str
    kind: str                  # alu | load | store | branch | jump | upper | illegal
    mem_read: bool
    mem_write: bool
    result: int                # resultado de Execute (mem_result); para load/store, o endereço
    address: int               # endereço alinhado que vai à RAM
    store_data: int
    byte_mask: int
    request: bool              # pedido que chega à RAM
    store: bool                # escrita que a RAM aplica na borda
    ram_word: int              # palavra da RAM antes do bypass (estágio 0)
    read_word: int             # o que a porta devolve (0 sem pedido)
    load_result: int
    wb_sel: int
    source: str                # ALU | load | PC+4 | imediato
    rd: int
    reg_write: bool
    exception: bool
    data: int                  # dado escolhido no writeback
    write_enable: bool
    retire: bool

    @property
    def no_write_reason(self) -> str | None:
        """Por que a lane não escreve registrador (None se escreve)."""
        if self.write_enable:
            return None
        if not self.valid:
            return "inválida"
        if self.exception:
            return "erro de acesso"
        if not self.reg_write:
            return {"store": "store", "branch": "desvio"}.get(self.kind, "não escreve")
        if self.rd == 0:
            return "rd = x0"
        raise ValueError(f"{self.pc:#x}: sem escrita e sem motivo")


@dataclass(frozen=True)
class BypassStage:
    label: str                 # "RAM" ou "L<o>"
    word: int                  # palavra depois deste estágio
    hit: bool


class MemWBTrace(ForwardingTrace):
    """Forwarding (EP05) + Memory/Writeback, RAM completa e aposentadoria (EP06)."""

    def __init__(self, path: Path = T2):
        super().__init__(path)
        for rec in self.doc["cycles"]:
            for g in ("x_memwb", "x_bypass", "x_ram"):
                if g not in rec:
                    raise ValueError(f"{path.name}: ciclo {rec['cycle']} sem o grupo {g} (gere com --memory)")
        for c in self.cycles:
            self._check_memwb(c)

    # ---- texto -----------------------------------------------------------------------
    def text(self, pc: int) -> str:
        if pc not in self.rom:
            return "?"
        i = self.instr(pc)
        if i.mnemonic == "addi" and i.rd == 0 and i.rs1 == 0 and i.imm == 0:
            return "nop"
        if i.kind in ("branch",) or i.mnemonic == "jal":
            return self.asm(pc)
        return asm_hex(i)

    # ---- RAM -------------------------------------------------------------------------
    def ram(self, c: int) -> list[int]:
        words = [0] * RAM_WORDS
        for addr, v in self.rec(c)["x_ram"]:
            if v is None:
                raise ValueError(f"{self.name} ciclo {c}: RAM[{addr:#x}] desconhecida")
            words[addr // 4] = v
        return words

    def ram_at(self, c: int, addr: int) -> int:
        if addr % 4 or not 0 <= addr // 4 < RAM_WORDS:
            raise ValueError(f"endereço {addr:#x} fora da RAM ou desalinhado")
        return self.ram(c)[addr // 4]

    # ---- lanes de Memory/Writeback ------------------------------------------------------
    def _x(self, c: int) -> dict:
        return self.rec(c)["x_memwb"]

    def memwb(self, c: int) -> list[MemLane]:
        r = self.rec(c)
        m, x, xm, wb = r["mem"], r["x_memwb"], r["x_mem"], r["wb"]
        out = []
        for i in range(LANES):
            pc = m["pc"][i]
            kind = self.instr(pc).kind if pc in self.rom else "?"
            ws = x["wb_sel"][i]
            out.append(MemLane(
                lane=i, valid=bool(m["valid"][i]), pc=pc, text=self.text(pc) if pc is not None else "?", kind=kind,
                mem_read=bool(x["mem_read"][i]), mem_write=bool(x["mem_write"][i]),
                result=xm["result"][i], address=x["address"][i],
                store_data=x["store_data"][i], byte_mask=x["byte_mask"][i], request=bool(x["request"][i]),
                store=bool(x["store"][i]), ram_word=x["ram_word"][i], read_word=x["read_word"][i],
                load_result=x["load_result"][i], wb_sel=ws, source=WB_SEL.get(ws, "?"), rd=wb["rd"][i],
                reg_write=bool(xm["reg_write"][i]), exception=bool(x["exception"][i]), data=wb["data"][i],
                write_enable=bool(wb["write_enable"][i]), retire=bool(r["retire"]["valid"][i])))
        return out

    def lane(self, c: int, pc: int) -> MemLane:
        """A lane válida de Memory/Writeback que contém ``pc`` no ciclo ``c``."""
        for ln in self.memwb(c):
            if ln.valid and ln.pc == pc:
                return ln
        raise ValueError(f"ciclo {c}: {pc:#x} não está em Memory/Writeback")

    def requests(self, c: int) -> list[bool]:
        return [bool(v) for v in self._x(c)["request"]]

    def max_requests(self) -> int:
        return max(sum(self.requests(c)) for c in self.cycles)

    def bypass_hits(self, c: int) -> dict[tuple[int, int], bool]:
        return {(b["lane"], b["older"]): bool(b["hit"]) for b in self.rec(c)["x_bypass"]}

    def bypass_chain(self, c: int, lane: int) -> list[BypassStage]:
        """A cadeia da porta de leitura ``lane``: RAM e, em ordem, cada lane mais antiga."""
        x = self._x(c)
        hits = self.bypass_hits(c)
        word = x["ram_word"][lane]
        out = [BypassStage("RAM", word, False)]
        for o in range(lane):
            h = hits[(lane, o)]
            if h:
                word = merge_bytes(word, x["store_word"][o], x["byte_mask"][o])
            out.append(BypassStage(f"L{o}", word, h))
        return out

    # ---- aposentadoria ------------------------------------------------------------------
    def retire(self, c: int) -> list[bool]:
        return [bool(v) for v in self.rec(c)["retire"]["valid"]]

    def retire_count(self, c: int) -> int:
        return sum(self.retire(c))

    def perf_retired(self, c: int) -> int:
        return self._x(c)["perf_retired"]

    def retired_total(self) -> int:
        return sum(self.retire_count(c) for c in self.cycles)

    def write_total(self) -> int:
        return sum(len(self.writes(c)) for c in self.cycles)

    def retired_pcs(self) -> list[tuple[int, int, int]]:
        """``(ciclo, lane, pc)`` de toda aposentadoria, em ordem de ciclo e lane."""
        return [(c, ln.lane, ln.pc) for c in self.cycles for ln in self.memwb(c) if ln.retire]

    def ghosts(self, c: int) -> list[int]:
        """Lanes que estão em Mem/WB com ``valid = 0`` porque foram anuladas em Execute no ciclo anterior."""
        p = c - 1
        if p not in self.cycles:
            return []
        ex_valid, kill = self.ex_valid(p), self.kill_mask(p)
        return [i for i in range(LANES) if ex_valid[i] and kill[i]]

    # ---- conferências ------------------------------------------------------------------
    def _check_memwb(self, c: int) -> None:
        r = self.rec(c)
        x, m, xm, wb = r["x_memwb"], r["mem"], r["x_mem"], r["wb"]
        valid = [bool(v) for v in m["valid"]]
        known = all(v is not None for key in ("mem_read", "mem_write", "funct3", "store_data", "wb_sel")
                    for v in x[key]) and all(v is not None for v in xm["result"])
        if not known:
            # ciclos logo após o reset: EX/MEM ainda sem valor; nada pode pedir nem escrever
            if any(valid) or any(r["wb"]["write_enable"]) or any(x["request"]):
                raise ValueError(f"{self.name} ciclo {c}: lane válida com EX/MEM desconhecido")
            return
        ram = self.ram(c)
        lsus = []
        for i in range(LANES):
            rd_i = x["mem_read"][i] and valid[i]
            wr_i = x["mem_write"][i] and valid[i]
            lsus.append(lsu(xm["result"][i], x["store_data"][i], x["read_word"][i], x["funct3"][i], rd_i, wr_i))
        name = self.name
        for i, o in enumerate(lsus):
            for key, obs in (("aligned", "address"), ("mask", "byte_mask"), ("store_word", "store_word"),
                             ("access_valid", "access_valid"), ("misaligned", "misaligned"),
                             ("illegal", "illegal_op")):
                if o[key] != x[obs][i]:
                    raise ValueError(f"{name} ciclo {c} L{i}: LSU {obs} {x[obs][i]} ≠ recalculado {o[key]}")
        addr_valid = [((x["address"][i] >> 2) < RAM_WORDS) and x["address"][i] % 4 == 0 for i in range(LANES)]
        if addr_valid != [bool(v) for v in x["address_valid"]]:
            raise ValueError(f"{name} ciclo {c}: address_valid ≠ alinhado & < {RAM_WORDS} palavras")
        raw = [bool(x["access_valid"][i] and valid[i]) for i in range(LANES)]
        fault = [bool((valid[i] and (x["misaligned"][i] or x["illegal_op"][i])) or (raw[i] and not addr_valid[i]))
                 for i in range(LANES)]
        prefix, older = [], False
        for i in range(LANES):
            prefix.append(not older)
            older = older or fault[i]
        if prefix != [bool(v) for v in x["safe_prefix"]]:
            raise ValueError(f"{name} ciclo {c}: safe_prefix ≠ lanes antes da primeira com erro")
        req = [raw[i] and prefix[i] for i in range(LANES)]
        sto = [req[i] and bool(x["mem_write"][i]) for i in range(LANES)]
        if req != self.requests(c) or sto != [bool(v) for v in x["store"]]:
            raise ValueError(f"{name} ciclo {c}: requests/stores ≠ access_valid & lane_valid & safe_prefix")
        oor = [raw[i] and not addr_valid[i] for i in range(LANES)]
        if oor != [bool(v) for v in x["out_of_range"]]:
            raise ValueError(f"{name} ciclo {c}: out_of_range ≠ pedido & ~address_valid")
        # portas de leitura: estágio 0 = RAM; bypass só de lanes mais antigas, em ordem crescente
        hits = self.bypass_hits(c)
        for lane in range(LANES):
            if addr_valid[lane]:
                stage0 = ram[x["address"][lane] >> 2]
                if stage0 != x["ram_word"][lane]:
                    raise ValueError(f"{name} ciclo {c} L{lane}: estágio 0 ≠ RAM[{x['address'][lane]:#x}]")
            word = x["ram_word"][lane]
            for o in range(lane):
                hit = sto[o] and addr_valid[o] and x["address"][o] == x["address"][lane]
                if hit != hits[(lane, o)]:
                    raise ValueError(f"{name} ciclo {c}: bypass L{lane}←L{o} ≠ store válida no mesmo endereço")
                if hit:
                    word = merge_bytes(word, x["store_word"][o], x["byte_mask"][o])
            reading = req[lane] and addr_valid[lane]
            if (word if reading else 0) != x["read_word"][lane]:
                raise ValueError(f"{name} ciclo {c} L{lane}: porta de leitura ≠ cadeia de bypass")
            load_valid = reading and bool(x["mem_read"][lane])
            expect = lsus[lane]["load"] if load_valid else 0
            if expect != x["load_result"][lane]:
                raise ValueError(f"{name} ciclo {c} L{lane}: load_result ≠ formatação da LSU")
        # writeback
        for i in range(LANES):
            exc = bool((x["misaligned"][i] or x["illegal_op"][i] or x["out_of_range"][i])
                       and (x["mem_read"][i] or x["mem_write"][i]))
            if exc != bool(x["exception"][i]):
                raise ValueError(f"{name} ciclo {c} L{i}: exception_mask ≠ (erro) & (load | store)")
            data = x["load_result"][i] if x["wb_sel"][i] == 1 else xm["result"][i]
            if data != wb["data"][i]:
                raise ValueError(f"{name} ciclo {c} L{i}: wb.data ≠ seleção wb_sel {x['wb_sel'][i]}")
            we = bool(valid[i] and xm["reg_write"][i] and not exc and wb["rd"][i] != 0)
            if we != bool(wb["write_enable"][i]):
                raise ValueError(f"{name} ciclo {c} L{i}: write_enable ≠ válida & reg_write & ~erro & rd ≠ x0")
            if valid[i]:
                ins = self.instr(m["pc"][i])
                if bool(x["mem_read"][i]) != (ins.kind == "load") or bool(x["mem_write"][i]) != (ins.kind == "store"):
                    raise ValueError(f"{name} ciclo {c} L{i}: mem_read/mem_write ≠ instrução {ins.text()}")
                if wb["rd"][i] != (ins.rd if ins.rd is not None else wb["rd"][i]):
                    raise ValueError(f"{name} ciclo {c} L{i}: rd ≠ instrução")
        # aposentadoria
        if self.retire(c) != valid or [r["retire"]["pc"][i] for i in range(LANES)] != list(m["pc"]):
            raise ValueError(f"{name} ciclo {c}: retire ≠ mem_valid / mem_pc")
        nxt = c + 1
        if nxt in self.cycles:
            after = list(ram)
            for i in range(LANES):
                if sto[i] and addr_valid[i]:
                    k = x["address"][i] >> 2
                    after[k] = merge_bytes(after[k], x["store_word"][i], x["byte_mask"][i])
            if after != self.ram(nxt):
                raise ValueError(f"{name} ciclo {c}: RAM do ciclo {nxt} ≠ RAM + stores da borda (L0 → L3)")
            if self.perf_retired(nxt) != self.perf_retired(c) + sum(valid):
                raise ValueError(f"{name} ciclo {c}: perf_retired({nxt}) ≠ perf_retired({c}) + aposentadas")
