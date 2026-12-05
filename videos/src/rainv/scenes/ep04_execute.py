"""EP04 — Execute: quatro ALUs e a hora da verdade.

Roteiro: docs/videos/episodes/04-execution.md (G3 em docs/AUDIT_G3_EP04.md)
Especificação visual: docs/videos/episodes/04-execute-visual.md
Dados: videos/data/t1_execute.json (T1 + front-end + decode/issue + execute, RTL 2d61cd6)

Cada ``scene_NN_*`` segue a linha do tempo absoluta da especificação
(``self.tl.at(t)``). Textos: só de ``CAPTIONS``/``LABELS`` (cópia literal do
roteiro; ``tests/test_ep04.py`` confere). Valores técnicos (PCs, ciclos,
operandos, resultados, máscaras, estados): só de ``ExecuteTrace``, nenhum
literal na classe da cena. ``_derive`` confere que os números citados nas
legendas são os do traço. Valores registrados (Execute, relógio) só mudam
nos tiques (M7); a anulação (M5) acontece entre tiques.
"""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, AnimationGroup, Arrow, Create, CurvedArrow, DashedLine, FadeIn, FadeOut,
                   ReplacementTransform, RoundedRectangle, Scene, VGroup, there_and_back)

from rainv import theme
from rainv.components.anim import CrossFade, Dim, later
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator
from rainv.components.decode import FOOTER_Y, ROW_Y, MaskColumn
from rainv.components.execute import (BranchZoom, CycleGrid, ExecuteLanes, ExecutionLaneDiagram, KillMask, LifeCards,
                                      PredictionPanel, mux_shape)
from rainv.components.icons import cross_icon
from rainv.components.instruction import InstrToken
from rainv.components.pipeline import PipelineMiniMap
from rainv.components.registers import RegisterFile
from rainv.components.verilog import VerilogPanel
from rainv.utils.decode_issue import bits
from rainv.utils.execute import ExecuteTrace, kill_from
from rainv.utils.frontend import BTB_ENTRIES
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import styled
from rainv.utils.timing import Timeline

EPISODE = "04"

# Texto na tela — cópia literal do roteiro (chave = cena + letra).
CAPTIONS = {
    "01b": "EP 04 · Execute: quatro ALUs e a hora da verdade",
    "02a": "Cada lane: escolhe operandos → ALU → escolhe o resultado.",
    "02b": "Ao lado, a branch unit decide desvios.",
    "03a": "Ciclo 2: quatro ALUs somam ao mesmo tempo.",
    "03b": "x0 + 1 · x0 + 2 · x0 + 3 · x0 + 4",
    "04a": "Load e store usam a ALU para calcular o endereço.",
    "04b": "JAL guarda PC + 4; LUI guarda o imediato.",
    "05a": "A branch unit compara rs1 e rs2 e calcula o alvo.",
    "05b": "beq x0, x0: sempre tomado → alvo 0x1C + 8 = 0x24",
    "06a": "Previsto: 0x20. Real: 0x24. A previsão errou.",
    "06b": "Anula as lanes mais jovens: kill_mask = 1100",
    "06c": "Esvazia a fila e recomeça a busca em 0x24.",
    "07a": "x8 nunca é escrito: o caminho errado não chega ao estado.",
    "07b": "Custo: a instrução certa chega a Execute 3 ciclos depois.",
    "08a": "4 lanes · resultados em paralelo · desvios conferidos em Execute",
    "08b": "Próximo: Hazards e Forwarding",
}
# Rótulos (linhas "Rótulos:" do roteiro; {campos} vêm do traço).
LABELS = {
    # cena 2
    "title": "Uma lane de Execute", "rs1": "rs1", "pc": "PC", "rs2": "rs2", "imm": "imm",
    "src_pc": "alu_src_pc", "src_imm": "alu_src_imm", "alu": "ALU", "pc4": "PC+4", "wb_sel": "wb_sel",
    "result": "resultado", "branch": "branch unit", "taken": "taken", "target": "target",
    # cena 3
    "a": "A", "b": "B", "op": "op", "ex_valid": "ex_valid", "lanes": "L3…L0",
    # cena 4
    "instr": "Instrução", "ex_result": "Resultado de EX", "r_alu": "add, xor, mul…", "r_mem": "lw, sw",
    "r_jump": "jal, jalr", "r_lui": "lui", "o_addr": "endereço = rs1 + imm (via ALU)", "o_pc4": "PC + 4",
    "o_imm": "imediato", "auipc": "AUIPC: a ALU soma PC + imediato.",
    # cena 5
    "zoom": "branch unit · L{lane}", "taken_v": "taken = {v}", "alvo": "alvo",
    # cena 6
    "predicted": "Previsto", "actual": "Real", "pred_note": "não tomado · BTB vazio",
    "act_note": "tomado · calculado em Execute", "kill": "kill_mask", "queue": "Fila", "discarded": "descartadas",
    "refetch": "0x{pc:02X} será buscado de novo", "to_mem": "seguem para Mem/WB",
    # cena 7
    "in_ex": "Em Execute", "computed": "Resultado calculado", "killed": "Anulada", "write": "Escrita em x{rd}",
    "no": "não", "where": "ciclo {c} · lane {lane}", "mem_invalid": "Mem/WB, ciclo {c}: válida = 0",
    "final": "estado final", "fetch": "Fetch", "issue": "Decode/Issue", "exec": "Execute", "bubble": "bolha",
    "empty": "vazia", "waits": "espera", "cycle": "ciclo", "empty_n": "{n} ciclos sem instrução em Execute",
    "later": "{n} ciclos depois",
}
# Linhas da tabela de tipos de resultado (cena 4, estrutural): rótulo, resultado, entrada do mux (wb_sel).
RESULT_ROWS = (("r_alu", "alu", 0), ("r_mem", "o_addr", 0), ("r_jump", "o_pc4", 1), ("r_lui", "o_imm", 2))

# Geometria específica do EP04 (04-execute-visual.md §0); o resto vem dos componentes.
LABEL_X, TOKEN_X = -6.4, -5.0
A_X, B_X, OP_X, RES_X = -3.05, -2.4, -1.4, -0.3
MASK_X = 1.0
DIAGRAM_DX = 0.7
PANEL_LEFT, PANEL_TOP, PANEL5B_LEFT = -6.4, -1.0, 2.6
TABLE4_X, TABLE4_Y = (-6.2, -2.9), (1.9, 1.2, 0.5, -0.2)
MUX4_X, MUX4_Y, MUX4_IN_X, MUX4_IN_Y = 4.0, 0.85, 2.85, (1.4, 0.85, 0.3)
AUIPC_LEFT, AUIPC_Y = 0.6, -1.3
ZOOM_X, ZOOM_Y = (2.0, 6.6), (-0.6, 2.6)
PRED_LEFT, PRED_Y, PRED_BOX_X = 2.1, (2.2, 1.15), 4.0
QUEUE6_X, QUEUE6_Y, PC6_X, PC6_Y = (2.8, 4.75), -0.15, 6.0, 0.55
CARDS_X, CARDS_Y = (-5.25, -2.75, -0.25, 2.25), 1.9
REGS_LEFT, REGS_TOP = 3.75, 2.45
GRID_X, GRID_Y = (-2.6, -0.6, 1.4, 3.4), (1.5, 0.75, 0.0)
MINIMAP_OUTRO_SCALE, MINIMAP_OUTRO_Y = 2.4, -0.3


def P(x, y):
    return np.array([x, y, 0.0])


class Ep04Execute(Scene):
    def construct(self):
        self.tr = ExecuteTrace()
        self._derive()
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        steps = [self.scene_01_abertura, self.scene_02_lane, self.scene_03_paralelo, self.scene_04_resultados,
                 self.scene_05_branch_unit, self.scene_06_recuperacao, self.scene_07_custo,
                 self.scene_08_encerramento]
        for n, step in enumerate(steps, start=1):
            with self.tl.scene_block(n):
                step()
        self.tl.save()

    # ------------------------------------------------------------------ dados
    def _derive(self):
        """Ciclos e valores de cada cena, a partir do traço (04-execution.md, seções E e F)."""
        tr = self.tr
        cycles = tr.cycles
        # cena 3: o 1º ciclo com as 4 lanes de Execute ocupadas
        self.c_par = next(c for c in cycles if all(tr.ex_valid(c)))
        # cenas 5–7: o 1º erro de previsão
        self.c_br = c = tr.mispredict_cycles()[0]
        self.br_lane = tr.mispredict_lane(c)
        br = tr.ex_lanes(c)[self.br_lane]
        if br.branch is None:
            raise ValueError(f"ciclo {c}: a lane vencedora não é um desvio")
        self.pred = tr.prediction(c, self.br_lane)
        if not self.pred.mispredict or self.pred.actual_next != tr.correct_pc(c):
            raise ValueError(f"ciclo {c}: previsão/resolução incoerentes com o PC correto")
        if kill_from(tr.lane_mispredict(c)) != tr.kill_mask(c):
            raise ValueError(f"ciclo {c}: kill_mask ≠ lanes mais jovens que o desvio")
        # o desvio foi buscado sem entrada válida na BTB (previsão "não tomado · BTB vazio")
        self.c_fetch_br = next(k for k in cycles if any(s.valid and s.pc == br.pc for s in tr.slots(k)))
        slot = next(s for s in tr.slots(self.c_fetch_br) if s.pc == br.pc)
        if slot.btb_hit or any(tr.btb_row(self.c_fetch_br, i)["valid"] for i in range(BTB_ENTRIES)) or self.pred.predicted_taken:
            raise ValueError("a cena 6 afirma BTB vazia e previsão 'não tomado'")
        # cena 6: o grupo que estava sendo emitido e a fila
        n = tr.issue_count(c)
        self.discarded = tr.window_pcs(c)[:n]
        if n == 0 or any(tr.ex_valid(c + 1)) or tr.occupancy(c + 1) != 0:
            raise ValueError(f"ciclo {c}: esperado grupo emitido descartado e fila vazia no ciclo seguinte")
        load, value = tr.pc_load(c)
        if not load or value != tr.correct_pc(c):
            raise ValueError(f"ciclo {c}: o PC não é carregado com o endereço correto")
        # cena 7: a instrução anulada que escreveria um registrador
        self.victim = next(ln for ln in tr.ex_lanes(c) if ln.killed and ln.rd is not None)
        m = tr.mem_lanes(c + 1)[self.victim.lane]
        if m["valid"] or m["write_enable"] or tr.writes_to(self.victim.rd):
            raise ValueError(f"x{self.victim.rd} recebe escrita: a cena 7 afirma o contrário")
        self.last = cycles[-1]
        self.regs = sorted({ln.rd for ln in tr.ex_lanes(c) if ln.rd is not None})
        self.pen = tr.penalty(c)
        self.grid_cycles = list(range(c, self.pen.arrival_cycle + 1))
        self._check_captions()

    def _check_captions(self):
        """Os números das legendas (cópia do roteiro) são os do traço."""
        tr, c, p = self.tr, self.c_br, self.pred
        par = tr.ex_lanes(self.c_par)
        br = tr.ex_lanes(c)[self.br_lane]
        expected = {
            "03a": f"Ciclo {self.c_par}:",
            "03b": " · ".join(f"x{tr.instr(ln.pc).rs1} + {ln.b}" for ln in par),
            "05b": f"0x{br.pc:02X} + {tr.immediate(c, self.br_lane)} = 0x{br.target:02X}",
            "06a": f"Previsto: 0x{p.predicted_next:02X}. Real: 0x{p.actual_next:02X}.",
            "06b": f"kill_mask = {bits(tr.kill_mask(c))}",
            "06c": f"busca em 0x{tr.correct_pc(c):02X}",
            "07a": f"x{self.victim.rd} nunca",
            "07b": f"{self.pen.delay} ciclos depois",
        }
        for key, probe in expected.items():
            if probe not in CAPTIONS[key]:
                raise ValueError(f"legenda {key} não cita o traço: esperado {probe!r}")
        if any(ln.op != par[0].op or ln.a != 0 for ln in par):
            raise ValueError(f"ciclo {self.c_par}: a cena 3 supõe a mesma operação e A = x0 nas 4 lanes")

    def hx(self, v: int) -> str:
        return f"0x{v:02X}"

    # ------------------------------------------------------------------ util
    def fade_all_except(self, *keep, run_time: float = 0.6):
        self.remove(*keep)
        self.add(*keep)
        # Um FadeOut por objeto (ver EP02 / G-10).
        return AnimationGroup(*[FadeOut(m, run_time=run_time) for m in self.mobjects if m not in keep])

    def panel(self, file: str, first: int, last: int, anchor: str, left: float = PANEL_LEFT, top: float = PANEL_TOP,
              color: str = theme.ST_EXEC) -> VerilogPanel:
        return VerilogPanel(file, first, last, anchor=anchor, left=left, top=top, highlight_color=color,
                            ligatures=False)

    def new_lanes(self) -> ExecuteLanes:
        return ExecuteLanes({"a": LABELS["a"], "b": LABELS["b"], "op": LABELS["op"], "result": LABELS["result"]},
                            LABEL_X, TOKEN_X, A_X, B_X, OP_X, RES_X)

    # ------------------------------------------------------------------ Cena 1
    def scene_01_abertura(self):
        # Roteiro: episodes/04-execution.md, Cena 1 (00:00–00:04)
        tl = self.tl
        logo = RainVLogo()
        title = SeriesTitle(CAPTIONS["01b"])
        falls, build = intro_animations(logo)
        self.minimap = PipelineMiniMap(lit=("exec",))
        tl.play(*[later(t, a) for t, a in falls], *[later(0.85, a) for a in build],
                later(0.3, FadeIn(title, run_time=0.4)))
        # o mini-mapa só entra quando o logotipo sai: na abertura, nada solto em R-TOP
        tl.at(3.7)
        tl.play(FadeOut(logo, title, run_time=0.3), FadeIn(self.minimap, run_time=0.3))

    # ------------------------------------------------------------------ Cena 2
    def scene_02_lane(self):
        # Roteiro: episodes/04-execution.md, Cena 2 (00:04–00:17)
        tl = self.tl
        d = self.diagram = ExecutionLaneDiagram(LABELS, DIAGRAM_DX)
        self.captions = CaptionBand()
        tl.play(FadeIn(d.title, run_time=0.6), AnimationGroup(*[FadeIn(m, run_time=0.4) for m in d.inputs],
                                                              lag_ratio=0.1))
        tl.at(5.0)
        tl.play(FadeIn(d.muxes, run_time=0.8), self.captions.add_line(CAPTIONS["02a"]))
        tl.at(7.0)
        tl.play(Create(d.wire_a, run_time=0.5), Create(d.wire_b, run_time=0.5),
                later(0.3, FadeIn(VGroup(d.alu_body, d.alu[3]), run_time=0.5)))
        tl.at(9.0)
        tl.play(FadeIn(d.result_mux, run_time=0.8))
        tl.at(11.0)
        tl.play(FadeIn(d.branch, run_time=0.8), self.captions.add_line(CAPTIONS["02b"]))
        tl.at(12.6)
        panel = self.panel("operand_selection.v", 22, 23, "assign operand_a")
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([22, 23])))
        tl.at(14.6)
        dot, flashes = d.pulse()
        tl.play(dot, later(0.2, flashes))
        tl.at(16.4)
        tl.play(self.captions.clear(0.6), FadeOut(panel, run_time=0.6))

    # ------------------------------------------------------------------ Cena 3
    def scene_03_paralelo(self):
        # Roteiro: episodes/04-execution.md, Cena 3 (00:17–00:30)
        tl, tr = self.tl, self.tr
        c = self.c_par
        lanes = tr.ex_lanes(c)
        self.clock = ClockIndicator(c)
        ex = self.new_lanes()
        d = self.diagram
        # o diagrama encolhe e vira a lane L0; L1–L3 são cópias
        tl.play(ReplacementTransform(VGroup(d.inputs, d.muxes, d.alu, d.result_mux, d.branch), ex.frames[0],
                                     run_time=0.8),
                FadeOut(d.title, run_time=0.4), later(0.4, FadeIn(ex.headers, ex.labels[0], run_time=0.4)),
                *[later(0.4 + 0.1 * i, FadeIn(VGroup(ex.frames[i], ex.labels[i]), shift=DOWN * 0.2, run_time=0.4))
                  for i in range(1, 4)],
                FadeIn(self.clock, run_time=0.6))
        tl.at(18.2)
        tl.play(ex.fill_tokens(lanes), self.captions.add_line(CAPTIONS["03a"]))
        tl.at(20.0)
        tl.play(ex.fill_operands(lanes))
        tl.at(21.4)
        tl.play(ex.fill_ops(lanes))
        tl.at(22.8)
        tl.play(ex.fill_results(lanes), self.captions.add_line(CAPTIONS["03b"]))
        tl.at(24.2)
        valid = MaskColumn(LABELS["ex_valid"], tr.ex_valid(c), MASK_X)
        legend = styled(LABELS["lanes"], "small", theme.TEXT_DIM).next_to(valid.word, DOWN, buff=0.06)
        tl.play(FadeIn(valid, run_time=0.5), FadeIn(legend, run_time=0.5))
        tl.at(25.4)
        panel = self.panel("arithmetic_logic_unit.v", 101, 103, "ALU_ADD: begin")
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([102])))
        tl.at(29.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap, self.clock))

    # ------------------------------------------------------------------ Cena 4
    def scene_04_resultados(self):
        # Roteiro: episodes/04-execution.md, Cena 4 (00:30–00:40)
        tl = self.tl
        hdr = VGroup(*[styled(LABELS[k], "label").move_to(P(x, TABLE4_Y[0] + 0.62)) for k, x in
                       (("instr", TABLE4_X[0]), ("ex_result", TABLE4_X[1]))])
        for h, x in zip(hdr, TABLE4_X):
            h.move_to(P(x + h.width / 2, h.get_center()[1]))
        mux = mux_shape(0.55, 1.6).move_to(P(MUX4_X, MUX4_Y))
        ins, wires = VGroup(), []
        for k, y in zip(("alu", "pc4", "imm"), MUX4_IN_Y):
            t = styled(LABELS[k], "mono_small", theme.TEXT_DIM).move_to(P(MUX4_IN_X, y))
            w = Arrow(P(MUX4_IN_X + 0.4, y), P(MUX4_X - 0.275, y), buff=0, color=theme.GRID,
                      stroke_width=theme.stroke(theme.BUS_PX), tip_length=0.12, max_tip_length_to_length_ratio=0.5)
            ins.add(t)
            wires.append(w)
        out = Arrow(P(MUX4_X + 0.275, MUX4_Y), P(MUX4_X + 1.0, MUX4_Y), buff=0, color=theme.TEXT_DIM,
                    stroke_width=theme.stroke(theme.BUS_PX), tip_length=0.12, max_tip_length_to_length_ratio=0.5)
        out_lbl = styled(LABELS["result"], "small")
        out_lbl.move_to(P(MUX4_X + 1.1 + out_lbl.width / 2, MUX4_Y))
        wb = styled(LABELS["wb_sel"], "mono_small", theme.TEXT_DIM).move_to(P(MUX4_X, mux.get_bottom()[1] - 0.25))
        mux_g = VGroup(mux, ins, *wires, out, out_lbl, wb)
        rows = []
        for (k_in, k_out, _), y in zip(RESULT_ROWS, TABLE4_Y):
            a = styled(LABELS[k_in], "mono_small")
            b = styled(LABELS[k_out], "small")
            a.move_to(P(TABLE4_X[0] + a.width / 2, y))
            b.move_to(P(TABLE4_X[1] + b.width / 2, y))
            rows.append(VGroup(a, b))

        def light(sel: int):
            anims = []
            for i, (w, t) in enumerate(zip(wires, ins)):
                on = i == sel
                anims += [w.animate(run_time=0.4).set_color(theme.ST_EXEC if on else theme.GRID),
                          t.animate(run_time=0.4).set_color(theme.ST_EXEC if on else theme.TEXT_DIM)]
            return AnimationGroup(*anims)

        times = (30.0, 32.0, 34.0, 36.0)
        for t, row, (key, _, sel) in zip(times, rows, RESULT_ROWS):
            tl.at(t)
            anims = [FadeIn(row, shift=RIGHT * 0.15, run_time=0.5), later(0.2, light(sel))]
            if key == "r_alu":
                anims += [FadeIn(hdr, run_time=0.5), FadeIn(mux_g, run_time=0.5)]
            if key == "r_mem":
                anims.append(self.captions.add_line(CAPTIONS["04a"]))
            if key == "r_jump":
                panel = self.panel("execution_lane.v", 70, 72, "WB_PC_PLUS_4: result")
                anims += [FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([70]))]
            if key == "r_lui":
                note = styled(LABELS["auipc"], "small", theme.TEXT_DIM)
                note.move_to(P(AUIPC_LEFT + note.width / 2, AUIPC_Y))
                anims += [self.captions.add_line(CAPTIONS["04b"]), panel.highlight([71]),
                          later(0.6, FadeIn(note, run_time=0.4))]
            tl.play(*anims)
        tl.at(39.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap, self.clock))

    # ------------------------------------------------------------------ Cena 5
    def scene_05_branch_unit(self):
        # Roteiro: episodes/04-execution.md, Cena 5 (00:40–00:54)
        tl, tr = self.tl, self.tr
        c, bl = self.c_br, self.br_lane
        lanes = tr.ex_lanes(c)
        br = lanes[bl]
        self.ex = ex = self.new_lanes()
        tl.play(self.clock.jump_to(c), FadeIn(ex, run_time=0.6))
        tl.at(40.6)
        tl.play(ex.fill_tokens(lanes))
        tl.at(41.4)
        tl.play(ex.fill_operands(lanes, run_time=0.6), ex.fill_ops(lanes, run_time=0.6),
                later(0.3, ex.fill_results(lanes, run_time=0.6)))
        # foco na lane do desvio (as demais a 50 %) e a branch unit ampliada à direita
        tl.at(42.8)
        rs1, rs2 = tr.operands_raw(c, bl)
        ins = tr.instr(br.pc)
        zoom = BranchZoom(LABELS["zoom"].format(lane=bl),
                          (f"{LABELS['rs1']} = x{ins.rs1} = {rs1}", f"{LABELS['rs2']} = x{ins.rs2} = {rs2}"),
                          LABELS["taken_v"].format(v=int(br.taken)),
                          (f"{LABELS['pc']} = {self.hx(br.pc)}", f"{LABELS['imm']} = {tr.immediate(c, bl)}"),
                          self.hx(br.target), LABELS["alvo"], *ZOOM_X, *ZOOM_Y)
        if (rs1 == rs2) != br.taken or br.branch != "BEQ" or br.target != br.pc + tr.immediate(c, bl):
            raise ValueError(f"ciclo {c}: comparação/alvo do desvio não batem com o traço")
        link = DashedLine(P(ex.result_cell(bl).get_right()[0] + 0.1, ROW_Y[bl]), P(ZOOM_X[0], ROW_Y[bl]),
                          color=theme.SIG_BRANCH, stroke_width=theme.stroke(3), dash_length=0.08)
        others = [ex.row(i) for i in range(4) if i != bl]
        tl.play(*[Dim(r, 0.5, run_time=0.6) for r in others], FadeIn(zoom, run_time=0.6),
                Create(link, run_time=0.6), self.captions.add_line(CAPTIONS["05a"]))
        tl.at(44.6)
        tl.play(zoom.compare())
        tl.at(46.4)
        tl.play(zoom.add_target())
        tl.at(48.2)
        tl.play(self.captions.add_line(CAPTIONS["05b"]))
        tl.at(49.4)
        p1 = self.panel("branch_unit.v", 32, 33, "wire [31:0] target_base", color=theme.SIG_BRANCH)
        p2 = self.panel("branch_unit.v", 41, 41, "BEQ:     taken = equal;", left=PANEL5B_LEFT, color=theme.SIG_BRANCH)
        tl.play(FadeIn(p1, p2, run_time=0.6), later(0.6, p1.highlight([33])), later(0.6, p2.highlight([41])))
        tl.at(53.4)
        tl.play(self.captions.clear(0.6), FadeOut(p1, run_time=0.6), FadeOut(p2, run_time=0.6),
                FadeOut(zoom, run_time=0.6), *[FadeOut(m, run_time=0.6) for m in zoom.contents()],
                FadeOut(link, run_time=0.6))
        self.others = others

    # ------------------------------------------------------------------ Cena 6
    def scene_06_recuperacao(self):
        # Roteiro: episodes/04-execution.md, Cena 6 (00:54–01:12)
        tl, tr, ex = self.tl, self.tr, self.ex
        c, p = self.c_br, self.pred
        lanes = tr.ex_lanes(c)
        tl.play(*[Dim(r, 1.0, run_time=0.6) for r in self.others])
        # previsão (palpite do Fetch) × resolução (Execute) → divergência
        tl.at(54.6)
        pp = PredictionPanel((LABELS["predicted"], LABELS["actual"]), (self.hx(p.predicted_next), self.hx(p.actual_next)),
                             (LABELS["pred_note"], LABELS["act_note"]), PRED_LEFT, PRED_Y, PRED_BOX_X)
        tl.play(FadeIn(pp.predicted, run_time=0.6))
        tl.at(56.0)
        tl.play(FadeIn(pp.actual, run_time=0.6), self.captions.add_line(CAPTIONS["06a"]))
        tl.at(57.4)
        tl.play(FadeIn(pp.divergence, scale=1.2, run_time=0.5))
        tl.at(58.8)
        panel = self.panel("branch_recovery.v", 48, 49, "assign lane_mispredict[g]", color=theme.SIG_STALL)
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([48, 49])))
        # kill_mask em coluna: bit na altura de cada lane
        tl.at(60.6)
        kill = KillMask(LABELS["kill"], tr.kill_mask(c), MASK_X)
        legend = styled(LABELS["lanes"], "small", theme.TEXT_DIM).next_to(kill.word, DOWN, buff=0.06)
        tl.play(FadeIn(kill, legend, run_time=0.6), self.captions.add_line(CAPTIONS["06b"]))
        tl.at(62.0)
        gates = kill.write_gates(tr.effective(c))
        panel2 = self.panel("branch_recovery.v", 70, 72, "assign kill_mask[1]", color=theme.SIG_STALL)
        killed = [ln.lane for ln in lanes if ln.killed]
        tl.play(*[ex.kill(i) for i in killed], FadeIn(gates, run_time=0.6), FadeOut(panel, run_time=0.4),
                later(0.4, FadeIn(panel2, run_time=0.5)), later(0.9, panel2.highlight([71, 72])))
        # o grupo que estava sendo emitido é descartado; a fila esvazia
        tl.at(64.2)
        q_lbl = styled(LABELS["queue"], "small", theme.ST_QUEUE)
        q_lbl.move_to(P(QUEUE6_X[0] - 0.725 + q_lbl.width / 2, QUEUE6_Y + 0.38))
        q_toks = [InstrToken(f"{self.hx(pc)} {tr.mnemonic(pc)}", mode="slot", stage="queue", position=P(x, QUEUE6_Y))
                  for pc, x in zip(self.discarded, QUEUE6_X)]
        d_lbl = styled(LABELS["discarded"], "small", theme.TEXT_DIM)
        d_lbl.move_to(P(QUEUE6_X[0] - 0.725 + d_lbl.width / 2, QUEUE6_Y - 0.38))
        tl.play(FadeIn(q_lbl, *q_toks, run_time=0.4))
        crosses = [cross_icon(0.22).move_to(t.get_right() + RIGHT * 0.18) for t in q_toks]
        tl.play(*[t.box.animate(run_time=0.6).set_stroke(theme.SIG_KILL).set_fill(theme.SIG_KILL, opacity=0.12)
                  for t in q_toks], *[t.label.animate(run_time=0.6).set_color(theme.TEXT_DIM) for t in q_toks],
                *[FadeIn(x, scale=1.3, run_time=0.6) for x in crosses], FadeIn(d_lbl, run_time=0.6),
                self.captions.add_line(CAPTIONS["06c"]))
        # PC ← endereço correto
        tl.at(65.8)
        pc_box = RoundedRectangle(width=0.95, height=0.46, corner_radius=0.08, stroke_color=theme.ST_FETCH,
                                  stroke_width=theme.stroke(3), fill_color=theme.SURFACE, fill_opacity=1)
        pc_box.move_to(P(PC6_X, PC6_Y))
        pc_lbl = styled(LABELS["pc"], "label").next_to(pc_box, UP, buff=0.1)
        pc_val = styled(self.hx(tr.fetch_pc(c)), "value").move_to(pc_box.get_center())
        arrow = CurvedArrow(pp.value_box(1).get_right() + RIGHT * 0.05, pc_box.get_left() + LEFT * 0.05, angle=-0.6,
                            color=theme.SIG_BRANCH, stroke_width=theme.stroke(3), tip_length=0.12)
        new_val = styled(self.hx(tr.pc_load(c)[1]), "value", theme.SIG_BRANCH).move_to(pc_box.get_center())
        tl.play(FadeIn(pc_box, pc_lbl, pc_val, run_time=0.3), later(0.3, Create(arrow, run_time=0.5)),
                later(0.7, CrossFade(pc_val, new_val, run_time=0.4)))
        tl.at(67.4)
        refetch = next(ln for ln in lanes if ln.killed and ln.pc == tr.correct_pc(c))
        re_lbl = styled(LABELS["refetch"].format(pc=refetch.pc), "small", theme.TEXT_DIM).move_to(P(TOKEN_X, FOOTER_Y))
        tl.play(FadeIn(re_lbl, run_time=0.4),
                ex.tokens[refetch.lane].animate(rate_func=there_and_back, run_time=0.8).scale(1.06))
        # tique 5 → 6: as efetivas seguem para Mem/WB; as anuladas saem (M5); Execute fica vazio
        tl.at(69.4)
        if any(tr.ex_valid(c + 1)):
            raise ValueError(f"ciclo {c + 1}: Execute deveria estar vazio")
        to_mem = styled(LABELS["to_mem"], "small", theme.ST_MEMWB).move_to(P((A_X + RES_X) / 2, FOOTER_Y))
        tl.play(self.clock.tick(), ex.tick_out(lanes), FadeOut(gates, run_time=0.6), kill.set_bits(tr.kill_mask(c + 1)),
                FadeOut(re_lbl, run_time=0.4), later(0.2, FadeIn(to_mem, run_time=0.4)))
        tl.at(71.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap, self.clock))

    # ------------------------------------------------------------------ Cena 7
    def scene_07_custo(self):
        # Roteiro: episodes/04-execution.md, Cena 7 (01:12–01:25)
        tl, tr = self.tl, self.tr
        c, v = self.c_br, self.victim
        items = [(LABELS["in_ex"], LABELS["where"].format(c=c, lane=v.lane), theme.TEXT),
                 (LABELS["computed"], str(v.alu_result), theme.SIG_DATA),
                 (LABELS["killed"], LABELS["kill"], theme.TEXT_DIM),
                 (LABELS["write"].format(rd=v.rd), LABELS["no"], theme.SIG_STALL)]
        cards = LifeCards(items, CARDS_X, CARDS_Y)
        mem_note = styled(LABELS["mem_invalid"].format(c=c + 1), "small", theme.TEXT_DIM)
        mem_note.next_to(cards.cards[3], DOWN, buff=0.15)
        # cartões: presente → resultado calculado → anulada (+ legenda 07a) → escrita: não (+ Mem/WB)
        extras = ([], [], [self.captions.add_line(CAPTIONS["07a"])], [later(0.3, FadeIn(mem_note, run_time=0.4))])
        for k, (t, extra) in enumerate(zip((72.0, 72.6, 73.2, 73.8), extras)):
            tl.at(t)
            tl.play(cards.reveal(k), *extra)
        tl.at(74.8)
        regs = RegisterFile(self.regs, [tr.reg(self.last, r) for r in self.regs], REGS_LEFT, REGS_TOP)
        final = styled(LABELS["final"], "small", theme.TEXT_DIM).next_to(regs, UP, buff=0.08)
        hl = regs.cell(v.rd).copy().set_fill(opacity=0).set_stroke(theme.SIG_KILL, width=theme.stroke(5))
        tl.play(FadeIn(regs, final, run_time=0.6), later(0.6, Create(hl, run_time=0.4)))
        tl.at(76.0)
        panel = self.panel("central_processing_unit.v", 252, 252, "wire [3:0] ex_effective", color=theme.SIG_STALL)
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([252])))
        # penalidade: estágios × ciclos, só com o que o traço tem
        tl.at(78.2)
        grid = CycleGrid([(LABELS["fetch"], "fetch"), (LABELS["issue"], "issue"), (LABELS["exec"], "exec")],
                         self.grid_cycles, list(GRID_X), list(GRID_Y))
        cyc = styled(LABELS["cycle"], "mono_small", theme.TEXT_DIM)
        cyc.move_to(P(grid.labels[0].get_left()[0] + cyc.width / 2, grid.headers[c].get_center()[1]))
        grid.add(cyc)
        now = c + 1
        first = [k for k in self.grid_cycles if k <= now]
        tl.play(*[FadeOut(m, run_time=0.5) for m in (cards, mem_note, regs, final, hl, panel)],
                later(0.4, FadeIn(grid, *[grid.column_frame(k) for k in first], run_time=0.5)),
                later(0.6, AnimationGroup(*[FadeIn(cell, run_time=0.4) for k in first for cell in self._column(grid, k)])))
        for t, k in zip((79.4, 80.2), [k for k in self.grid_cycles if k > now]):
            tl.at(t)
            tl.play(self.clock.tick(), FadeIn(grid.column_frame(k), run_time=0.3),
                    later(0.2, AnimationGroup(*[FadeIn(cell, run_time=0.4) for cell in self._column(grid, k)])))
        tl.at(81.0)
        pen = self.pen
        bub = grid.brace(pen.empty_cycles[0], pen.empty_cycles[-1], 2, LABELS["empty_n"].format(n=len(pen.empty_cycles)),
                         theme.SIG_STALL)
        y = grid.headers[c].get_top()[1] + 0.12
        span = Arrow(P(grid.col_x[c], y), P(grid.col_x[pen.arrival_cycle], y), buff=0, color=theme.ST_EXEC,
                     stroke_width=theme.stroke(3), tip_length=0.12, max_tip_length_to_length_ratio=0.5)
        span_lbl = styled(LABELS["later"].format(n=pen.delay), "small").next_to(span, UP, buff=0.06)
        tl.play(FadeIn(bub, run_time=0.6), later(0.3, Create(span, run_time=0.6)),
                later(0.6, FadeIn(span_lbl, run_time=0.4)), self.captions.add_line(CAPTIONS["07b"]))
        tl.at(84.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    def _column(self, grid: CycleGrid, k: int) -> list:
        """Conteúdo observado de uma coluna da grade: Fetch, Decode/Issue, Execute no ciclo ``k``."""
        tr, c = self.tr, self.c_br
        cells = []
        if tr.fetch_enable(k):
            cells.append(grid.cell(k, 0, self.hx(tr.fetch_pc(k))))
        else:
            cells.append(grid.cell(k, 0, LABELS["waits"], "note"))
        n = tr.issue_count(k) if tr.window_pcs(k) else 0
        issued = tr.window_pcs(k)[:n]
        if not issued:
            cells.append(grid.cell(k, 1, LABELS["empty"], "note"))
        elif k == c:
            cells.append(grid.cell(k, 1, LABELS["discarded"], "killed"))
        else:
            span = self.hx(issued[0]) if len(issued) == 1 else f"{self.hx(issued[0])}–{self.hx(issued[-1])}"
            cells.append(grid.cell(k, 1, span))
        if k == c:
            br = tr.ex_lanes(k)[self.br_lane]
            cells.append(grid.cell(k, 2, f"{self.hx(br.pc)} {tr.mnemonic(br.pc)}"))
        elif not any(tr.ex_valid(k)):
            cells.append(grid.cell(k, 2, LABELS["bubble"], "note"))
        else:
            pc = self.pen.correct_pc if k == self.pen.arrival_cycle else tr.ex_pcs(k)[0]
            cells.append(grid.cell(k, 2, f"{self.hx(pc)} {tr.mnemonic(pc)}"))
        return cells

    # ------------------------------------------------------------------ Cena 8
    def scene_08_encerramento(self):
        # Roteiro: episodes/04-execution.md, Cena 8 (01:25–01:30)
        tl = self.tl
        summary = styled(CAPTIONS["08a"], "scene_title").move_to(P(0, 1.2))
        nxt = styled(CAPTIONS["08b"], "body").move_to(P(0, -1.8))
        tl.play(self.minimap.animate(run_time=0.6).scale(MINIMAP_OUTRO_SCALE).move_to(P(0, MINIMAP_OUTRO_Y)),
                later(0.4, FadeIn(summary, run_time=0.4)))
        tl.at(86.5)
        tl.play(FadeIn(nxt, run_time=0.4),
                self.minimap.boxes["exec"].animate(rate_func=there_and_back, run_time=0.6).scale(1.08))
        tl.at(89.7)
        tl.play(FadeOut(*self.mobjects, run_time=0.3))
