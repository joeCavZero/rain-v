"""Forwarding (EP05+): estágios com fontes numeradas, muxes de operando, caminhos de bypass e grade de hazard.

Geometria: docs/videos/episodes/05-hazards-forwarding-visual.md §0. As lanes ficam nas alturas
de ``decode.ROW_Y`` (L0 em cima), as mesmas do EP03 e do EP04.

* ``HazardGrid`` — instrução (linhas) × ciclo (colunas): em que estágio cada instrução está.
* ``ForwardingDatapath`` — Decode/Issue | Execute | Memory/Writeback com as 4 lanes; em EX e
  Mem/WB, cada lane tem o resultado e o número da sua **fonte** (``central_processing_unit.v:139-150``:
  0..3 = EX L3..L0, 4..7 = Mem/WB L3..L0); à direita, o banco (``RegisterFile``).
* ``OperandMux`` — um operando da instrução em emissão: o mux do ``forwarding_unit`` com a entrada
  do banco (em cima) e a entrada encaminhada (embaixo); a saída é o valor que segue para ID/EX.
  O valor rejeitado continua visível, esmaecido e riscado.
* ``forward_path`` — seta ortogonal da fonte até a entrada encaminhada do mux: sai à direita do
  número da fonte, desce pela calha à direita do estágio, corre por um canal abaixo dos estágios e
  sobe até o mux. Nenhum segmento atravessa uma instrução.
"""

from __future__ import annotations

import numpy as np
from manim import (AnimationGroup, Circle, Create, DashedVMobject, FadeIn, Line, Rectangle, RoundedRectangle,
                   Succession, VGroup, VMobject)

from rainv import theme
from rainv.components.anim import CrossFade, Dim
from rainv.components.decode import ROW_Y
from rainv.components.execute import _wire, mux_shape
from rainv.components.icons import cross_icon
from rainv.components.instruction import InstrToken
from rainv.utils.text import styled

# ---- geometria (05-hazards-forwarding-visual.md §0) -----------------------------------------
STAGE_X = {"issue": (-6.15, -2.75), "exec": (-2.55, 1.05), "memwb": (1.35, 4.95)}
BOX_Y = (-0.5, 2.4)
HEADER_Y = 2.64
LANE_LABEL_X = -6.42
TOKEN_X = {"issue": -4.95, "exec": -1.4, "memwb": 2.5}
RESULT_X = {"exec": 0.25, "memwb": 4.15}
BADGE_X = {"exec": 0.82, "memwb": 4.72}
GUTTER_X = {"exec": 1.2, "memwb": 5.1}
ISSUE_COL_X = -3.3
BANK_LEFT, BANK_TOP, BANK_CELL_W = 5.3, 2.45, 0.64
RESULT_W, RESULT_H, BADGE_R = 0.8, 0.46, 0.17
# operandos (R-MID)
OPERAND_Y = {"rs1": -1.5, "rs2": -2.22}
NAME_LEFT = -6.55
OUT_X, MUX_X, BANK_IN_X = -4.6, -3.8, -2.72
OUT_W, MUX_W, MUX_H, BANK_IN_W, PORT_DY = 0.85, 0.4, 0.72, 0.8, 0.17
FWD_IN_X = -2.2                        # início do toco da entrada encaminhada
CHANNEL_Y = {"rs1": -0.6, "rs2": -0.76}
DESCENT_X = {"rs1": -1.95, "rs2": -1.6}


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


def fmt(v: int) -> str:
    """Valor de dado: decimal até 15, hexadecimal a partir de 16 (0x55, 0xAA, 0x100)."""
    return str(v) if 0 <= v < 16 else f"0x{v:02X}"


def _cell(w: float, h: float, center, stroke: str = theme.GRID, fill: str = theme.SURFACE) -> Rectangle:
    return Rectangle(width=w, height=h, stroke_color=stroke, stroke_width=theme.stroke(2), fill_color=fill,
                     fill_opacity=1).move_to(center)


def strike(mob, color: str = theme.SIG_STALL) -> Line:
    """Tachado horizontal sobre um valor rejeitado (o valor continua legível)."""
    c = mob.get_center()
    half = max(mob.width / 2 + 0.08, 0.14)
    return Line(c + _p(-half, 0), c + _p(half, 0), color=color, stroke_width=theme.stroke(3))


# --------------------------------------------------------------------------------------------
class HazardGrid(VGroup):
    """Instruções (linhas) × ciclos (colunas): o estágio de cada instrução em cada ciclo."""

    def __init__(self, rows: list[str], cycles: list[int], col_x: list[float], row_y: list[float],
                 cycle_label: str, token_x: float = -5.0, cell_w: float = 2.1, cell_h: float = 0.6):
        super().__init__()
        self.col_x, self.row_y, self.cell_w, self.cell_h = dict(zip(cycles, col_x)), list(row_y), cell_w, cell_h
        self.tokens = VGroup(*[InstrToken(t, mode="decode", position=_p(token_x, y)) for t, y in zip(rows, row_y)])
        self.headers = {c: styled(f"{cycle_label} {c}", "mono_small", theme.TEXT_DIM).move_to(
            _p(x, row_y[0] + cell_h / 2 + 0.32)) for c, x in self.col_x.items()}
        self.boxes = {(c, r): _cell(cell_w, cell_h, _p(x, y)) for c, x in self.col_x.items()
                      for r, y in enumerate(row_y)}
        self.add(self.tokens)

    def column(self, c: int) -> VGroup:
        return VGroup(self.headers[c], *[self.boxes[(c, r)] for r in range(len(self.row_y))])

    def cell(self, c: int, r: int, stage: str, text: str, note: str | None = None) -> VGroup:
        """Célula preenchida com a cor do estágio; ``note`` (Inter 26) vai abaixo do nome, menor."""
        box = self.boxes[(c, r)]
        color = theme.STAGE_COLORS[stage]
        fill = box.copy().set_stroke(color, width=theme.stroke(2)).set_fill(color, opacity=0.2 if not note else 0.08)
        t = styled(text, "small", theme.TEXT if not note else theme.TEXT_DIM)
        g = VGroup(fill, t)
        if note:
            n = styled(note, "small", theme.TEXT_DIM)
            if n.width > self.cell_w - 0.1:
                n.scale_to_fit_width(self.cell_w - 0.1)
            pair = VGroup(t, n).arrange(np.array([0, -1, 0]), buff=0.02)
            if pair.height > self.cell_h - 0.1:
                pair.scale_to_fit_height(self.cell_h - 0.1)
            g.add(n)
        VGroup(*g[1:]).move_to(box.get_center())
        return g

    def edge_point(self, c: int, r: int, side: str = "right") -> np.ndarray:
        b = self.boxes[(c, r)]
        return {"right": b.get_right(), "left": b.get_left(), "top": b.get_top(), "bottom": b.get_bottom(),
                "center": b.get_center()}[side]


# --------------------------------------------------------------------------------------------
class ForwardingDatapath(VGroup):
    """Os três estágios com as 4 lanes; tokens, resultados e números de fonte são preenchidos por ciclo."""

    def __init__(self, headers: dict[str, str], bank_header: str):
        super().__init__()
        self.frames, self.headers = VGroup(), VGroup()
        for stage, (x0, x1) in STAGE_X.items():
            color = theme.STAGE_COLORS[stage]
            box = RoundedRectangle(width=x1 - x0, height=BOX_Y[1] - BOX_Y[0], corner_radius=0.12,
                                   stroke_color=color, stroke_width=theme.stroke(2), stroke_opacity=0.7,
                                   fill_color=theme.SURFACE, fill_opacity=0.35)
            box.move_to(_p((x0 + x1) / 2, (BOX_Y[0] + BOX_Y[1]) / 2))
            self.frames.add(box)
            h = styled(headers[stage], "label", color)
            self.headers.add(h.move_to(_p(x0 + 0.05 + h.width / 2, HEADER_Y)))
        self.lane_labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(LANE_LABEL_X, y))
                                    for i, y in enumerate(ROW_Y)])
        self.bank_header = styled(bank_header, "label", theme.ST_MEMWB)
        self.bank_header.move_to(_p(BANK_LEFT + 0.05 + self.bank_header.width / 2, HEADER_Y))
        self.add(self.frames, self.headers, self.lane_labels, self.bank_header)
        # conteúdo por ciclo
        self.tokens: dict[tuple[str, int], VGroup] = {}
        self.results: dict[tuple[str, int], VGroup] = {}
        self.badges: dict[int, VGroup] = {}
        for stage in ("exec", "memwb"):
            for lane, y in enumerate(ROW_Y):
                p = (3 - lane) + (0 if stage == "exec" else 4)
                ring = Circle(radius=BADGE_R, stroke_color=theme.GRID, stroke_width=theme.stroke(2),
                              fill_color=theme.SURFACE_2, fill_opacity=1).move_to(_p(BADGE_X[stage], y))
                num = styled(str(p), "mono_small", theme.TEXT_DIM).move_to(ring.get_center())
                self.badges[p] = VGroup(ring, num)

    # ---- conteúdo ------------------------------------------------------------------------
    def token(self, stage: str, lane: int, text: str | None, bubble_label: str | None = None) -> VGroup:
        """Instrução numa lane (``text`` None = vazia: nada; com ``bubble_label``: contorno tracejado)."""
        pos = _p(TOKEN_X[stage], ROW_Y[lane])
        if text is not None:
            tok = InstrToken(text, mode="decode", stage=stage, position=pos)
        elif bubble_label is not None:
            box = RoundedRectangle(width=2.2, height=0.46, corner_radius=0.2, stroke_color=theme.TEXT_DIM,
                                   stroke_width=theme.stroke(2)).move_to(pos)
            tok = VGroup(DashedVMobject(box, num_dashes=28), styled(bubble_label, "small", theme.TEXT_DIM).move_to(pos))
        else:
            tok = VGroup()
        self.tokens[(stage, lane)] = tok
        return tok

    def result(self, stage: str, lane: int, value: str | None, valid: bool = True) -> VGroup:
        """Resultado da lane (o dado que a fonte oferece). Lane vazia: nada; instrução sem escrita: "—"."""
        g = VGroup()
        if valid:
            cell = _cell(RESULT_W, RESULT_H, _p(RESULT_X[stage], ROW_Y[lane]))
            text = styled(value if value is not None else "—", "mono_small",
                          theme.SIG_DATA if value is not None else theme.TEXT_DIM).move_to(cell.get_center())
            g.add(cell, text)
        self.results[(stage, lane)] = g
        return g

    def badge(self, p: int) -> VGroup:
        return self.badges[p]

    def all_badges(self) -> VGroup:
        return VGroup(*[self.badges[p] for p in range(8)])

    def light_badge(self, p: int, color: str = theme.SIG_FORWARD, run_time: float = 0.3):
        ring, num = self.badges[p]
        return AnimationGroup(ring.animate(run_time=run_time).set_stroke(color, width=theme.stroke(3)),
                              num.animate(run_time=run_time).set_color(color))

    def unlight_badge(self, p: int, run_time: float = 0.3):
        ring, num = self.badges[p]
        return AnimationGroup(ring.animate(run_time=run_time).set_stroke(theme.GRID, width=theme.stroke(2)),
                              num.animate(run_time=run_time).set_color(theme.TEXT_DIM))

    def source_point(self, p: int) -> np.ndarray:
        return self.badges[p][0].get_right()


# --------------------------------------------------------------------------------------------
class OperandMux(VGroup):
    """Mux de um operando: saída à esquerda, entradas à direita (banco em cima, encaminhada embaixo)."""

    def __init__(self, which: str, name: str, bank_value: str, bank_label: str | None = None):
        super().__init__()
        self.which = which
        y = OPERAND_Y[which]
        self.y = y
        self.name = styled(name, "mono_small")
        self.name.move_to(_p(NAME_LEFT + self.name.width / 2, y))
        self.body = mux_shape(MUX_W, MUX_H).rotate(np.pi).move_to(_p(MUX_X, y))
        self.out = _cell(OUT_W, 0.42, _p(OUT_X, y))
        self.out_text = VGroup()
        self.bank_cell = _cell(BANK_IN_W, 0.34, _p(BANK_IN_X, y + PORT_DY))
        self.bank_text = styled(bank_value, "mono_small", theme.SIG_DATA).move_to(self.bank_cell.get_center())
        mux_r = MUX_X + MUX_W / 2
        self.bank_wire = _wire([(BANK_IN_X - BANK_IN_W / 2, y + PORT_DY), (mux_r, y + PORT_DY)], theme.TEXT_DIM, 2)
        self.fwd_wire = _wire([(FWD_IN_X, y - PORT_DY), (mux_r, y - PORT_DY)], theme.GRID, 2)
        self.out_wire = _wire([(MUX_X - MUX_W / 2, y), (OUT_X + OUT_W / 2, y)], theme.TEXT_DIM, 2)
        self.add(self.name, self.out_wire, self.out, self.out_text, self.body, self.bank_wire, self.fwd_wire,
                 self.bank_cell, self.bank_text)
        self.bank_label = None
        if bank_label:
            self.bank_label = styled(bank_label, "small", theme.TEXT_DIM).next_to(self.bank_cell, np.array([0, 1, 0]),
                                                                                  buff=0.06)
            self.add(self.bank_label)
        self.marks = VGroup()
        self.add(self.marks)

    def fwd_input(self) -> np.ndarray:
        """Entrada encaminhada do mux (a seta de forwarding termina aqui, sobre o toco)."""
        return _p(MUX_X + MUX_W / 2, self.y - PORT_DY)

    def set_bank(self, value: str, run_time: float = 0.4):
        target = styled(value, "mono_small", theme.SIG_DATA).move_to(self.bank_cell.get_center())
        return CrossFade(self.bank_text, target, run_time=run_time)

    def select(self, source: str, value: str, run_time: float = 0.5):
        """O mux escolhe ``"fwd"`` ou ``"bank"``; o valor escolhido aparece na saída; o outro é esmaecido."""
        anims = []
        chosen, other = (self.fwd_wire, self.bank_wire) if source == "fwd" else (self.bank_wire, self.fwd_wire)
        color = theme.SIG_FORWARD if source == "fwd" else theme.TEXT
        anims.append(chosen.animate(run_time=run_time).set_color(color))
        anims.append(other.animate(run_time=run_time).set_color(theme.GRID))
        anims.append(self.body.animate(run_time=run_time).set_stroke(color))
        val = styled(value, "mono_small", color if source == "fwd" else theme.SIG_DATA).move_to(self.out.get_center())
        anims.append(CrossFade(self.out_text, val, run_time=run_time))
        anims.append(self.out.animate(run_time=run_time).set_stroke(color, width=theme.stroke(3)))
        return AnimationGroup(*anims)

    def reject_bank(self, note: str | None = None, run_time: float = 0.5):
        """O valor do banco fica visível, esmaecido e riscado (alternativa não selecionada)."""
        s = strike(self.bank_text)
        self.marks.add(s)
        anims = [Dim(VGroup(self.bank_cell, self.bank_text), 0.45, run_time=run_time), Create(s, run_time=run_time)]
        if note:
            n = styled(note, "small", theme.SIG_STALL)
            n.next_to(self.bank_cell, np.array([1, 0, 0]), buff=0.12)
            self.marks.add(n)
            anims.append(FadeIn(n, run_time=run_time))
        return AnimationGroup(*anims)

    def pulse_out(self, run_time: float = 0.5):
        return Succession(self.out.animate(run_time=run_time / 2).set_fill(theme.SIG_FORWARD, opacity=0.35),
                          self.out.animate(run_time=run_time / 2).set_fill(theme.SURFACE, opacity=1))


def forward_path(dp: ForwardingDatapath, p: int, mux: OperandMux, color: str = theme.SIG_FORWARD,
                 dashed: bool = False) -> VGroup:
    """Fonte ``p`` → calha à direita do estágio → canal sob os estágios → mux (entrada encaminhada)."""
    stage = "exec" if p < 4 else "memwb"
    start = dp.source_point(p)
    gx, cy, dx = GUTTER_X[stage], CHANNEL_Y[mux.which], DESCENT_X[mux.which]
    end = mux.fwd_input()
    pts = [(start[0], start[1]), (gx, start[1]), (gx, cy), (dx, cy), (dx, end[1]), (end[0], end[1])]
    path = _wire(pts, color, 4)
    if dashed:
        path[0].become(DashedVMobject(path[0].copy(), num_dashes=40))
    return path


def stub_path(dp: ForwardingDatapath, p: int, length: float = 0.32, color: str = theme.TEXT_DIM) -> VGroup:
    """Começo de um caminho de forwarding que não chega ao mux (fonte sem dado ou superada)."""
    start = dp.source_point(p)
    stage = "exec" if p < 4 else "memwb"
    end = _p(min(start[0] + length, GUTTER_X[stage] + 0.15), start[1])
    line = DashedVMobject(Line(start, end, stroke_width=theme.stroke(3), color=color), num_dashes=4)
    return VGroup(line)


def blocked_mark(dp: ForwardingDatapath, p: int) -> VGroup:
    """✕ no fim do toco de uma fonte que o mux não pode usar."""
    stage = "exec" if p < 4 else "memwb"
    x = dp.source_point(p)
    return cross_icon(0.22, theme.SIG_STALL).move_to(_p(GUTTER_X[stage] + 0.3, x[1]))
