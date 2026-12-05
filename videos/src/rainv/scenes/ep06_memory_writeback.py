"""EP06 — Memory e Writeback: o resultado vira estado.

Roteiro: docs/videos/episodes/06-memory-writeback.md (G3 em docs/AUDIT_G3_EP06.md)
Especificação visual: docs/videos/episodes/06-memory-writeback-visual.md
Dados: videos/data/t2_memory_writeback.json (T2, programa ``hazards``) e
videos/data/t1_memory_writeback.json (T1), ambos do tracer
``+frontend +decode +execute +forward +memory`` sobre o RTL 2d61cd6.

Cada ``scene_NN_*`` segue a linha do tempo absoluta da especificação (``self.tl.at(t)``).
Textos: só de ``CAPTIONS``/``LABELS`` (cópia literal do roteiro; ``tests/test_ep06.py``
confere). Valores técnicos (ciclos, PCs, endereços, registradores, valores, máscaras): só de
``MemWBTrace``, nenhum literal na classe da cena. ``_derive`` encontra cada caso no traço e
confere as afirmações do roteiro; ``_check_captions`` confere os números das legendas. Valores
registrados (RAM, banco, relógio) só mudam nos tiques (M7); RAM e banco são escritos na borda
que encerra o ciclo da escrita (M6).
"""

from __future__ import annotations

import numpy as np
from manim import DOWN, RIGHT, AnimationGroup, Create, FadeIn, FadeOut, VGroup, there_and_back
from manim import Scene

from rainv import layout, theme
from rainv.components.anim import CrossFade, later
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator
from rainv.components.decode import FOOTER_Y, ROW_Y, MaskColumn
from rainv.components.memwb import (BANK_CELL_W, BANK_LEFT, BANK_TOP, COL_X, BypassChain, MemWBView, RamBlock,
                                    RetireTimeline, WritebackMux, fmt)
from rainv.components.pipeline import PipelineMiniMap
from rainv.components.registers import RegisterFile
from rainv.components.verilog import VerilogPanel
from rainv.utils.memwb import T1, T2, MemWBTrace
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import styled
from rainv.utils.timing import Timeline

EPISODE = "06"

# Texto na tela — cópia literal do roteiro (chave = cena + letra).
CAPTIONS = {
    "01b": "EP 06 · Memory e Writeback: o resultado vira estado",
    "02a": "Execute já calculou o endereço: rs1 + imediato.",
    "02b": "Memory e Writeback são um só estágio.",
    "03a": "Load: a RAM devolve o dado, que vai para o registrador.",
    "03b": "Store: a RAM muda na borda; nenhum registrador é escrito.",
    "04a": "Quatro lanes, quatro portas: nenhum acesso espera por outro.",
    "04b": "Lane inválida não faz pedido: não lê nem escreve a RAM.",
    "05a": "No mesmo ciclo, o lw vê o sw da lane mais antiga.",
    "05b": "Nunca o de uma lane mais jovem: é a ordem do programa.",
    "05c": "Na borda: M[0x110] = 0x77 e x14 = 0x77.",
    "06a": "O writeback escolhe: resultado de Execute ou dado da memória.",
    "06b": "Escreve só se: válida, escreve registrador, sem erro e rd ≠ x0.",
    "07a": "Aposentar = sair válida de Memory/Writeback, sempre em ordem.",
    "07b": "Aposentadas ≠ escritas: 17 saíram, só 12 escreveram registrador.",
    "08a": "4 portas · ordem de programa · aposentadoria em ordem",
    "08b": "Próximo: um programa completo, ciclo a ciclo",
}
# Rótulos (linhas "Rótulos:" do roteiro; {campos} vêm do traço).
LABELS = {
    # cena 2
    "memwb": "Memory/Writeback", "exec": "de Execute", "address": "endereço", "store": "dado do store",
    "ram": "RAM de dados", "ram_note": "{n} de {total} palavras", "read": "lido", "wb": "para o banco",
    "we": "escreve?", "bank": "banco", "lanes": "L3…L0", "prog_t2": "programa hazards (T2)",
    # cena 3
    "src_mem": "memória", "src_exec": "Execute", "at_edge": "na borda", "why_store": "store", "why_x0": "rd = x0",
    # cena 4
    "observed": "observado no programa hazards: até {m} acessos por ciclo",
    # cena 5
    "no_reset": "zerada pelo banco de testes · o RTL não tem reset", "ram_word": "palavra da RAM",
    "older_store": "store da L{o} · mesmo endereço", "read_by": "lido pela L{r}",
    # cena 7
    "prog_t1": "programa T1", "cycle": "ciclo", "k_write": "aposenta e escreve", "k_nowrite": "aposenta sem escrever",
    "k_ghost": "anulada em Execute", "per_cycle": "por ciclo",
    "counter": "{r} aposentadas · {w} escritas · {n} ciclos",
}

# Geometria específica do EP06 (06-memory-writeback-visual.md §0); o resto vem de components/memwb.py.
PANEL_LEFT, PANEL_TOP = -6.4, -0.95
PANEL5_TOP = -0.65            # painel de 4 linhas (memory_4wide.v:59-62): mais alto, para não invadir R-CAP
NOTE_LEFT, NOTE_Y = -6.4, -1.15
CHAIN_LEFT = -6.4
MUX_LEFT = (-6.4, 0.4)
SUM_DY = 0.5                  # soma rs1 + imediato: meia lane abaixo da nota "endereço"
MASK_LEGEND_X = 3.7
LEGEND_LEFT, LEGEND_Y = -6.4, (-1.1, -1.55, -2.0)
RETIRE_PANEL_LEFT = 0.6
COUNTER_Y = -0.45
SWEEP_STEP = 0.3
MINIMAP_OUTRO_SCALE, MINIMAP_OUTRO_Y = 2.4, -0.3


def P(x, y):
    return np.array([x, y, 0.0])


class Ep06MemoryWriteback(Scene):
    def construct(self):
        self.t1, self.t2 = MemWBTrace(T1), MemWBTrace(T2)
        self._derive()
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        steps = [self.scene_01_abertura, self.scene_02_entrada, self.scene_03_load_store, self.scene_04_portas,
                 self.scene_05_mesmo_endereco, self.scene_06_writeback, self.scene_07_aposentadoria,
                 self.scene_08_encerramento]
        for n, step in enumerate(steps, start=1):
            with self.tl.scene_block(n):
                step()
        self.tl.save()

    # ------------------------------------------------------------------ dados
    def _derive(self):
        """Os casos de cada cena, achados no traço (06-memory-writeback.md, seções E e F)."""
        t1, t2 = self.t1, self.t2

        def only(c, pred):
            return [ln for ln in t2.memwb(c) if ln.valid and pred(ln)]

        # cenas 2–3: o 1º load que escreve, sozinho em Mem/WB; o endereço veio de Execute no ciclo anterior
        self.c_load = next(c for c in t2.cycles if len(only(c, lambda ln: True)) == 1
                           and only(c, lambda ln: ln.kind == "load" and ln.write_enable))
        self.load = only(self.c_load, lambda ln: True)[0]
        self.c_addr = self.c_load - 1
        ex = next(ln for ln in t2.ex_lanes(self.c_addr) if ln.valid and ln.pc == self.load.pc)
        if ex.alu_result != self.load.address or ex.a + ex.b != ex.alu_result:
            raise ValueError("cena 2: o endereço em Mem/WB não é rs1 + imediato calculado em Execute")
        self.addr_lane = ex
        # cena 3: o 1º store depois do load, no mesmo ciclo de uma escrita de ALU e de um nop (rd = x0)
        self.c_store = next(c for c in t2.cycles if c > self.c_load
                            and only(c, lambda ln: ln.kind == "store" and ln.store)
                            and only(c, lambda ln: ln.write_enable and ln.wb_sel != 1)
                            and only(c, lambda ln: ln.no_write_reason == "rd = x0"))
        self.store = only(self.c_store, lambda ln: ln.kind == "store")[0]
        # cena 4: o ciclo seguinte ao store, com uma lane vazia e um único pedido
        self.c_ports = self.c_store + 1
        if all(ln.valid for ln in t2.memwb(self.c_ports)) or sum(t2.requests(self.c_ports)) != 1:
            raise ValueError("cena 4: o ciclo depois do store deveria ter uma lane vazia e um pedido")
        self.max_req = t2.max_requests()
        if self.max_req >= 4:
            raise ValueError("cena 4: o rótulo diz que o traço não mostra 4 acessos")
        # cena 5: store e load no mesmo ciclo e endereço (bypass da lane mais antiga), com a RAM antiga ≠ dado
        self.c_sl, self.sl_load, self.sl_store = next(
            (c, r, o) for c in t2.cycles for (r, o), hit in t2.bypass_hits(c).items()
            if hit and t2.memwb(c)[r].valid and t2.memwb(c)[r].request and t2.memwb(c)[r].mem_read)
        st, ld = t2.memwb(self.c_sl)[self.sl_store], t2.memwb(self.c_sl)[self.sl_load]
        self.sl_addr = ld.address
        if ld.ram_word == ld.read_word or ld.read_word != st.store_data or ld.load_result != ld.read_word:
            raise ValueError("cena 5: o load deveria ler o store pelo bypass, não a RAM")
        if t2.ram_at(self.c_sl + 1, self.sl_addr) != st.store_data or ld.data != st.store_data:
            raise ValueError("cena 5: a borda deveria gravar o store e escrever o load")
        if any(t2.memwb(self.c_sl)[k].valid for k in range(self.sl_load + 1, 4)):
            raise ValueError("cena 5: lanes mais jovens que o load deveriam estar vazias")
        # cena 6: Mem/WB vazio no ciclo seguinte; depois, uma escrita de Execute e uma de memória
        self.c_gap, self.c_wb = self.c_sl + 1, self.c_sl + 2
        if any(ln.valid for ln in t2.memwb(self.c_gap)):
            raise ValueError("cena 6: o ciclo entre o par e o writeback deveria ter Mem/WB vazio")
        wb = only(self.c_wb, lambda ln: ln.write_enable)
        if sorted(ln.wb_sel for ln in wb) != [0, 1] or len(wb) != len(only(self.c_wb, lambda ln: True)):
            raise ValueError("cena 6: supõe uma escrita de Execute e uma de memória, ambas escritas")
        self.wb_lanes = wb
        # cena 7: aposentadoria do T1
        self.t1_cycles = t1.cycles
        self.retired, self.written = t1.retired_total(), t1.write_total()
        if t1.perf_retired(t1.cycles[-1]) + t1.retire_count(t1.cycles[-1]) != self.retired:
            raise ValueError("cena 7: perf_retired não confere com as aposentadorias")
        # recorte da RAM: todo endereço acessado no T2
        self.ram_addrs = sorted({ln.address for c in t2.cycles for ln in t2.memwb(c) if ln.request})
        self._check_captions()

    def _check_captions(self):
        """Os números das legendas (cópia do roteiro) são os do traço."""
        t2 = self.t2
        ld = t2.memwb(self.c_sl)[self.sl_load]
        v = t2.ram_at(self.c_sl + 1, self.sl_addr)
        expected = {
            "05a": f"o {t2.instr(ld.pc).mnemonic} vê o {t2.instr(t2.memwb(self.c_sl)[self.sl_store].pc).mnemonic}",
            "05c": f"M[0x{self.sl_addr:X}] = {fmt(v)} e x{ld.rd} = {fmt(t2.regfile(self.c_sl + 1)[ld.rd])}",
            "07b": f"{self.retired} saíram, só {self.written} escreveram",
        }
        for key, probe in expected.items():
            if probe not in CAPTIONS[key]:
                raise ValueError(f"legenda {key} não cita o traço: esperado {probe!r}")

    # ------------------------------------------------------------------ util
    def fade_all_except(self, *keep, run_time: float = 0.6):
        self.remove(*keep)
        self.add(*keep)
        return AnimationGroup(*[FadeOut(m, run_time=run_time) for m in self.mobjects if m not in keep])

    def panel(self, file: str, first: int, last: int, anchor: str, left: float = PANEL_LEFT, top: float = PANEL_TOP,
              color: str = theme.ST_MEMWB) -> VerilogPanel:
        return VerilogPanel(file, first, last, anchor=anchor, left=left, top=top, highlight_color=color,
                            ligatures=False)

    def program_tag(self, key: str):
        t = styled(LABELS[key], "small", theme.TEXT_DIM)
        right = self.clock.get_left()[0] - 0.35
        return t.move_to(P(right - t.width / 2, layout.TOP_BAND_Y))

    def bank(self, tr: MemWBTrace, c: int, regs: list[int]) -> RegisterFile:
        rf = tr.regfile(c)
        return RegisterFile(regs, [fmt(rf[r]) for r in regs], BANK_LEFT, BANK_TOP, cell_w=BANK_CELL_W, cell_h=0.46)

    def fill(self, tr: MemWBTrace, c: int) -> dict[str, VGroup]:
        """Conteúdo do ciclo ``c`` por coluna (só lanes válidas); notas ("na borda", motivo de não escrever)."""
        v = self.view
        cols = {k: VGroup() for k in ("token", "exec", "store", "read", "wb", "source")}
        for ln in tr.memwb(c):
            if not ln.valid:
                continue
            i = ln.lane
            cols["token"].add(v.token(i, tr.text(ln.pc)))
            cols["exec"].add(v.value("exec", i, fmt(ln.result)))
            cols["store"].add(v.value("store", i, fmt(ln.store_data) if ln.kind == "store" else None))
            cols["read"].add(v.value("read", i, fmt(ln.read_word) if (ln.request and ln.mem_read) else None))
            cols["wb"].add(v.value("wb", i, fmt(ln.data) if ln.reg_write else None))
            if ln.write_enable:
                mem = ln.wb_sel == 1
                cols["source"].add(v.source(i, LABELS["src_mem"] if mem else LABELS["src_exec"],
                                            theme.ST_MEMWB if mem else theme.ST_EXEC))
            else:
                why = {"store": LABELS["why_store"], "rd = x0": LABELS["why_x0"]}.get(ln.no_write_reason)
                if why is None:
                    raise ValueError(f"ciclo {c} L{i}: motivo sem rótulo no roteiro ({ln.no_write_reason})")
                cols["source"].add(v.source(i, why, theme.TEXT_DIM))
            if ln.store:
                cols["store"].add(v.note("store", i, LABELS["at_edge"], theme.ST_MEMWB))
        self.cols = cols
        return cols

    def accesses(self, tr: MemWBTrace, c: int, lanes: list[int] | None = None) -> tuple[list, VGroup]:
        """Portas e ligações dentro da RAM dos pedidos do ciclo ``c`` (todas as lanes ou só ``lanes``)."""
        anims, links = [], VGroup()
        for ln in tr.memwb(c):
            if not ln.request or (lanes is not None and ln.lane not in lanes):
                continue
            link = self.view.link(ln.lane, ln.address, theme.ST_MEMWB, read=ln.mem_read)
            links.add(link)
            anims += [self.view.light_port(ln.lane, theme.ST_MEMWB, out=ln.mem_read), Create(link, run_time=0.6),
                      self.view.ram.mark(ln.address, theme.ST_MEMWB)]
        return anims, links

    def advance(self, tr: MemWBTrace, c: int, nxt: int, jump: bool = False, hold: tuple = ()) -> list:
        """Tique ``c → nxt`` (M7) ou salto (M8, ``jump``): as instruções de Mem/WB saem (aposentam) pela
        direita; RAM e banco recebem as escritas da borda (M6); o conteúdo do ciclo ``nxt`` entra. As colunas
        em ``hold`` (e ``"we"``, a máscara) ficam para depois: a cena as revela com ``reveal``."""
        anims = [self.clock.jump_to(nxt) if jump else self.clock.tick()]
        old = self.cols
        anims += [FadeOut(tok, shift=RIGHT * 0.5, run_time=0.5) for tok in old["token"]]
        anims += [FadeOut(old[k], run_time=0.4) for k in ("exec", "store", "read", "wb", "source")]
        anims += [FadeOut(self.links, run_time=0.4), self.view.unlight_ports(), self.view.ram.unmark()]
        if not jump:
            after = tr.ram(nxt)
            for a in self.view.ram.addresses:
                if after[a // 4] != self.view.ram.values[a]:
                    anims.append(self.view.ram.write(a, after[a // 4]))
            for r, v in tr.writes(c):
                if r in self.regs.regs:
                    anims.append(self.regs.write(r, fmt(v)))
        new = self.fill(tr, nxt)
        anims += [later(0.3, FadeIn(new[k], run_time=0.5)) for k in new if len(new[k]) and k not in hold]
        bits = [ln.write_enable for ln in tr.memwb(nxt)]
        anims.append(self.we.set_bits([False] * 4 if "we" in hold else bits))
        self.links = VGroup()
        return anims

    def reveal(self, tr: MemWBTrace, c: int, keys: tuple, run_time: float = 0.5) -> list:
        """Mostra as colunas guardadas por ``advance(hold=...)`` (``"we"``: a máscara do ciclo ``c``)."""
        anims = [FadeIn(self.cols[k], run_time=run_time) for k in keys if k != "we" and len(self.cols[k])]
        if "we" in keys:
            anims.append(self.we.set_bits([ln.write_enable for ln in tr.memwb(c)], run_time=run_time))
        return anims

    def jump_ram(self, tr: MemWBTrace, c: int):
        """Salto (M8): a RAM mostra o conteúdo do ciclo ``c`` (troca sem destaque de escrita)."""
        ram = self.view.ram
        words = tr.ram(c)
        anims = []
        for k, a in enumerate(ram.addresses):
            if words[a // 4] != ram.values[a]:
                ram.values[a] = words[a // 4]
                target = styled(fmt(words[a // 4]), "mono_small", theme.SIG_DATA).move_to(ram.cells[k].get_center())
                anims.append(CrossFade(ram.texts[k], target, run_time=0.5))
        return anims

    # ------------------------------------------------------------------ Cena 1
    def scene_01_abertura(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 1 (00:00–00:04)
        tl = self.tl
        logo = RainVLogo()
        title = SeriesTitle(CAPTIONS["01b"])
        falls, build = intro_animations(logo)
        self.minimap = PipelineMiniMap(lit=("memwb",))
        tl.play(*[later(t, a) for t, a in falls], *[later(0.85, a) for a in build],
                later(0.3, FadeIn(title, run_time=0.4)))
        # o mini-mapa só entra quando o logotipo sai: na abertura, nada solto em R-TOP
        tl.at(3.7)
        tl.play(FadeOut(logo, title, run_time=0.3), FadeIn(self.minimap, run_time=0.3))

    # ------------------------------------------------------------------ Cena 2
    def scene_02_entrada(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 2 (00:04–00:14)
        tl, tr, c = self.tl, self.t2, self.c_load
        self.captions = CaptionBand()
        ram = RamBlock(LABELS["ram"], self.ram_addrs, [tr.ram_at(c, a) for a in self.ram_addrs],
                       LABELS["ram_note"].format(n=len(self.ram_addrs), total=len(tr.ram(c))))
        heads = {k: LABELS[k] for k in ("exec", "store", "read", "wb")}
        self.view = v = MemWBView(LABELS["memwb"], heads, ram, LABELS["bank"])
        self.clock = ClockIndicator(c)
        self.tag = self.program_tag("prog_t2")
        self.links = VGroup()
        self.fill(tr, c)
        self.we = MaskColumn(LABELS["we"], [False] * 4, COL_X["we"])
        self.we_legend = styled(LABELS["lanes"], "small", theme.TEXT_DIM).move_to(P(MASK_LEGEND_X, FOOTER_Y))
        tl.play(FadeIn(VGroup(v.frame, v.header, v.lane_labels), run_time=0.6), FadeIn(self.clock, run_time=0.6),
                FadeIn(self.tag, run_time=0.6))
        tl.at(4.8)
        tl.play(FadeIn(self.cols["token"], shift=RIGHT * 0.15, run_time=0.5))
        tl.at(5.6)
        cell = v.cells[("exec", self.load.lane)][0]
        note = styled(LABELS["address"], "small", theme.TEXT_DIM).next_to(cell, DOWN, buff=0.05)
        ax = self.addr_lane
        summ = styled(f"{fmt(ax.a)} + {fmt(ax.b)}", "mono_small", theme.ST_EXEC).move_to(note.get_center() + DOWN * SUM_DY)
        self.addr_notes = VGroup(note, summ)
        tl.play(FadeIn(v.column_header("exec"), run_time=0.4), FadeIn(self.cols["exec"], run_time=0.5),
                later(0.3, FadeIn(note, run_time=0.4)), later(0.5, FadeIn(summ, shift=DOWN * 0.1, run_time=0.5)),
                self.captions.add_line(CAPTIONS["02a"]))
        tl.at(7.0)
        tl.play(FadeIn(v.column_header("store"), run_time=0.4), FadeIn(self.cols["store"], run_time=0.4))
        tl.at(7.8)
        tl.play(FadeIn(ram, run_time=0.6), Create(v.in_ports, run_time=0.6), Create(v.out_ports, run_time=0.6))
        tl.at(8.8)
        self.regs = self.bank(tr, c, sorted({self.load.rd, *[r for r, _ in tr.writes(self.c_store)]}))
        tl.play(*[FadeIn(v.column_header(k), run_time=0.4) for k in ("read", "wb")],
                FadeIn(self.we.header, run_time=0.4), FadeIn(v.bank_header, run_time=0.4),
                FadeIn(self.regs, run_time=0.5))
        tl.at(9.9)
        tl.play(self.captions.add_line(CAPTIONS["02b"]),
                v.frame.animate(rate_func=there_and_back, run_time=0.8).set_stroke(theme.ST_MEMWB, width=theme.stroke(5)))
        tl.at(13.4)
        tl.play(self.captions.clear(0.5), FadeOut(self.addr_notes, run_time=0.5))

    # ------------------------------------------------------------------ Cena 3
    def scene_03_load_store(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 3 (00:14–00:30)
        tl, tr, v = self.tl, self.t2, self.view
        c = self.c_load
        anims, self.links = self.accesses(tr, c)
        tl.play(*anims, later(0.6, FadeIn(self.cols["read"], run_time=0.5)), self.captions.add_line(CAPTIONS["03a"]))
        tl.at(16.2)
        bits = [ln.write_enable for ln in tr.memwb(c)]
        mask_body = VGroup(self.we.boxes, self.we.digits, self.we.word)
        tl.play(FadeIn(self.cols["wb"], run_time=0.5), FadeIn(self.cols["source"], run_time=0.5),
                FadeIn(mask_body, run_time=0.4), FadeIn(self.we_legend, run_time=0.4), later(0.4, self.we.set_bits(bits)))
        tl.at(19.4)
        tl.play(*self.advance(tr, c, c + 1))
        tl.at(21.0)
        anims = self.advance(tr, c + 1, self.c_store, jump=True)
        tl.play(*anims, *self.jump_ram(tr, self.c_store), self.captions.add_line(CAPTIONS["03b"]))
        tl.at(22.4)
        anims, self.links = self.accesses(tr, self.c_store)
        tl.play(*anims)
        tl.at(25.2)
        tl.play(*self.advance(tr, self.c_store, self.c_ports))
        tl.at(29.4)
        tl.play(self.captions.clear(0.5))

    # ------------------------------------------------------------------ Cena 4
    def scene_04_portas(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 4 (00:30–00:40)
        tl, tr, v, c = self.tl, self.t2, self.view, self.c_ports
        sweep = [later(0.3 * i, v.light_port(i, theme.ST_MEMWB, run_time=0.3)) for i in range(4)]
        tl.play(*sweep, self.captions.add_line(CAPTIONS["04a"]))
        tl.at(32.0)
        tl.play(v.unlight_ports(0.4))
        tl.at(32.6)
        panel = self.panel("memory_arbiter.v", 26, 28, "assign grant = request_valid;")
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([26, 27])))
        tl.at(35.8)
        anims, self.links = self.accesses(tr, c)
        tl.play(FadeOut(panel, run_time=0.5), *anims, self.captions.add_line(CAPTIONS["04b"]))
        tl.at(37.4)
        obs = styled(LABELS["observed"].format(m=self.max_req), "small", theme.TEXT_DIM)
        obs.move_to(P(NOTE_LEFT + obs.width / 2, NOTE_Y))
        self.observed = obs
        tl.play(FadeIn(obs, run_time=0.5))
        tl.at(39.4)
        tl.play(self.captions.clear(0.5), FadeOut(obs, run_time=0.5))

    # ------------------------------------------------------------------ Cena 5
    def scene_05_mesmo_endereco(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 5 (00:40–01:00)
        tl, tr, v, c = self.tl, self.t2, self.view, self.c_sl
        ld = tr.memwb(c)[self.sl_load]
        st = tr.memwb(c)[self.sl_store]
        new_regs = self.bank(tr, c, sorted({tr.instr(st.pc).rs2, ld.rd}))
        late = ("read", "wb", "source", "we")
        anims = self.advance(tr, self.c_ports, c, jump=True, hold=late)
        note = styled(LABELS["no_reset"], "small", theme.TEXT_DIM)
        note.move_to(P(NOTE_LEFT + note.width / 2, NOTE_Y))
        tl.play(*anims, *self.jump_ram(tr, c), CrossFade(self.regs, new_regs, run_time=0.5),
                later(0.5, FadeIn(note, run_time=0.5)), later(0.5, v.ram.mark(self.sl_addr, theme.SIG_FORWARD)))
        self.regs = new_regs
        tl.at(41.0)
        tl.play(self.captions.add_line(CAPTIONS["05a"]))
        tl.at(43.6)
        # o valor lido (e o que vai para o banco) só aparece depois da cadeia de bypass
        anims, self.links = self.accesses(tr, c)
        tl.play(*anims)
        tl.at(46.0)
        chain = tr.bypass_chain(c, self.sl_load)
        last = chain[-1]
        hit = next(s for s in chain if s.hit)
        nodes = [(LABELS["ram_word"], fmt(chain[0].word), theme.SIG_DATA),
                 (LABELS["older_store"].format(o=int(hit.label[1:])), fmt(hit.word), theme.SIG_FORWARD),
                 (LABELS["read_by"].format(r=self.sl_load), fmt(last.word), theme.ST_MEMWB)]
        self.chain = BypassChain(nodes, CHAIN_LEFT)
        tl.play(FadeOut(note, run_time=0.4), later(0.3, self.chain.step(0)))
        tl.at(47.0)
        tl.play(self.chain.step(1))
        tl.at(48.0)
        tl.play(self.chain.step(2))
        tl.at(48.8)
        tl.play(*self.reveal(tr, c, ("read",)))
        tl.at(49.6)
        tl.play(*self.reveal(tr, c, ("wb", "source", "we")))
        tl.at(51.0)
        panel = self.panel("memory_4wide.v", 59, 62, "for (older=0; older<r; older=older+1) begin: FORWARD",
                           top=PANEL5_TOP, color=theme.SIG_FORWARD)
        tl.play(FadeOut(self.chain, run_time=0.4), later(0.3, FadeIn(panel, run_time=0.6)),
                later(0.9, panel.highlight([59])), self.captions.add_line(CAPTIONS["05b"]))
        tl.at(55.0)
        tl.play(*self.advance(tr, c, c + 1), FadeOut(panel, run_time=0.5), self.captions.clear(0.5))
        tl.at(55.8)
        tl.play(self.captions.add_line(CAPTIONS["05c"]))
        tl.at(59.4)
        tl.play(self.captions.clear(0.5))

    # ------------------------------------------------------------------ Cena 6
    def scene_06_writeback(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 6 (01:00–01:13)
        tl, tr, v, c = self.tl, self.t2, self.view, self.c_wb
        new_regs = self.bank(tr, c, sorted(ln.rd for ln in self.wb_lanes))
        # o dado para o banco e a sua fonte só entram com o mux; escreve? só com o painel
        anims = self.advance(tr, self.c_gap, c, hold=("wb", "source", "we"))
        tl.play(*anims, CrossFade(self.regs, new_regs, run_time=0.5))
        self.regs = new_regs
        tl.at(61.8)
        anims, self.links = self.accesses(tr, c)
        tl.play(*anims)
        tl.at(63.0)
        muxes = []
        for ln, left in zip(self.wb_lanes, MUX_LEFT):
            muxes.append(WritebackMux(tr.text(ln.pc), [(LABELS["src_exec"], fmt(ln.result)),
                                                       (LABELS["src_mem"], fmt(ln.load_result))],
                                      LABELS["wb"], left))
        self.muxes = muxes
        tl.play(*[FadeIn(m, run_time=0.6) for m in muxes], self.captions.add_line(CAPTIONS["06a"]))
        tl.at(64.2)
        sel = []
        for k, (ln, m) in enumerate(zip(self.wb_lanes, muxes)):
            mem = ln.wb_sel == 1
            sel.append(later(0.6 * k, m.select(1 if mem else 0, theme.ST_MEMWB if mem else theme.ST_EXEC)))
        tl.play(*sel)
        tl.at(65.6)
        tl.play(*self.reveal(tr, c, ("wb", "source")))
        tl.at(66.8)
        panel = self.panel("writeback_unit.v", 36, 38, "if (valid_in[i] && reg_write_in[i] && !exception_mask[i]")
        tl.play(*[FadeOut(m, run_time=0.4) for m in muxes], later(0.3, FadeIn(panel, run_time=0.6)),
                later(0.9, panel.highlight([36, 37])), self.captions.add_line(CAPTIONS["06b"]),
                *[later(0.6, a) for a in self.reveal(tr, c, ("we",))])
        tl.at(70.6)
        tl.play(*self.advance(tr, c, c + 1), FadeOut(panel, run_time=0.5))
        tl.at(72.4)
        tl.play(self.captions.clear(0.5), self.fade_all_except(self.minimap))

    # ------------------------------------------------------------------ Cena 7
    def scene_07_aposentadoria(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 7 (01:13–01:25)
        tl, tr = self.tl, self.t1
        cycles = self.t1_cycles
        tline = RetireTimeline(cycles, LABELS["cycle"])
        per = styled(LABELS["per_cycle"], "small", theme.TEXT_DIM)
        per.move_to(P(tline.lane_labels[0].get_right()[0] - per.width / 2, tline.count_y))
        tag = styled(LABELS["prog_t1"], "small", theme.TEXT_DIM)
        tag.move_to(P(layout.X_MAX - tag.width / 2, layout.TOP_BAND_Y))
        legend = VGroup(*[tline.legend_item(k, LABELS[f"k_{k}"], LEGEND_LEFT, y)
                          for k, y in zip(("write", "nowrite", "ghost"), LEGEND_Y)])
        tl.play(FadeIn(tline, run_time=0.6), FadeIn(per, run_time=0.6), FadeIn(tag, run_time=0.6),
                FadeIn(legend, run_time=0.6), self.captions.add_line(CAPTIONS["07a"]))
        tl.at(74.2)
        cols = []
        for c in cycles:
            g = VGroup()
            for ln in tr.memwb(c):
                if ln.retire:
                    g.add(tline.mark(c, ln.lane, "write" if ln.write_enable else "nowrite"))
            for lane in tr.ghosts(c):
                g.add(tline.mark(c, lane, "ghost"))
            g.add(tline.count(c, tr.retire_count(c)))
            cols.append(g)
        tl.play(*[later(SWEEP_STEP * k, FadeIn(g, scale=0.7, run_time=SWEEP_STEP)) for k, g in enumerate(cols)])
        tl.at(80.4)
        counter = styled(LABELS["counter"].format(r=self.retired, w=self.written, n=len(cycles)), "label")
        counter.move_to(P(0, COUNTER_Y))
        tl.play(FadeIn(counter, run_time=0.5), self.captions.add_line(CAPTIONS["07b"]))
        tl.at(81.2)
        panel = self.panel("central_processing_unit.v", 293, 294, "assign retire_valid = mem_valid;",
                           left=RETIRE_PANEL_LEFT)
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([293])))
        tl.at(84.4)
        tl.play(self.captions.clear(0.5), self.fade_all_except(self.minimap))

    # ------------------------------------------------------------------ Cena 8
    def scene_08_encerramento(self):
        # Roteiro: episodes/06-memory-writeback.md, Cena 8 (01:25–01:30)
        tl = self.tl
        summary = styled(CAPTIONS["08a"], "scene_title").move_to(P(0, 1.2))
        if summary.width > layout.X_MAX - layout.X_MIN:
            summary.scale_to_fit_width(layout.X_MAX - layout.X_MIN)
        nxt = styled(CAPTIONS["08b"], "body").move_to(P(0, -1.8))
        tl.play(self.minimap.animate(run_time=0.6).scale(MINIMAP_OUTRO_SCALE).move_to(P(0, MINIMAP_OUTRO_Y)),
                later(0.4, FadeIn(summary, run_time=0.4)))
        tl.at(86.5)
        tl.play(FadeIn(nxt, run_time=0.4),
                self.minimap.boxes["memwb"].animate(rate_func=there_and_back, run_time=0.6).scale(1.08))
        tl.at(89.7)
        tl.play(FadeOut(*self.mobjects, run_time=0.3))
