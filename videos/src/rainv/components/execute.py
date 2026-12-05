"""Execute (EP04+): anatomia da lane, as 4 lanes em paralelo, branch unit, previsto × real, kill_mask e penalidade.

Geometria: docs/videos/episodes/04-execute-visual.md §0. As linhas das vistas
por lane ficam nas alturas de ``decode.ROW_Y`` (L0 em cima), as mesmas do EP03.

* ``alu_shape`` / ``mux_shape`` — silhuetas da ALU (chevron) e do mux (trapézio).
* ``ExecutionLaneDiagram`` — uma lane: entradas, muxes de operando, ALU, mux de
  resultado (``wb_sel``) e branch unit; construção em etapas e pulso de dados.
* ``ExecuteLanes`` — as 4 lanes compactas: token, A, B, ALU com a operação e
  resultado ("—" quando o resultado não tem destino: ``reg_write`` = 0 ou x0).
* ``BranchZoom`` — a branch unit de uma lane: comparação e somador do alvo.
* ``PredictionPanel`` — Previsto (tracejado, palpite do Fetch) × Real (sólido,
  calculado em Execute) e a divergência (≠, ✕).
* ``KillMask`` — ``MaskColumn`` do EP03 com bits ``SIG_KILL`` e uma seta de
  escrita por lane: passa (lane efetiva) ou termina numa barra (anulada). A
  escrita bloqueada nunca acontece: nada é escrito e depois desfeito.
* ``LifeCards`` — cartões em sequência (a vida de uma instrução anulada).
* ``CycleGrid`` — estágios × ciclos, com chaves para bolhas e atraso.
"""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, AnimationGroup, Arrow, Brace, Circle, Create, DashedVMobject, Dot,
                   FadeIn, FadeOut, Line, MoveAlongPath, Polygon, Rectangle, RoundedRectangle, Succession, VGroup,
                   VMobject, there_and_back)

from rainv import theme
from rainv.components.anim import CrossFade
from rainv.components.decode import FOOTER_Y, HEADER_Y, ROW_Y, MaskColumn
from rainv.components.icons import cross_icon
from rainv.components.instruction import InstrToken
from rainv.utils.text import styled

EMPTY = "—"


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


def alu_shape(width: float, height: float, color: str = theme.ST_EXEC, stroke_px: float = 3) -> Polygon:
    """ALU em chevron: borda esquerda com o entalhe, saída em ponta truncada à direita."""
    w, h = width / 2, height / 2
    notch = min(0.18 * height, 0.22)
    pts = [(-w, h), (w, h / 2.2), (w, -h / 2.2), (-w, -h), (-w, -notch), (-w + 0.28 * width, 0), (-w, notch)]
    return Polygon(*[_p(x, y) for x, y in pts], stroke_color=color, stroke_width=theme.stroke(stroke_px),
                   fill_color=theme.SURFACE, fill_opacity=1)


def mux_shape(width: float, height: float, color: str = theme.TEXT_DIM) -> Polygon:
    """Mux em trapézio: entradas à esquerda (lado maior), saída à direita."""
    w, h = width / 2, height / 2
    d = min(0.22 * height, 0.22)
    pts = [(-w, h), (w, h - d), (w, -h + d), (-w, -h)]
    return Polygon(*[_p(x, y) for x, y in pts], stroke_color=color, stroke_width=theme.stroke(3),
                   fill_color=theme.SURFACE, fill_opacity=1)


def _wire(points, color: str = theme.TEXT_DIM, px: float = theme.BUS_PX, tip: bool = True) -> VMobject:
    pts = [_p(*q) for q in points]
    if tip and len(pts) == 2:
        return Arrow(pts[0], pts[1], buff=0, color=color, stroke_width=theme.stroke(px), tip_length=0.12,
                     max_tip_length_to_length_ratio=0.5, max_stroke_width_to_length_ratio=100)
    m = VMobject(stroke_color=color, stroke_width=theme.stroke(px))
    if not tip:
        m.set_points_as_corners(pts)
        return m
    # polilinha + seta no último segmento
    m.set_points_as_corners(pts[:-1])
    head = Arrow(pts[-2], pts[-1], buff=0, color=color, stroke_width=theme.stroke(px), tip_length=0.12,
                 max_tip_length_to_length_ratio=0.5, max_stroke_width_to_length_ratio=100)
    return VGroup(m, head)


def _cell(w: float, h: float, center, color: str = theme.GRID) -> Rectangle:
    return Rectangle(width=w, height=h, stroke_color=color, stroke_width=theme.stroke(2), fill_color=theme.SURFACE,
                     fill_opacity=1).move_to(center)


# --------------------------------------------------------------------------------------------
class ExecutionLaneDiagram(VGroup):
    """Datapath de uma lane (``execution_lane.v:36-76``), construído em etapas.

    ``labels`` = textos do roteiro: title, rs1, pc, rs2, imm, src_pc, src_imm, alu, pc4, wb_sel, result,
    branch, taken, target. Partes: ``inputs``, ``muxes``, ``alu``, ``result_mux``, ``branch``.
    """

    IN_LABEL_RIGHT, IN_Y = -4.05, (2.0, 1.5, 0.7, 0.2)
    TAP_X, MUX_X, MUX_W, MUX_H, MUX_Y = -3.75, -3.2, 0.45, 0.95, (1.75, 0.45)
    ALU_C, ALU_W, ALU_H = (-1.3, 1.1), 1.1, 1.9
    RMUX_X, RMUX_W, RMUX_H, RMUX_IN = 1.1, 0.45, 1.3, (1.5, 1.1, 0.7)
    BR_X, BR_Y, BR_W, BR_H = -1.0, -0.35, 2.4, 0.6

    def __init__(self, labels: dict[str, str], dx: float = 0.0):
        super().__init__()
        L = labels
        self.dx = dx
        self.title = styled(L["title"], "label").move_to(_p(-0.45, HEADER_Y))
        # entradas
        self.inputs = VGroup()
        names = (L["rs1"], L["pc"], L["rs2"], L["imm"])
        mux_left = self.MUX_X - self.MUX_W / 2
        self.in_wires = []
        for name, y in zip(names, self.IN_Y):
            t = styled(name, "mono_small", theme.TEXT)
            t.move_to(_p(self.IN_LABEL_RIGHT - t.width / 2, y))
            w = _wire([(self.IN_LABEL_RIGHT + 0.08, y), (mux_left, y)])
            self.in_wires.append(w)
            self.inputs.add(t, w)
        # muxes de operando + controles
        self.muxes = VGroup()
        self.mux_a = mux_shape(self.MUX_W, self.MUX_H).move_to(_p(self.MUX_X, self.MUX_Y[0]))
        self.mux_b = mux_shape(self.MUX_W, self.MUX_H).move_to(_p(self.MUX_X, self.MUX_Y[1]))
        src_pc = styled(L["src_pc"], "mono_small", theme.TEXT_DIM).move_to(_p(self.MUX_X, self.mux_a.get_top()[1] + 0.25))
        src_imm = styled(L["src_imm"], "mono_small", theme.TEXT_DIM)
        src_imm.move_to(_p(-2.9, self.mux_b.get_bottom()[1] - 0.22))
        ctl_a = _wire([(self.MUX_X, src_pc.get_bottom()[1] - 0.03), (self.MUX_X, self.mux_a.get_top()[1] - 0.05)],
                      px=theme.CONTROL_PX)
        ctl_b = _wire([(self.MUX_X, src_imm.get_top()[1] + 0.03), (self.MUX_X, self.mux_b.get_bottom()[1] + 0.05)],
                      px=theme.CONTROL_PX)
        self.muxes.add(self.mux_a, self.mux_b, src_pc, src_imm, ctl_a, ctl_b)
        # ALU
        ax, ay = self.ALU_C
        self.alu_body = alu_shape(self.ALU_W, self.ALU_H).move_to(_p(ax, ay))
        alu_left = ax - self.ALU_W / 2
        self.wire_a = _wire([(self.MUX_X + self.MUX_W / 2, self.MUX_Y[0]), (alu_left, self.MUX_Y[0])])
        self.wire_b = _wire([(self.MUX_X + self.MUX_W / 2, self.MUX_Y[1]), (alu_left, self.MUX_Y[1])])
        alu_lbl = styled(L["alu"], "label", theme.ST_EXEC).move_to(_p(ax + 0.08, ay))
        self.alu = VGroup(self.wire_a, self.wire_b, self.alu_body, alu_lbl)
        # mux de resultado
        rx = self.RMUX_X
        self.rmux = mux_shape(self.RMUX_W, self.RMUX_H).move_to(_p(rx, ay))
        r_left = rx - self.RMUX_W / 2
        alu_out = (ax + self.ALU_W / 2, ay)
        self.wire_alu = _wire([alu_out, (-0.3, ay), (-0.3, self.RMUX_IN[0]), (r_left, self.RMUX_IN[0])])
        pc4 = styled(L["pc4"], "mono_small").move_to(_p(0.35, self.RMUX_IN[1]))
        imm2 = styled(L["imm"], "mono_small").move_to(_p(0.35, self.RMUX_IN[2]))
        w_pc4 = _wire([(pc4.get_right()[0] + 0.05, self.RMUX_IN[1]), (r_left, self.RMUX_IN[1])])
        w_imm = _wire([(imm2.get_right()[0] + 0.05, self.RMUX_IN[2]), (r_left, self.RMUX_IN[2])])
        wb = styled(L["wb_sel"], "mono_small", theme.TEXT_DIM).move_to(_p(rx, self.rmux.get_bottom()[1] - 0.25))
        ctl_wb = _wire([(rx, wb.get_top()[1] + 0.03), (rx, self.rmux.get_bottom()[1] + 0.05)], px=theme.CONTROL_PX)
        self.out_wire = _wire([(rx + self.RMUX_W / 2, ay), (2.2, ay)])
        res = styled(L["result"], "label").move_to(_p(0, ay))
        res.move_to(_p(2.3 + res.width / 2, ay))
        self.result_mux = VGroup(self.wire_alu, pc4, imm2, w_pc4, w_imm, self.rmux, wb, ctl_wb, self.out_wire, res)
        # branch unit: entradas próprias (antes dos muxes), saídas taken / target
        bx, by = self.BR_X, self.BR_Y
        box = RoundedRectangle(width=self.BR_W, height=self.BR_H, corner_radius=0.08, stroke_color=theme.SIG_BRANCH,
                               stroke_width=theme.stroke(3), fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(bx, by))
        b_lbl = styled(L["branch"], "label", theme.SIG_BRANCH).move_to(box.get_center())
        tap_bottom = by - 0.15
        taps = VGroup(*[Dot(_p(self.TAP_X, y), radius=0.04, color=theme.TEXT_DIM) for y in self.IN_Y])
        tap_line = _wire([(self.TAP_X, self.IN_Y[0]), (self.TAP_X, tap_bottom), (box.get_left()[0], tap_bottom)],
                         px=theme.CONTROL_PX)
        b_right = box.get_right()[0]
        tk = styled(L["taken"], "mono_small", theme.SIG_BRANCH)
        tg = styled(L["target"], "mono_small", theme.SIG_BRANCH)
        tk.move_to(_p(b_right + 0.85 + tk.width / 2, by + 0.14))
        tg.move_to(_p(b_right + 0.85 + tg.width / 2, by - 0.16))
        w_tk = _wire([(b_right, by + 0.14), (b_right + 0.75, by + 0.14)], color=theme.SIG_BRANCH, px=theme.CONTROL_PX)
        w_tg = _wire([(b_right, by - 0.16), (b_right + 0.75, by - 0.16)], color=theme.SIG_BRANCH, px=theme.CONTROL_PX)
        self.branch = VGroup(taps, tap_line, box, b_lbl, w_tk, w_tg, tk, tg)
        self.add(self.title, self.inputs, self.muxes, self.alu, self.result_mux, self.branch)
        self.shift(RIGHT * dx)

    def pulse(self, run_time: float = 1.4):
        """Um pulso de dados: rs1 → mux A → ALU → mux de resultado → resultado."""
        ax, ay = self.ALU_C
        pts = [(self.IN_LABEL_RIGHT + 0.08, self.IN_Y[0]), (self.MUX_X, self.IN_Y[0]), (self.MUX_X, self.MUX_Y[0]),
               (ax, self.MUX_Y[0]), (ax, ay), (-0.3, ay), (-0.3, self.RMUX_IN[0]), (self.RMUX_X, self.RMUX_IN[0]),
               (self.RMUX_X, ay), (2.2, ay)]
        path = VMobject().set_points_as_corners([_p(*q) for q in pts]).shift(RIGHT * self.dx)
        dot = Dot(path.get_start(), radius=0.08, color=theme.SIG_DATA)
        flashes = [part.animate(rate_func=there_and_back, run_time=0.4).set_stroke(theme.TEXT)
                   for part in (self.mux_a, self.alu_body, self.rmux)]
        return Succession(FadeIn(dot, run_time=0.1), MoveAlongPath(dot, path, run_time=run_time),
                          FadeOut(dot, run_time=0.1)), AnimationGroup(*flashes, lag_ratio=0.35)


# --------------------------------------------------------------------------------------------
class ExecuteLanes(VGroup):
    """As 4 lanes compactas, L0 em cima (``ROW_Y``)."""

    def __init__(self, headers: dict[str, str], label_x: float = -6.4, token_x: float = -5.0,
                 a_x: float = -3.25, b_x: float = -2.55, op_x: float = -1.55, res_x: float = -0.55):
        super().__init__()
        self.token_x, self.a_x, self.b_x, self.op_x, self.res_x = token_x, a_x, b_x, op_x, res_x
        self.labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(label_x, y))
                               for i, y in enumerate(ROW_Y)])
        self.headers = VGroup(*[styled(headers[k], "mono_small", theme.TEXT_DIM).move_to(_p(x, HEADER_Y))
                                for k, x in (("a", a_x), ("b", b_x), ("op", op_x), ("result", res_x))])
        self.frames = []  # por lane: VGroup(A, B, ALU, resultado)
        for y in ROW_Y:
            self.frames.append(VGroup(_cell(0.62, 0.46, _p(a_x, y)), _cell(0.62, 0.46, _p(b_x, y)),
                                      alu_shape(0.9, 0.5, stroke_px=2).move_to(_p(op_x, y)),
                                      _cell(0.8, 0.46, _p(res_x, y))))
        self.frame_group = VGroup(*self.frames)
        self.tokens: list[InstrToken | None] = [None] * 4
        self.values: list[VGroup] = [VGroup() for _ in range(4)]  # A, B, op, resultado (textos)
        self.crosses: list = [None] * 4
        self.add(self.labels, self.headers, self.frame_group)

    # ---- peças ------------------------------------------------------------------------
    def make_token(self, lane: int, text: str, branch: bool = False) -> InstrToken:
        tok = InstrToken(text, mode="decode", stage="exec", position=_p(self.token_x, ROW_Y[lane]))
        if branch:
            tok.box.set_stroke(theme.SIG_BRANCH).set_fill(theme.SIG_BRANCH, opacity=theme.TOKEN_FILL_OPACITY)
        return tok

    def row(self, lane: int) -> VGroup:
        g = VGroup(self.frames[lane], self.values[lane])
        if self.tokens[lane] is not None:
            g.add(self.tokens[lane])
        return g

    def result_cell(self, lane: int):
        return self.frames[lane][3]

    # ---- animações --------------------------------------------------------------------
    def fill_tokens(self, lanes, run_time: float = 0.6):
        anims = []
        for ln in lanes:
            if not ln.valid:
                continue
            tok = self.make_token(ln.lane, ln.text, branch=ln.branch is not None)
            self.tokens[ln.lane] = tok
            anims.append(FadeIn(tok, scale=0.95, run_time=run_time))
        return AnimationGroup(*anims)

    def _text(self, value, x: float, lane: int, color: str = theme.SIG_DATA, style: str = "mono_small"):
        return styled(str(value), style, color).move_to(_p(x, ROW_Y[lane]))

    def fill_operands(self, lanes, run_time: float = 0.5):
        anims = []
        for ln in lanes:
            if not ln.valid:
                continue
            a, b = self._text(ln.a, self.a_x, ln.lane), self._text(ln.b, self.b_x, ln.lane)
            self.values[ln.lane].add(a, b)
            anims += [FadeIn(a, shift=RIGHT * 0.15, run_time=run_time), FadeIn(b, shift=RIGHT * 0.15, run_time=run_time)]
        return AnimationGroup(*anims)

    def fill_ops(self, lanes, run_time: float = 0.4):
        anims = []
        for ln in lanes:
            if not ln.valid:
                continue
            op = self._text(ln.op, self.op_x + 0.1, ln.lane, theme.ST_EXEC)
            self.values[ln.lane].add(op)
            anims.append(FadeIn(op, run_time=run_time))
        return AnimationGroup(*anims)

    def fill_results(self, lanes, run_time: float = 0.5):
        """Resultado de EX; "—" quando não há destino (rd = None). Todos no mesmo instante, com flash ST_EXEC."""
        anims = []
        for ln in lanes:
            if not ln.valid:
                continue
            has_dest = ln.rd is not None
            txt = self._text(ln.result if has_dest else EMPTY, self.res_x, ln.lane,
                             theme.TEXT if has_dest else theme.TEXT_DIM, "code" if has_dest else "mono_small")
            self.values[ln.lane].add(txt)
            cell = self.result_cell(ln.lane)
            anims += [FadeIn(txt, scale=1.1, run_time=run_time),
                      cell.animate(rate_func=there_and_back, run_time=run_time).set_stroke(theme.ST_EXEC,
                                                                                          width=theme.stroke(4))]
        return AnimationGroup(*anims)

    def kill(self, lane: int, run_time: float = 0.8):
        """M5: contorno SIG_KILL, ✕ e texto TEXT_DIM; o resultado calculado continua visível, apagado."""
        tok = self.tokens[lane]
        cross = cross_icon(0.22).move_to(_p(tok.box.get_right()[0] + 0.17, ROW_Y[lane]))
        self.crosses[lane] = cross
        anims = [tok.box.animate(run_time=run_time).set_stroke(theme.SIG_KILL).set_fill(theme.SIG_KILL, opacity=0.12),
                 tok.label.animate(run_time=run_time).set_color(theme.TEXT_DIM),
                 FadeIn(cross, scale=1.3, run_time=run_time)]
        anims += [v.animate(run_time=run_time).set_color(theme.TEXT_DIM).set_opacity(0.6) for v in self.values[lane]]
        return AnimationGroup(*anims)

    def tick_out(self, lanes, run_time: float = 0.8):
        """Tique: lanes efetivas saem para a direita (seguem para Mem/WB); anuladas fazem FadeOut (M5)."""
        anims = []
        for ln in lanes:
            if not ln.valid:
                continue
            parts = [self.tokens[ln.lane], *self.values[ln.lane]]
            if self.crosses[ln.lane] is not None:
                parts.append(self.crosses[ln.lane])
            for m in parts:
                if ln.effective:
                    anims.append(FadeOut(m, shift=RIGHT * 0.8, run_time=run_time))
                else:
                    anims.append(FadeOut(m, run_time=run_time))
            self.tokens[ln.lane] = None
            self.values[ln.lane] = VGroup()
            self.crosses[ln.lane] = None
        return AnimationGroup(*anims)


# --------------------------------------------------------------------------------------------
class BranchZoom(VGroup):
    """Branch unit de uma lane: ``rs1``/``rs2`` → "=" → ``taken``; ``PC`` + ``imm`` → alvo."""

    def __init__(self, title: str, rs: tuple[str, str], taken: str, addends: tuple[str, str], target: str,
                 target_label: str, x0: float = 1.8, x1: float = 6.6, y0: float = -0.6, y1: float = 2.6):
        super().__init__()
        cx = (x0 + x1) / 2
        self.frame = RoundedRectangle(width=x1 - x0, height=y1 - y0, corner_radius=theme.BLOCK_CORNER_RADIUS,
                                      stroke_color=theme.SIG_BRANCH, stroke_width=theme.stroke(3),
                                      fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(cx, (y0 + y1) / 2))
        self.title = styled(title, "label", theme.SIG_BRANCH).move_to(_p(cx, y1 - 0.3))
        in_x, op_x, out_x = x0 + 0.95, x0 + 2.3, x0 + 3.25
        cy, ay = y1 - 1.0, y0 + 0.85
        # comparação
        r1 = styled(rs[0], "mono_small").move_to(_p(in_x, cy + 0.22))
        r2 = styled(rs[1], "mono_small").move_to(_p(in_x, cy - 0.22))
        self.cmp = VGroup(Circle(radius=0.26, stroke_color=theme.TEXT_DIM, stroke_width=theme.stroke(3),
                                 fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(op_x, cy)),
                          styled("=", "value").move_to(_p(op_x, cy)))
        w1 = _wire([(r1.get_right()[0] + 0.08, cy + 0.22), (op_x - 0.26, cy + 0.05)], px=theme.CONTROL_PX, tip=False)
        w2 = _wire([(r2.get_right()[0] + 0.08, cy - 0.22), (op_x - 0.26, cy - 0.05)], px=theme.CONTROL_PX, tip=False)
        self.taken = styled(taken, "value", theme.SIG_BRANCH)
        self.taken.move_to(_p(out_x + self.taken.width / 2 - 0.2, cy))
        w3 = _wire([(op_x + 0.26, cy), (self.taken.get_left()[0] - 0.08, cy)], color=theme.SIG_BRANCH,
                   px=theme.CONTROL_PX)
        self.compare_in = VGroup(r1, r2, w1, w2)
        self.compare_out = VGroup(w3, self.taken)
        # somador do alvo
        a1 = styled(addends[0], "mono_small").move_to(_p(in_x, ay + 0.22))
        a2 = styled(addends[1], "mono_small").move_to(_p(in_x, ay - 0.22))
        self.adder = VGroup(Circle(radius=0.26, stroke_color=theme.TEXT_DIM, stroke_width=theme.stroke(3),
                                   fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(op_x, ay)),
                            styled("+", "value").move_to(_p(op_x, ay)))
        v1 = _wire([(a1.get_right()[0] + 0.08, ay + 0.22), (op_x - 0.26, ay + 0.05)], px=theme.CONTROL_PX, tip=False)
        v2 = _wire([(a2.get_right()[0] + 0.08, ay - 0.22), (op_x - 0.26, ay - 0.05)], px=theme.CONTROL_PX, tip=False)
        self.target = styled(target, "value", theme.SIG_BRANCH)
        self.target.move_to(_p(out_x + self.target.width / 2 - 0.2, ay))
        v3 = _wire([(op_x + 0.26, ay), (self.target.get_left()[0] - 0.08, ay)], color=theme.SIG_BRANCH,
                   px=theme.CONTROL_PX)
        self.target_label = styled(target_label, "small", theme.TEXT_DIM).next_to(self.target, DOWN, buff=0.12)
        self.adder_in = VGroup(a1, a2, v1, v2)
        self.adder_out = VGroup(v3, self.target, self.target_label)
        self.add(self.frame, self.title)

    def compare(self, run_time: float = 0.6):
        lit = self.cmp[0].copy().set_stroke(theme.SIG_BRANCH).set_fill(theme.SIG_BRANCH, opacity=0.25)
        return Succession(AnimationGroup(FadeIn(self.compare_in, run_time=run_time), FadeIn(self.cmp, run_time=run_time)),
                          AnimationGroup(self.cmp[0].animate(run_time=run_time).become(lit),
                                         FadeIn(self.compare_out, shift=RIGHT * 0.15, run_time=run_time)))

    def add_target(self, run_time: float = 0.6):
        lit = self.adder[0].copy().set_stroke(theme.SIG_BRANCH).set_fill(theme.SIG_BRANCH, opacity=0.25)
        return Succession(AnimationGroup(FadeIn(self.adder_in, run_time=run_time), FadeIn(self.adder, run_time=run_time)),
                          AnimationGroup(self.adder[0].animate(run_time=run_time).become(lit),
                                         FadeIn(self.adder_out, shift=RIGHT * 0.15, run_time=run_time)))

    def contents(self) -> VGroup:
        return VGroup(self.compare_in, self.cmp, self.compare_out, self.adder_in, self.adder, self.adder_out)


# --------------------------------------------------------------------------------------------
class PredictionPanel(VGroup):
    """Previsto (contorno tracejado SIG_BRANCH) × Real (sólido ST_EXEC) e a divergência (≠, ✕ SIG_STALL)."""

    def __init__(self, names: tuple[str, str], values: tuple[str, str], notes: tuple[str, str],
                 left: float = 1.9, ys: tuple[float, float] = (2.2, 1.15), box_x: float = 3.75):
        super().__init__()
        self.rows = []
        for k, (name, value, note, y) in enumerate(zip(names, values, notes, ys)):
            color = theme.SIG_BRANCH if k == 0 else theme.ST_EXEC
            lbl = styled(name, "label").move_to(_p(left, y))
            lbl.move_to(_p(left + lbl.width / 2, y))
            box = RoundedRectangle(width=1.15, height=0.5, corner_radius=0.08, stroke_color=color,
                                   stroke_width=theme.stroke(3), fill_opacity=0).move_to(_p(box_x, y))
            if k == 0:
                box = DashedVMobject(box, num_dashes=26)
            val = styled(value, "value", color).move_to(_p(box_x, y))
            nt = styled(note, "small", theme.TEXT_DIM)
            nt.move_to(_p(left + nt.width / 2, y - 0.43))
            self.rows.append(VGroup(lbl, box, val, nt))
        self.predicted, self.actual = self.rows
        mid = (ys[0] + ys[1]) / 2
        neq = styled("≠", "scene_title", theme.SIG_STALL).move_to(_p(box_x + 1.15, mid + 0.05))
        self.divergence = VGroup(neq, cross_icon(0.3, theme.SIG_STALL).move_to(_p(box_x + 1.75, mid)))
        self.add(*self.rows, self.divergence)

    def value_box(self, k: int):
        return self.rows[k][1]


# --------------------------------------------------------------------------------------------
class KillMask(MaskColumn):
    """``kill_mask`` em coluna (bits SIG_KILL, palavra do RTL no rodapé) + seta de escrita por lane.

    ``write_gates(effective)``: em cada lane, uma seta curta depois da coluna; nas efetivas ela passa
    (SIG_OK), nas anuladas termina numa barra (⊣ SIG_KILL) — a escrita não acontece.
    """

    def __init__(self, name: str, bits: list[bool], x: float, cell: float = 0.42):
        super().__init__(name, bits, x, on_color=theme.SIG_KILL, cell=cell)
        self.gates = VGroup()

    def write_gates(self, effective: list[bool], length: float = 0.6) -> VGroup:
        g = VGroup()
        x0 = self.col_x + 0.25
        for lane, y in enumerate(ROW_Y):
            if effective[lane]:
                g.add(_wire([(x0, y), (x0 + length, y)], color=theme.SIG_OK, px=3))
            else:
                g.add(VGroup(Line(_p(x0, y), _p(x0 + length * 0.6, y), color=theme.SIG_KILL,
                                  stroke_width=theme.stroke(3)),
                             Line(_p(x0 + length * 0.6, y + 0.16), _p(x0 + length * 0.6, y - 0.16),
                                  color=theme.SIG_KILL, stroke_width=theme.stroke(5))))
        self.gates = g
        return g


# --------------------------------------------------------------------------------------------
class LifeCards(VGroup):
    """Cartões em sequência, com setas: ``items`` = ``[(título, detalhe, cor do detalhe)]``."""

    def __init__(self, items, xs, y: float, width: float = 2.25, height: float = 1.0):
        super().__init__()
        self.cards, self.arrows = [], []
        for k, ((title, detail, color), x) in enumerate(zip(items, xs)):
            box = RoundedRectangle(width=width, height=height, corner_radius=0.1, stroke_color=theme.GRID,
                                   stroke_width=theme.stroke(2), fill_color=theme.SURFACE, fill_opacity=1)
            box.move_to(_p(x, y))
            t = styled(title, "small").move_to(_p(x, y + 0.2))
            d = styled(detail, "mono_small", color).move_to(_p(x, y - 0.2))
            card = VGroup(box, t, d)
            self.cards.append(card)
            self.add(card)
            if k:
                prev = self.cards[k - 1][0]
                a = _wire([(prev.get_right()[0] + 0.04, y), (box.get_left()[0] - 0.04, y)], px=3)
                self.arrows.append(a)
                self.add(a)

    def reveal(self, k: int, run_time: float = 0.5):
        anims = [FadeIn(self.cards[k], shift=RIGHT * 0.15, run_time=run_time)]
        if k:
            anims.append(Create(self.arrows[k - 1], run_time=run_time * 0.6))
        return AnimationGroup(*anims)


# --------------------------------------------------------------------------------------------
class CycleGrid(VGroup):
    """Estágios (linhas) × ciclos (colunas); ``cell(c, row, text, kind)`` preenche uma célula.

    ``kind``: ``"instr"`` (mono, cor do estágio), ``"note"`` (Inter 26 ``TEXT_DIM``: bolha, vazia, espera,
    descartadas) ou ``"killed"`` (como ``note``, com contorno SIG_KILL).
    """

    def __init__(self, stages: list[tuple[str, str]], cycles: list[int], col_x: list[float], row_y: list[float],
                 label_x: float = -6.4, cell_w: float = 1.8, cell_h: float = 0.62, cycle_fmt: str = "{c}"):
        super().__init__()
        self.stages, self.col_x, self.row_y, self.cell_w, self.cell_h = stages, dict(zip(cycles, col_x)), row_y, cell_w, cell_h
        self.labels = VGroup()
        for (name, _), y in zip(stages, row_y):
            t = styled(name, "label")
            self.labels.add(t.move_to(_p(label_x + t.width / 2, y)))
        self.headers = {c: styled(cycle_fmt.format(c=c), "mono_small", theme.TEXT_DIM).move_to(
            _p(x, row_y[0] + cell_h / 2 + 0.3)) for c, x in self.col_x.items()}
        self.boxes = {}
        for c, x in self.col_x.items():
            for r, y in enumerate(row_y):
                self.boxes[(c, r)] = _cell(cell_w, cell_h, _p(x, y))
        self.add(self.labels)
        self.contents: dict[tuple[int, int], VGroup] = {}

    def column_frame(self, c: int) -> VGroup:
        return VGroup(self.headers[c], *[self.boxes[(c, r)] for r in range(len(self.row_y))])

    def cell(self, c: int, r: int, text: str, kind: str = "instr") -> VGroup:
        box = self.boxes[(c, r)]
        stage_color = theme.STAGE_COLORS[self.stages[r][1]]
        if kind == "instr":
            t = styled(text, "mono_small", theme.TEXT)
            if t.width > self.cell_w - 0.12:
                t.scale_to_fit_width(self.cell_w - 0.12)
            fill = box.copy().set_stroke(stage_color, width=theme.stroke(2)).set_fill(stage_color, opacity=0.2)
        else:
            t = styled(text, "small", theme.TEXT_DIM)
            fill = box.copy()
            if kind == "killed":
                fill.set_stroke(theme.SIG_KILL, width=theme.stroke(2))
        g = VGroup(fill, t.move_to(box.get_center()))
        self.contents[(c, r)] = g
        return g

    def brace(self, c0: int, c1: int, r: int, text: str, color: str, direction=DOWN) -> VGroup:
        cells = VGroup(self.boxes[(c0, r)], self.boxes[(c1, r)])
        b = Brace(cells, direction=direction, buff=0.08, color=color)
        t = styled(text, "small", theme.TEXT if color != theme.SIG_KILL else theme.TEXT_DIM)
        t.next_to(b, direction, buff=0.08)
        return VGroup(b, t)
