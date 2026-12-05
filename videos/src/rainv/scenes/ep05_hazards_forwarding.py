"""EP05 — Hazards e Forwarding.

Roteiro: docs/videos/episodes/05-hazards-forwarding.md (G3 em docs/AUDIT_G3_EP05.md)
Especificação visual: docs/videos/episodes/05-hazards-forwarding-visual.md
Dados: videos/data/t1_forwarding.json (T1) e videos/data/t2_forwarding.json (T2, programa
``hazards``), ambos do tracer ``+frontend +decode +execute +forward`` sobre o RTL 2d61cd6.

Cada ``scene_NN_*`` segue a linha do tempo absoluta da especificação (``self.tl.at(t)``).
Textos: só de ``CAPTIONS``/``LABELS`` (cópia literal do roteiro; ``tests/test_ep05.py``
confere). Valores técnicos (ciclos, PCs, registradores, fontes, valores, máscaras): só de
``ForwardingTrace``, nenhum literal na classe da cena. ``_derive`` encontra cada caso no
traço e confere as afirmações do roteiro; ``_check_captions`` confere os números das
legendas. Valores registrados (estágios, banco, relógio) só mudam nos tiques (M7); o banco
é escrito na borda que encerra o ciclo da escrita (M6).
"""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, AnimationGroup, Arrow, Create, DashedLine, FadeIn, FadeOut, Line, Star,
                   VGroup, there_and_back)
from manim import Scene

from rainv import layout, theme
from rainv.components.anim import CrossFade, Dim, later
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator
from rainv.components.decode import FOOTER_Y, ROW_Y, MaskColumn
from rainv.components.forwarding import (ISSUE_COL_X, RESULT_X, TOKEN_X, ForwardingDatapath, HazardGrid, OperandMux,
                                         fmt, forward_path, strike)
from rainv.components.icons import cross_icon, lock_icon
from rainv.components.pipeline import PipelineMiniMap
from rainv.components.registers import RegisterFile
from rainv.components.verilog import VerilogPanel
from rainv.utils.decode_issue import bits
from rainv.utils.forwarding import T1, T2, ForwardingTrace, source_index
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import styled
from rainv.utils.timing import Timeline

EPISODE = "05"

# Texto na tela — cópia literal do roteiro (chave = cena + letra).
CAPTIONS = {
    "01b": "EP 05 · Hazards e Forwarding",
    "02a": "add x6 precisa de x5 no ciclo 3.",
    "02b": "O banco só recebe x5 no fim do ciclo 4.",
    "03a": "Forwarding: o valor é desviado direto de onde ele já existe.",
    "03b": "x5 = 3 vem de Execute · x3 = 3 vem de Memory/Writeback",
    "04a": "8 escritas em voo: 4 em Execute, 4 em Memory/Writeback.",
    "04b": "Duas escritas no mesmo registrador? Vale a mais jovem.",
    "05a": "Em Execute, o load só tem o endereço: o dado não existe.",
    "05b": "Stall de 1 ciclo: a janela espera; Execute e Mem/WB seguem.",
    "06a": "No ciclo 6, o banco ainda tem x5 = 7: valor antigo.",
    "06b": "O forwarding entrega 0x55, de Memory/Writeback; o 7 não é usado.",
    "06c": "x6 = 0x55 + 0x55 = 0xAA",
    "07a": "Ciclo 9: o prefixo pronto sai; o resto espera, em ordem.",
    "09a": "Forwarding sempre que possível · stall só quando o dado não existe",
    "09b": "Próximo: Memory e Writeback",
}
# Rótulos (linhas "Rótulos:" do roteiro; {campos} vêm do traço).
LABELS = {
    # cena 2
    "cycle": "ciclo", "issue": "Decode/Issue", "exec": "Execute", "memwb_short": "Mem/WB",
    "same_group": "espera · mesmo grupo", "in_bank": "x{r} no banco", "needs": "precisa de x{r}",
    # cena 3
    "memwb": "Memory/Writeback", "bank": "banco", "operand": "{which} · x{r}", "same_cycle": "mesmo ciclo",
    "prog_t1": "programa T1", "prog_t2": "programa hazards (T2)",
    # cena 4
    "order": "0 = escrita mais jovem → 7 = mais antiga", "superseded": "superada", "qp": "q < p: q é mais jovem que p",
    # cena 5
    "address": "endereço", "no_data": "dado: ?", "issue_valid": "issue_valid", "lanes": "L3…L0", "stall": "stall",
    "bubble": "bolha", "same_window": "mesma janela",
    # cena 6
    "old": "valor antigo",
    # cena 7
    "waits": "espera (em ordem)",
    # cena 8
    "h_sit": "Situação", "h_sol": "Solução", "h_cost": "Custo",
}
# Tabela do resumo (cena 8): cópia literal do roteiro.
SUMMARY = (
    ("produtor em Execute ou Mem/WB", "forwarding", "0 ciclos"),
    ("produtor de ALU no mesmo grupo", "espera 1 ciclo + forwarding", "1 ciclo"),
    ("produtor é load em Execute", "stall", "1 ciclo"),
)

# Geometria específica do EP05 (05-hazards-forwarding-visual.md §0); o resto vem de components/forwarding.py.
GRID_COL_X, GRID_ROW_Y, GRID_TOKEN_X, GRID_CELL_H = (-2.3, 0.0, 2.3), (1.6, 0.55), -5.0, 0.74
GAP_Y = -0.25
PANEL_LEFT, PANEL_TOP, PANEL5_LEFT = -1.35, -0.95, -2.1
LEGEND_LEFT, LEGEND_Y = -6.55, (-1.3, -2.05)
NOTE_Y = (1.62, 1.28)          # "endereço", "dado: ?" sob o resultado do load (linha da L1 vazia)
MASK_LEGEND_X, STALL_X = -4.2, -2.62
WAITS_Y = -1.0
SUPERSEDED_Y = -0.66
TABLE_X, TABLE_Y, TABLE_HEADER_Y = (-6.4, -0.9, 4.0), (1.55, 0.65, -0.25), 2.35
MINIMAP_OUTRO_SCALE, MINIMAP_OUTRO_Y = 2.4, -0.3


def P(x, y):
    return np.array([x, y, 0.0])


class Ep05HazardsForwarding(Scene):
    def construct(self):
        self.t1, self.t2 = ForwardingTrace(T1), ForwardingTrace(T2)
        self._derive()
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        steps = [self.scene_01_abertura, self.scene_02_valor_atrasado, self.scene_03_dois_caminhos,
                 self.scene_04_prioridade, self.scene_05_load_use, self.scene_06_valor_novo, self.scene_07_prefixo,
                 self.scene_08_resumo, self.scene_09_encerramento]
        for n, step in enumerate(steps, start=1):
            with self.tl.scene_block(n):
                step()
        self.tl.save()

    # ------------------------------------------------------------------ dados
    def _derive(self):
        """Os casos de cada cena, achados no traço (05-hazards-forwarding.md, seções E e F)."""
        t1, t2 = self.t1, self.t2
        # cenas 2–3 (T1): a 1ª dependência dentro do grupo cujo produtor é emitido no mesmo ciclo
        self.c_raw, self.cons_lane = next((c, ln.lane) for c in t1.cycles for ln in t1.lanes(c)
                                          if ln.valid and ln.raw and t1.raw_producer(c, ln.lane) is not None
                                          and t1.lanes(c)[t1.raw_producer(c, ln.lane)[0]].issued)
        prod_lane, self.raw_reg = t1.raw_producer(self.c_raw, self.cons_lane)
        self.prod_pc = t1.lanes(self.c_raw)[prod_lane].pc
        self.cons_pc = t1.lanes(self.c_raw)[self.cons_lane].pc
        if t1.instr(self.prod_pc).kind != "alu":
            raise ValueError("a cena 2 supõe um produtor de ALU (o load é a cena 5)")
        self.c_fwd = next(c for c in t1.cycles if c > self.c_raw and any(
            ln.pc == self.cons_pc and ln.issued for ln in t1.lanes(c) if ln.valid))
        if self.c_fwd != self.c_raw + 1:
            raise ValueError("a dependência no grupo deveria custar 1 ciclo")
        self.fwd_lane = next(ln.lane for ln in t1.lanes(self.c_fwd) if ln.valid and ln.pc == self.cons_pc)
        self.fwd_ops = [t1.operand(self.c_fwd, self.fwd_lane, w) for w in ("rs1", "rs2")]
        stages = [t1.sources(self.c_fwd)[op.source].stage if op.source is not None else None for op in self.fwd_ops]
        if stages != ["exec", "memwb"] or any(op.bank == op.value for op in self.fwd_ops):
            raise ValueError("a cena 3 supõe rs1 de Execute e rs2 de Mem/WB, ambos ≠ banco")
        self.c_wb = next(c for c, _ in t1.writes_to(self.raw_reg) if c >= self.c_fwd)
        if t1.regfile(self.c_fwd)[self.raw_reg] == self.fwd_ops[0].value:
            raise ValueError("o banco já teria o valor no ciclo do forwarding")
        self.grid_cycles = list(range(self.c_raw, self.c_wb + 1))
        # cenas 4–6 (T2): a 1ª espera por load que para a janela inteira, 1 ciclo
        self.lu = next(lu for lu in t2.load_uses() if lu.length == 1 and all(lu.full_stall))
        self.c_lu, self.c_res = self.lu.stall_cycles[0], self.lu.resume_cycle
        self.lu_lane = next(ln.lane for ln in t2.lanes(self.c_lu) if ln.valid and ln.pc == self.lu.lane_pc)
        writers = t2.writers(self.c_lu, self.lu.reg)
        if len(writers) != 2 or writers[0].index != self.lu.load_source or not writers[1].superseded \
                or writers[0].superseded or writers[0].has_data:
            raise ValueError("a cena 4 supõe duas escritas no mesmo registrador: o load (jovem, sem dado) e uma superada")
        self.young, self.old = writers
        if not (self.young.stage == "exec" and self.old.stage == "memwb" and self.old.lane > self.young.lane):
            raise ValueError("a cena 4 supõe a escrita antiga numa lane MAIOR de Mem/WB")
        self.res_ops = [t2.operand(self.c_res, self.lu_lane, w) for w in ("rs1", "rs2")]
        if any(op.reg != self.lu.reg or op.source != self.lu.resume_source or op.bank != self.old.data
               or op.value != self.lu.value for op in self.res_ops):
            raise ValueError("a cena 6 supõe os dois operandos = o load encaminhado, com o valor antigo no banco")
        if t2.regfile(self.c_lu)[self.lu.reg] == self.old.data or t2.regfile(self.c_res + 1)[self.lu.reg] != self.lu.value:
            raise ValueError("o banco teria mudado fora da borda")
        self.c_after = self.c_res + 1
        self.add_lane = next(ln for ln in t2.ex_lanes(self.c_after) if ln.valid and ln.pc == self.lu.lane_pc)
        # cena 7 (T2): a 1ª espera por load em que o prefixo anterior é emitido
        self.lu_pre = next(lu for lu in t2.load_uses() if not lu.full_stall[0])
        self.c_pre = self.lu_pre.stall_cycles[0]
        self.pre_lane = next(ln.lane for ln in t2.lanes(self.c_pre) if ln.valid and ln.pc == self.lu_pre.lane_pc)
        iss = t2.issue_mask(self.c_pre)
        if iss != [i < self.pre_lane for i in range(4)] or not any(iss):
            raise ValueError("a cena 7 supõe o prefixo antes da lane bloqueada emitido e o resto esperando")
        # cena 8: custos citados na tabela
        if self.lu.length != 1 or any(lu.length != 1 for lu in t2.load_uses() if lu.full_stall == [True]):
            raise ValueError("o resumo afirma 1 ciclo por load em Execute")
        self._check_captions()

    def _check_captions(self):
        """Os números das legendas (cópia do roteiro) são os do traço."""
        t1, t2 = self.t1, self.t2
        cons, r = t1.instr(self.cons_pc), self.raw_reg
        o1, o2 = self.fwd_ops
        expected = {
            "02a": f"x{cons.rd} precisa de x{r} no ciclo {self.c_fwd}.",
            "02b": f"recebe x{r} no fim do ciclo {self.c_wb}.",
            "03b": f"x{o1.reg} = {fmt(o1.value)} vem de Execute · x{o2.reg} = {fmt(o2.value)} vem de Memory/Writeback",
            "06a": f"No ciclo {self.c_res}, o banco ainda tem x{self.lu.reg} = {fmt(self.old.data)}",
            "06b": f"entrega {fmt(self.lu.value)}, de Memory/Writeback; o {fmt(self.old.data)} não",
            "06c": (f"x{self.add_lane.rd} = {fmt(self.add_lane.a)} + {fmt(self.add_lane.b)} = "
                    f"{fmt(self.add_lane.result)}"),
            "07a": f"Ciclo {self.c_pre}:",
        }
        for key, probe in expected.items():
            if probe not in CAPTIONS[key]:
                raise ValueError(f"legenda {key} não cita o traço: esperado {probe!r}")
        if self.lu.stall_cycles != [self.c_res - 1] or not t2.stall(self.c_lu):
            raise ValueError("05b: 'Stall de 1 ciclo'")
        if any(t2.ex_valid(self.c_res)) or t2.window_pcs(self.c_res) != t2.window_pcs(self.c_lu):
            raise ValueError("05b: bolha em Execute e a mesma janela no ciclo seguinte")

    # ------------------------------------------------------------------ util
    def fade_all_except(self, *keep, run_time: float = 0.6):
        self.remove(*keep)
        self.add(*keep)
        return AnimationGroup(*[FadeOut(m, run_time=run_time) for m in self.mobjects if m not in keep])

    def panel(self, file: str, first: int, last: int, anchor: str, left: float = PANEL_LEFT, top: float = PANEL_TOP,
              color: str = theme.SIG_FORWARD) -> VerilogPanel:
        return VerilogPanel(file, first, last, anchor=anchor, left=left, top=top, highlight_color=color,
                            ligatures=False)

    def stage_text(self, tr: ForwardingTrace, pc: int) -> str:
        return tr.text(pc)

    def fill(self, dp: ForwardingDatapath, tr: ForwardingTrace, c: int) -> VGroup:
        """Tokens, resultados (o dado que cada fonte oferece) e números das fontes do ciclo ``c``.

        ``self.slots`` guarda ``(stage, lane) → (pc, token)``, usado pelo tique para deslizar as instruções."""
        g, slots = VGroup(), {}
        for ln in tr.lanes(c):
            tok = dp.token("issue", ln.lane, tr.text(ln.pc) if ln.valid else None)
            slots[("issue", ln.lane)] = (ln.pc if ln.valid else None, tok)
            g.add(tok)
        srcs = tr.sources(c)
        for ln in tr.ex_lanes(c):
            tok = dp.token("exec", ln.lane, tr.text(ln.pc) if ln.valid else None)
            slots[("exec", ln.lane)] = (ln.pc if ln.valid else None, tok)
            s = srcs[source_index("exec", ln.lane)]
            g.add(tok, dp.result("exec", ln.lane, fmt(s.data) if s.write else None, ln.valid))
        mem = tr.rec(c)["mem"]
        for lane in range(4):
            valid = bool(mem["valid"][lane])
            tok = dp.token("memwb", lane, tr.text(mem["pc"][lane]) if valid else None)
            slots[("memwb", lane)] = (mem["pc"][lane] if valid else None, tok)
            s = srcs[source_index("memwb", lane)]
            g.add(tok, dp.result("memwb", lane, fmt(s.data) if s.write else None, valid))
        self.slots = slots
        return g

    def bank(self, tr: ForwardingTrace, c: int, regs: list[int]) -> RegisterFile:
        from rainv.components.forwarding import BANK_CELL_W, BANK_LEFT, BANK_TOP
        rf = tr.regfile(c)
        return RegisterFile(regs, [fmt(rf[r]) for r in regs], BANK_LEFT, BANK_TOP, cell_w=BANK_CELL_W, cell_h=0.46)

    def muxes(self, tr: ForwardingTrace, c: int, lane: int) -> list[OperandMux]:
        out = []
        for k, which in enumerate(("rs1", "rs2")):
            op = tr.operand(c, lane, which)
            out.append(OperandMux(which, LABELS["operand"].format(which=which, r=op.reg), fmt(op.bank),
                                  LABELS["bank"] if k == 0 else None))
        return out

    def program_tag(self, key: str) -> object:
        t = styled(LABELS[key], "small", theme.TEXT_DIM)
        right = self.clock.get_left()[0] - 0.35
        return t.move_to(P(right - t.width / 2, layout.TOP_BAND_Y))

    # ------------------------------------------------------------------ Cena 1
    def scene_01_abertura(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 1 (00:00–00:04)
        tl = self.tl
        logo = RainVLogo()
        title = SeriesTitle(CAPTIONS["01b"])
        falls, build = intro_animations(logo)
        self.minimap = PipelineMiniMap(lit=("issue", "exec"))
        tl.play(*[later(t, a) for t, a in falls], *[later(0.85, a) for a in build],
                later(0.3, FadeIn(title, run_time=0.4)))
        # o mini-mapa só entra quando o logotipo sai: na abertura, nada solto em R-TOP
        tl.at(3.7)
        tl.play(FadeOut(logo, title, run_time=0.3), FadeIn(self.minimap, run_time=0.3))

    # ------------------------------------------------------------------ Cena 2
    def scene_02_valor_atrasado(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 2 (00:04–00:14)
        tl, tr = self.tl, self.t1
        self.captions = CaptionBand()
        rows = [self.prod_pc, self.cons_pc]
        grid = HazardGrid([tr.text(pc) for pc in rows], self.grid_cycles, list(GRID_COL_X), list(GRID_ROW_Y),
                          LABELS["cycle"], GRID_TOKEN_X, cell_h=GRID_CELL_H)
        tl.play(FadeIn(grid.tokens, shift=RIGHT * 0.15, run_time=0.6))
        for t, c in zip((4.8, 5.8, 6.8), self.grid_cycles):
            tl.at(t)
            cells = [self._grid_cell(grid, c, r, pc) for r, pc in enumerate(rows)]
            anims = [FadeIn(grid.column(c), run_time=0.4),
                     later(0.15, AnimationGroup(*[FadeIn(x, run_time=0.4) for x in cells if x is not None]))]
            if c == self.c_wb:
                star_pt = grid.edge_point(c, 0, "right") + RIGHT * 0.18
                star = Star(n=5, outer_radius=0.14, inner_radius=0.06, color=theme.ST_MEMWB, fill_opacity=1).move_to(star_pt)
                lbl = styled(LABELS["in_bank"].format(r=self.raw_reg), "small", theme.ST_MEMWB)
                lbl.move_to(star_pt + RIGHT * (0.3 + lbl.width / 2))
                anims += [later(0.4, FadeIn(star, scale=0.5, run_time=0.4)), later(0.5, FadeIn(lbl, run_time=0.4))]
                self.star = star
            tl.play(*anims)
        tl.at(7.8)
        need = grid.boxes[(self.c_fwd, 1)]
        ring = need.copy().set_fill(opacity=0).set_stroke(theme.SIG_STALL, width=theme.stroke(4))
        need_lbl = styled(LABELS["needs"].format(r=self.raw_reg), "small", theme.SIG_STALL)
        need_lbl.move_to(P(GRID_COL_X[1], GAP_Y - 0.28))
        tl.play(Create(ring, run_time=0.5), FadeIn(need_lbl, run_time=0.5), self.captions.add_line(CAPTIONS["02a"]))
        tl.at(10.0)
        x0 = need.get_center()[0]
        x1 = self.star.get_center()[0]
        drop = DashedLine(need.get_bottom(), P(x0, GAP_Y), color=theme.SIG_STALL, stroke_width=theme.stroke(3))
        rise = DashedLine(self.star.get_bottom(), P(x1, GAP_Y), color=theme.SIG_STALL, stroke_width=theme.stroke(3))
        gap = Arrow(P(x0, GAP_Y), P(x1, GAP_Y), buff=0, color=theme.SIG_STALL, stroke_width=theme.stroke(3),
                    tip_length=0.14, max_tip_length_to_length_ratio=0.5)
        tl.play(Create(drop, run_time=0.3), later(0.2, Create(gap, run_time=0.6)), later(0.2, Create(rise, run_time=0.4)),
                self.captions.add_line(CAPTIONS["02b"]))
        tl.at(13.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    def _grid_cell(self, grid: HazardGrid, c: int, r: int, pc: int):
        """Estágio observado da instrução ``pc`` no ciclo ``c`` (janela/emissão, ``ex.pc``, ``mem.pc``)."""
        tr = self.t1
        ln = next((ln for ln in tr.lanes(c) if ln.valid and ln.pc == pc), None)
        if ln is not None:
            note = LABELS["same_group"] if (not ln.issued and ln.raw) else None
            if not ln.issued and not ln.raw:
                raise ValueError(f"ciclo {c}: {pc:#x} espera sem dependência no grupo")
            return grid.cell(c, r, "issue", LABELS["issue"], note)
        if pc in [p for p in tr.ex_pcs(c) if p is not None]:
            return grid.cell(c, r, "exec", LABELS["exec"])
        mem = tr.rec(c)["mem"]
        if any(v and p == pc for v, p in zip(mem["valid"], mem["pc"])):
            return grid.cell(c, r, "memwb", LABELS["memwb_short"])
        return None

    # ------------------------------------------------------------------ Cena 3
    def scene_03_dois_caminhos(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 3 (00:14–00:28)
        tl, tr, c = self.tl, self.t1, self.c_fwd
        self.dp = dp = ForwardingDatapath({"issue": LABELS["issue"], "exec": LABELS["exec"], "memwb": LABELS["memwb"]},
                                          LABELS["bank"])
        self.clock = ClockIndicator(c)
        self.tag = self.program_tag("prog_t1")
        regs = sorted({op.reg for op in self.fwd_ops})
        self.regs = self.bank(tr, c, regs)
        tl.play(FadeIn(dp, run_time=0.6), FadeIn(self.clock, run_time=0.6), FadeIn(self.tag, run_time=0.6),
                later(0.2, FadeIn(dp.all_badges(), run_time=0.4)))
        tl.at(14.6)
        self.content = self.fill(dp, tr, c)
        tl.play(AnimationGroup(*[FadeIn(m, run_time=0.5) for m in self.content], lag_ratio=0.02),
                FadeIn(self.regs, run_time=0.5))
        tl.at(15.6)
        mx = self.mux = self.muxes(tr, c, self.fwd_lane)
        others = VGroup(*[dp.tokens[("issue", k)] for k in range(4) if k != self.fwd_lane])
        tl.play(*[FadeIn(m, run_time=0.6) for m in mx], Dim(others, 0.45, run_time=0.6),
                self.captions.add_line(CAPTIONS["03a"]))
        self.paths = []
        for t, op, m in zip((17.8, 20.4), self.fwd_ops, mx):
            tl.at(t)
            path = forward_path(dp, op.source, m)
            self.paths.append(path)
            anims = [dp.light_badge(op.source), Create(path, run_time=0.8), later(0.8, m.select("fwd", fmt(op.value))),
                     later(1.0, m.reject_bank()), later(1.1, m.pulse_out())]
            if op.which == "rs2":
                anims.append(self.captions.add_line(CAPTIONS["03b"]))
                same = styled(LABELS["same_cycle"], "small", theme.SIG_FORWARD)
                same.move_to(P(mx[1].out.get_center()[0], (mx[0].y + mx[1].y) / 2))
                self.same = same
                anims.append(later(1.2, FadeIn(same, run_time=0.4)))
            tl.play(*anims)
        tl.at(23.0)
        panel = self.panel("forwarding_unit.v", 35, 37, "if (uses_rs1[i] && !hit_rs1[i] &&")
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([37])))
        tl.at(27.4)
        tl.play(self.captions.clear(0.6), FadeOut(panel, run_time=0.6), FadeOut(self.same, run_time=0.6),
                *[FadeOut(m, run_time=0.6) for m in (*mx, *self.paths, self.content, self.regs)],
                dp.unlight_badge(self.fwd_ops[0].source, 0.6), dp.unlight_badge(self.fwd_ops[1].source, 0.6))

    # ------------------------------------------------------------------ Cena 4
    def scene_04_prioridade(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 4 (00:28–00:40)
        tl, tr, dp, c = self.tl, self.t2, self.dp, self.c_lu
        order = styled(LABELS["order"], "small", theme.TEXT_DIM)
        order.move_to(P(LEGEND_LEFT + order.width / 2, LEGEND_Y[0]))
        scan = [later(0.12 * p, Succession_light(dp, p)) for p in range(8)]
        tl.play(*scan, FadeIn(order, run_time=0.5), self.captions.add_line(CAPTIONS["04a"]))
        tl.at(31.0)
        new_tag = self.program_tag("prog_t2")
        self.regs = self.bank(tr, c, sorted({self.lu.reg, self.add_lane.rd}))
        self.content = self.fill(dp, tr, c)
        tl.play(self.clock.jump_to(c), CrossFade(self.tag, new_tag, run_time=0.5),
                AnimationGroup(*[FadeIn(m, run_time=0.5) for m in self.content], lag_ratio=0.02),
                FadeIn(self.regs, run_time=0.5))
        tl.at(32.8)
        tl.play(dp.light_badge(self.young.index), dp.light_badge(self.old.index), self.captions.add_line(CAPTIONS["04b"]))
        tl.at(34.8)
        old_res = dp.results[("memwb", self.old.lane)]
        x = cross_icon(0.22, theme.SIG_STALL).move_to(dp.badge(self.old.index).get_center())
        s = strike(old_res[1])
        sup = styled(LABELS["superseded"], "small", theme.SIG_STALL).move_to(P(RESULT_X["memwb"], SUPERSEDED_Y))
        self.sup_marks = VGroup(x, s, sup)
        tl.play(Dim(old_res, 0.45, run_time=0.6), Create(s, run_time=0.5), FadeIn(x, scale=0.6, run_time=0.4),
                dp.unlight_badge(self.old.index, 0.4), FadeIn(sup, run_time=0.5))
        tl.at(36.0)
        panel = self.panel("central_processing_unit.v", 158, 160, "if (source_write[q] && source_write[p] &&")
        qp = styled(LABELS["qp"], "small", theme.TEXT_DIM)
        qp.move_to(P(LEGEND_LEFT + qp.width / 2, LEGEND_Y[1]))
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([160])), later(0.4, FadeIn(qp, run_time=0.5)))
        tl.at(39.4)
        tl.play(FadeOut(panel, run_time=0.6), FadeOut(qp, run_time=0.6), FadeOut(order, run_time=0.6),
                self.captions.clear(0.6))

    # ------------------------------------------------------------------ Cena 5
    def scene_05_load_use(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 5 (00:40–00:54)
        tl, tr, dp, c = self.tl, self.t2, self.dp, self.c_lu
        x = RESULT_X["exec"]
        addr = styled(LABELS["address"], "small", theme.TEXT_DIM).move_to(P(x, NOTE_Y[0]))
        nod = styled(LABELS["no_data"], "small", theme.SIG_STALL).move_to(P(x, NOTE_Y[1]))
        self.load_notes = VGroup(addr, nod)
        tl.play(FadeIn(addr, run_time=0.5), later(0.3, FadeIn(nod, run_time=0.5)), self.captions.add_line(CAPTIONS["05a"]))
        tl.at(42.2)
        mx = self.mux = self.muxes(tr, c, self.lu_lane)
        others = VGroup(*[dp.tokens[("issue", k)] for k in range(4) if k != self.lu_lane])
        tl.play(*[FadeIn(m, run_time=0.6) for m in mx], Dim(others, 0.45, run_time=0.6))
        tl.at(44.6)
        self.issue_col = MaskColumn(LABELS["issue_valid"], tr.issue_mask(c), ISSUE_COL_X)
        legend = styled(LABELS["lanes"], "small", theme.TEXT_DIM).move_to(P(MASK_LEGEND_X, FOOTER_Y))
        stall = styled(LABELS["stall"], "label", theme.SIG_STALL).move_to(P(STALL_X, FOOTER_Y))
        tok = dp.tokens[("issue", self.lu_lane)]
        self.lock = lock_icon(0.3).next_to(tok, RIGHT, buff=0.04)
        tl.play(FadeIn(self.issue_col, run_time=0.5), FadeIn(legend, run_time=0.5), FadeIn(self.lock, scale=0.6, run_time=0.4),
                tok.stall_shake(0.6), later(0.3, FadeIn(stall, run_time=0.4)), self.captions.add_line(CAPTIONS["05b"]))
        self.mask_legend = legend
        tl.at(46.4)
        panel = self.panel("central_processing_unit.v", 162, 163, "wire [7:0] forward_source", left=PANEL5_LEFT,
                           color=theme.SIG_STALL)
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([163])))
        # tique: o load avança, a escrita antiga vai para o banco, uma bolha entra em Execute, a janela fica
        tl.at(48.8)
        nxt = self.c_res
        tl.play(self.clock.tick(), *self._advance(tr, c, nxt),
                *[FadeOut(m, run_time=0.5) for m in (panel, stall, self.issue_col, legend,
                                                       self.load_notes, self.sup_marks, *mx)],
                self.captions.clear(0.6))
        same = styled(LABELS["same_window"], "small", theme.TEXT_DIM).move_to(P(TOKEN_X["issue"], WAITS_Y))
        self.same_window = same
        tl.at(49.8)
        tl.play(FadeIn(same, run_time=0.4), Indicate_window(dp))

    def _advance(self, tr: ForwardingTrace, c: int, nxt: int) -> list:
        """Tique ``c → nxt`` (M7): o conteúdo dos estágios passa a ser o do ciclo ``nxt``. Uma instrução que
        continua em voo desliza do seu lugar antigo para o novo (janela → Execute → Mem/WB, ou de lane na
        janela); a que sai de Mem/WB (aposenta) sai pela direita; a que não muda fica parada (fila preservada).
        O banco recebe as escritas da borda (M6) e uma bolha marca Execute vazio."""
        dp = self.dp
        old_slots, old = self.slots, self.content
        new = self.fill(dp, tr, nxt)
        new_slots = self.slots
        where = {pc: (key, tok) for key, (pc, tok) in old_slots.items() if pc is not None}
        anims, reused = [], set()
        for key, (pc, tok) in new_slots.items():
            if pc is None or pc not in where:
                continue
            okey, otok = where[pc]
            reused.add(id(otok))
            new.remove(tok)
            new.add(otok)
            self.slots[key] = (pc, otok)
            dp.tokens[key] = otok
            if okey != key:
                anims.append(otok.morph(tok.box.get_center(), run_time=0.7, stage=key[0]))
        for key, (pc, otok) in old_slots.items():
            if id(otok) in reused:
                continue
            if pc is not None and key[0] == "memwb":
                anims.append(FadeOut(otok, shift=RIGHT * 0.5, run_time=0.5))   # aposenta
            else:
                anims.append(FadeOut(otok, run_time=0.4))
        results = [m for m in old if all(m is not t for _, t in old_slots.values())]
        anims += [FadeOut(m, run_time=0.4) for m in results]
        fresh = [m for m in new if all(m is not t for _, t in old_slots.values())]
        anims += [later(0.3, FadeIn(m, run_time=0.5)) for m in fresh]
        bubble = [dp.token("exec", lane, None, LABELS["bubble"]) for lane in range(4)
                  if not tr.ex_valid(nxt)[lane] and tr.ex_valid(c)[lane]]
        anims += [later(0.3, FadeIn(b, run_time=0.5)) for b in bubble]
        self.bubbles = VGroup(*bubble)
        for r, v in tr.bank_writes(c):
            if r in self.regs.regs:
                anims.append(self.regs.write(r, fmt(v)))
        anims += [dp.unlight_badge(p, 0.4) for p in range(8)]
        self.content = new
        return anims

    # ------------------------------------------------------------------ Cena 6
    def scene_06_valor_novo(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 6 (00:54–01:08)
        tl, tr, dp, c = self.tl, self.t2, self.dp, self.c_res
        mx = self.mux = self.muxes(tr, c, self.lu_lane)
        cell = self.regs.cell(self.lu.reg)
        old = styled(LABELS["old"].replace(" ", "\n"), "small", theme.SIG_STALL).next_to(cell, DOWN, buff=0.1)
        self.old_note = old
        tl.play(FadeOut(self.same_window, run_time=0.4), *[FadeIn(m, run_time=0.6) for m in mx],
                FadeIn(old, run_time=0.5), self.captions.add_line(CAPTIONS["06a"]))
        tl.at(56.6)
        paths = [forward_path(dp, op.source, m) for op, m in zip(self.res_ops, mx)]
        self.paths = paths
        anims = [dp.light_badge(self.lu.resume_source)]
        for k, (op, m, path) in enumerate(zip(self.res_ops, mx, paths)):
            anims += [later(0.15 * k, Create(path, run_time=0.8)), later(0.9, m.select("fwd", fmt(op.value))),
                      later(1.1, m.reject_bank()), later(1.2, m.pulse_out())]
        tl.play(*anims, self.captions.add_line(CAPTIONS["06b"]))
        tl.at(59.6)
        # operandos resolvidos: o cadeado abre e a lane é emitida (issue_valid deste ciclo)
        self.issue_col = MaskColumn(LABELS["issue_valid"], tr.issue_mask(c), ISSUE_COL_X)
        tl.play(FadeOut(self.lock, scale=1.3, run_time=0.5), FadeIn(self.issue_col, run_time=0.5))
        tl.at(61.0)
        panel = self.panel("forwarding_unit.v", 37, 38, "rs1_values[i*32 +: 32] = source_data[p*32 +: 32];")
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([37])))
        # tique c → c+1: add x6 chega a Execute com o valor encaminhado; o banco recebe o load só agora
        tl.at(63.4)
        nxt = self.c_after
        old_bubbles = self.bubbles
        tl.play(self.clock.tick(), FadeOut(old_bubbles, run_time=0.4), *self._advance(tr, c, nxt),
                *[FadeOut(m, run_time=0.5) for m in (panel, self.issue_col, old, *mx, *paths)],
                dp.unlight_badge(self.lu.resume_source, 0.5), self.captions.clear(0.6))
        tl.at(64.4)
        res = dp.results[("exec", self.add_lane.lane)]
        tl.play(self.captions.add_line(CAPTIONS["06c"]),
                res.animate(rate_func=there_and_back, run_time=0.6).set_fill(theme.ST_EXEC, opacity=0.5))
        tl.at(67.4)
        tl.play(self.captions.clear(0.6), FadeOut(self.content, run_time=0.6))

    # ------------------------------------------------------------------ Cena 7
    def scene_07_prefixo(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 7 (01:08–01:17)
        tl, tr, dp, c = self.tl, self.t2, self.dp, self.c_pre
        regs = sorted({self.lu_pre.reg, tr.instr(self.lu_pre.lane_pc).rd})
        new_regs = self.bank(tr, c, regs)
        self.content = self.fill(dp, tr, c)
        tl.play(self.clock.jump_to(c), CrossFade(self.regs, new_regs, run_time=0.5),
                AnimationGroup(*[FadeIn(m, run_time=0.5) for m in self.content], lag_ratio=0.02))
        self.regs = new_regs
        tl.at(69.4)
        lu = self.lu_pre
        writers = tr.writers(c, lu.reg)
        sup = [w for w in writers if w.superseded]
        marks = VGroup(*[cross_icon(0.22, theme.SIG_STALL).move_to(dp.badge(w.index).get_center()) for w in sup])
        col = MaskColumn(LABELS["issue_valid"], tr.issue_mask(c), ISSUE_COL_X)
        legend = styled(LABELS["lanes"], "small", theme.TEXT_DIM).move_to(P(MASK_LEGEND_X, FOOTER_Y))
        tok = dp.tokens[("issue", self.pre_lane)]
        lock = lock_icon(0.3).next_to(tok, RIGHT, buff=0.04)
        waits = VGroup(*[dp.tokens[("issue", k)] for k in range(self.pre_lane + 1, 4)])
        wlbl = styled(LABELS["waits"], "small", theme.TEXT_DIM).move_to(P(TOKEN_X["issue"], WAITS_Y))
        tl.play(dp.light_badge(lu.load_source, theme.SIG_STALL), FadeIn(marks, scale=0.6, run_time=0.4),
                FadeIn(col, run_time=0.5), FadeIn(legend, run_time=0.5), FadeIn(lock, scale=0.6, run_time=0.4),
                tok.stall_shake(0.6), later(0.4, Dim(waits, 0.5, run_time=0.5)), later(0.5, FadeIn(wlbl, run_time=0.4)),
                self.captions.add_line(CAPTIONS["07a"]))
        tl.at(76.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    # ------------------------------------------------------------------ Cena 8
    def scene_08_resumo(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 8 (01:17–01:25)
        tl = self.tl
        heads = VGroup()
        for key, x in zip(("h_sit", "h_sol", "h_cost"), TABLE_X):
            h = styled(LABELS[key], "label", theme.TEXT_DIM)
            heads.add(h.move_to(P(x + h.width / 2, TABLE_HEADER_Y)))
        rule = Line(P(TABLE_X[0], TABLE_HEADER_Y - 0.3), P(layout.X_MAX - 0.3, TABLE_HEADER_Y - 0.3),
                    color=theme.GRID, stroke_width=theme.stroke(2))
        colors = (theme.SIG_FORWARD, theme.ST_ISSUE, theme.SIG_STALL)
        rows = []
        for (sit, sol, cost), y, color in zip(SUMMARY, TABLE_Y, colors):
            a = styled(sit, "label")
            b = styled(sol, "label", color)
            k = styled(cost, "value", color)
            for m, x in zip((a, b, k), TABLE_X):
                m.move_to(P(x + m.width / 2, y))
            rows.append(VGroup(a, b, k))
        for t, row in zip((77.0, 79.6, 82.0), rows):
            tl.at(t)
            anims = [FadeIn(row, shift=RIGHT * 0.15, run_time=0.5)]
            if row is rows[0]:
                anims += [FadeIn(heads, run_time=0.5), Create(rule, run_time=0.5)]
            tl.play(*anims)
        tl.at(84.4)
        tl.play(self.fade_all_except(self.minimap))

    # ------------------------------------------------------------------ Cena 9
    def scene_09_encerramento(self):
        # Roteiro: episodes/05-hazards-forwarding.md, Cena 9 (01:25–01:30)
        tl = self.tl
        summary = styled(CAPTIONS["09a"], "scene_title").move_to(P(0, 1.2))
        if summary.width > layout.X_MAX - layout.X_MIN:
            summary.scale_to_fit_width(layout.X_MAX - layout.X_MIN)
        nxt = styled(CAPTIONS["09b"], "body").move_to(P(0, -1.8))
        tl.play(self.minimap.animate(run_time=0.6).scale(MINIMAP_OUTRO_SCALE).move_to(P(0, MINIMAP_OUTRO_Y)),
                later(0.4, FadeIn(summary, run_time=0.4)))
        tl.at(86.5)
        tl.play(FadeIn(nxt, run_time=0.4),
                self.minimap.boxes["memwb"].animate(rate_func=there_and_back, run_time=0.6).scale(1.08))
        tl.at(89.7)
        tl.play(FadeOut(*self.mobjects, run_time=0.3))


def Succession_light(dp: ForwardingDatapath, p: int):
    """Varredura da prioridade: a fonte ``p`` acende e apaga (ordem 0 → 7 do laço do forwarding_unit)."""
    from manim import Succession

    return Succession(dp.light_badge(p, run_time=0.25), dp.unlight_badge(p, run_time=0.45))


def Indicate_window(dp: ForwardingDatapath):
    """A janela de Decode/Issue pisca o contorno: as mesmas instruções continuam lá."""
    return dp.frames[0].animate(rate_func=there_and_back, run_time=0.6).set_stroke(theme.ST_ISSUE, width=theme.stroke(4))
