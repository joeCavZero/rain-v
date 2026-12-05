"""Memory/Writeback (EP06+): lanes do estágio, RAM de dados com 4 portas, cadeia de bypass,
mux do writeback e linha do tempo de aposentadoria.

Geometria: docs/videos/episodes/06-memory-writeback-visual.md §0. As lanes ficam nas alturas de
``decode.ROW_Y`` (L0 em cima), as mesmas do EP03–EP05.

* ``MemWBView`` — o estágio por lane, da esquerda para a direita: a instrução (registrador
  EX/MEM), o resultado de Execute (para load/store, o endereço), o dado do store, a **RAM** (uma
  porta de entrada e uma de saída por lane), o que a porta devolve, o dado que vai para o banco
  (e de onde ele vem) e a máscara ``write_enable``; à direita, o banco (``RegisterFile``).
* ``RamBlock`` — um recorte das 256 palavras da RAM (endereço e valor); a escrita só aparece no
  tique (a RAM grava na borda, ``memory_4wide.v:75-85``).
* ``BypassChain`` — a cadeia de uma porta de leitura (``memory_4wide.v:54-70``): estágios em
  sequência, cada um com o valor depois dele.
* ``WritebackMux`` — o mux de uma lane: entrada "Execute" e entrada "memória", saída para o banco.
* ``RetireTimeline`` — ciclos × lanes: aposenta e escreve / aposenta sem escrever / anulada.
"""

from __future__ import annotations

import numpy as np
from manim import (AnimationGroup, Circle, Create, DashedVMobject, FadeIn, Line, Rectangle, RoundedRectangle,
                   Succession, VGroup)

from rainv import theme
from rainv.components.anim import CrossFade, Dim
from rainv.components.decode import ROW_Y
from rainv.components.execute import _wire, mux_shape
from rainv.components.icons import cross_icon
from rainv.components.instruction import InstrToken
from rainv.utils.text import styled

# ---- geometria (06-memory-writeback-visual.md §0) -------------------------------------------
FRAME_X, BOX_Y = (-6.15, 5.0), (-0.5, 2.4)
HEADER_Y = 2.64
LANE_LABEL_X = -6.42
TOKEN_X = -4.95
COL_X = {"exec": -3.15, "store": -1.85, "read": 1.65, "wb": 2.75, "source": 3.72, "we": 4.6}
COL_W = {"exec": 0.85, "store": 0.85, "read": 0.8, "wb": 0.85}
CELL_H = 0.42
RAM_X, RAM_Y = (-0.95, 1.05), (-0.45, 2.35)
RAM_ROW_Y0, RAM_ROW_STEP = 2.05, 0.48
RAM_ADDR_X, RAM_VAL_X, RAM_VAL_W = -0.45, 0.5, 0.7
RAM_IN_X, RAM_OUT_X = RAM_X[0] + 0.12, RAM_X[1] - 0.08
BANK_LEFT, BANK_TOP, BANK_CELL_W = 5.25, 2.45, 0.65
# R-MID
CHAIN_Y, CHAIN_TITLE_DY = -1.75, 0.38
MUX_Y = -1.75


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


def fmt(v: int) -> str:
    """Valor de dado: decimal até 15, hexadecimal a partir de 16 (0x55, 0xAA, 0x110)."""
    return str(v) if 0 <= v < 16 else f"0x{v:02X}"


def addr(v: int) -> str:
    """Endereço: sempre hexadecimal (0x100)."""
    return f"0x{v:X}"


def _cell(w: float, h: float, center, stroke: str = theme.GRID, fill: str = theme.SURFACE) -> Rectangle:
    return Rectangle(width=w, height=h, stroke_color=stroke, stroke_width=theme.stroke(2), fill_color=fill,
                     fill_opacity=1).move_to(center)


def value_cell(text: str | None, center, w: float, color: str = theme.SIG_DATA) -> VGroup:
    """Célula com valor; ``None`` = "—" (a lane é válida, mas não há valor para esta coluna)."""
    box = _cell(w, CELL_H, center)
    t = styled(text if text is not None else "—", "mono_small", color if text is not None else theme.TEXT_DIM)
    if t.width > w - 0.08:
        t.scale_to_fit_width(w - 0.08)
    return VGroup(box, t.move_to(box.get_center()))


# --------------------------------------------------------------------------------------------
class RamBlock(VGroup):
    """Recorte da RAM de dados: uma linha por palavra (endereço à esquerda, valor à direita)."""

    def __init__(self, header: str, addresses: list[int], values: list[int], note: str | None = None):
        super().__init__()
        x0, x1 = RAM_X
        y0, y1 = RAM_Y
        self.box = RoundedRectangle(width=x1 - x0, height=y1 - y0, corner_radius=0.1, stroke_color=theme.ST_MEMWB,
                                    stroke_width=theme.stroke(3), fill_color=theme.SURFACE_2, fill_opacity=1)
        self.box.move_to(_p((x0 + x1) / 2, (y0 + y1) / 2))
        self.header = styled(header, "label", theme.ST_MEMWB).move_to(_p((x0 + x1) / 2, HEADER_Y))
        self.addresses = list(addresses)
        self.values = dict(zip(addresses, values))
        self.labels, self.cells, self.texts = VGroup(), VGroup(), VGroup()
        for k, a in enumerate(addresses):
            y = RAM_ROW_Y0 - RAM_ROW_STEP * k
            self.labels.add(styled(addr(a), "mono_small", theme.TEXT_DIM).move_to(_p(RAM_ADDR_X, y)))
            cell = _cell(RAM_VAL_W, 0.38, _p(RAM_VAL_X, y))
            self.cells.add(cell)
            self.texts.add(styled(fmt(self.values[a]), "mono_small", theme.SIG_DATA).move_to(cell.get_center()))
        self.add(self.box, self.header, self.labels, self.cells, self.texts)
        self.note = None
        if note:
            self.note = styled(note, "small", theme.TEXT_DIM)
            if self.note.width > x1 - x0 - 0.12:
                self.note.scale_to_fit_width(x1 - x0 - 0.12)
            self.note.move_to(_p((x0 + x1) / 2, y0 + 0.17))
            self.add(self.note)

    def row_y(self, a: int) -> float:
        return RAM_ROW_Y0 - RAM_ROW_STEP * self.addresses.index(a)

    def cell(self, a: int) -> Rectangle:
        return self.cells[self.addresses.index(a)]

    def label(self, a: int):
        return self.labels[self.addresses.index(a)]

    def row(self, a: int) -> VGroup:
        i = self.addresses.index(a)
        return VGroup(self.labels[i], self.cells[i], self.texts[i])

    def set_values(self, values: dict[int, int]) -> None:
        """Troca os valores sem animação (salto de ciclo, M8)."""
        for a, v in values.items():
            i = self.addresses.index(a)
            self.values[a] = v
            self.texts[i].become(styled(fmt(v), "mono_small", theme.SIG_DATA).move_to(self.cells[i].get_center()))

    def write(self, a: int, value: int, run_time: float = 0.7):
        """Escrita na borda (M6): a célula pisca ``ST_MEMWB`` e mostra o novo valor."""
        i = self.addresses.index(a)
        self.values[a] = value
        cell = self.cells[i]
        target = styled(fmt(value), "mono_small", theme.SIG_DATA).move_to(cell.get_center())
        flash = Succession(cell.animate(run_time=theme.TICK_FLASH_SECONDS).set_fill(theme.ST_MEMWB, 0.6),
                           cell.animate(run_time=run_time - theme.TICK_FLASH_SECONDS).set_fill(theme.SURFACE, 1))
        return AnimationGroup(flash, CrossFade(self.texts[i], target, run_time=0.3))

    def mark(self, a: int, color: str, run_time: float = 0.4):
        """Contorno colorido na linha acessada."""
        return self.cell(a).animate(run_time=run_time).set_stroke(color, width=theme.stroke(3))

    def unmark(self, run_time: float = 0.4):
        return AnimationGroup(*[c.animate(run_time=run_time).set_stroke(theme.GRID, width=theme.stroke(2))
                                for c in self.cells])


# --------------------------------------------------------------------------------------------
class MemWBView(VGroup):
    """O estágio Memory/Writeback com as 4 lanes, a RAM e as colunas de valores."""

    def __init__(self, header: str, col_headers: dict[str, str], ram: RamBlock, bank_header: str):
        super().__init__()
        x0, x1 = FRAME_X
        self.frame = RoundedRectangle(width=x1 - x0, height=BOX_Y[1] - BOX_Y[0], corner_radius=0.12,
                                      stroke_color=theme.ST_MEMWB, stroke_width=theme.stroke(2), stroke_opacity=0.7,
                                      fill_color=theme.SURFACE, fill_opacity=0.35)
        self.frame.move_to(_p((x0 + x1) / 2, (BOX_Y[0] + BOX_Y[1]) / 2))
        self.header = styled(header, "label", theme.ST_MEMWB)
        self.header.move_to(_p(x0 + 0.05 + self.header.width / 2, HEADER_Y))
        self.lane_labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(LANE_LABEL_X, y))
                                    for i, y in enumerate(ROW_Y)])
        self.col_headers = {}
        for key, text in col_headers.items():
            style = "mono_small" if key == "we" else "small"
            h = styled(text, style, theme.TEXT_DIM).move_to(_p(COL_X[key], HEADER_Y))
            self.col_headers[key] = h
        self.ram = ram
        # portas: entrada (coluna do store → RAM) e saída (RAM → coluna "lido"), uma por lane
        sx = COL_X["store"] + COL_W["store"] / 2
        rx = COL_X["read"] - COL_W["read"] / 2
        self.in_ports = VGroup(*[_wire([(sx + 0.04, y), (RAM_X[0], y)], theme.GRID, 3) for y in ROW_Y])
        self.out_ports = VGroup(*[_wire([(RAM_X[1], y), (rx - 0.02, y)], theme.GRID, 3) for y in ROW_Y])
        self.bank_header = styled(bank_header, "label", theme.ST_MEMWB)
        self.bank_header.move_to(_p(BANK_LEFT + 0.05 + self.bank_header.width / 2, HEADER_Y))
        self.add(self.frame, self.header, self.lane_labels, self.in_ports, self.out_ports, self.ram, self.bank_header)
        self.tokens: dict[int, VGroup] = {}
        self.cells: dict[tuple[str, int], VGroup] = {}

    # ---- estrutura ------------------------------------------------------------------------
    def column_header(self, key: str):
        return self.col_headers[key]

    def ports(self, lane: int) -> VGroup:
        return VGroup(self.in_ports[lane], self.out_ports[lane])

    def light_port(self, lane: int, color: str = theme.SIG_DATA, run_time: float = 0.4, out: bool = True):
        anims = [self.in_ports[lane].animate(run_time=run_time).set_color(color)]
        if out:
            anims.append(self.out_ports[lane].animate(run_time=run_time).set_color(color))
        return AnimationGroup(*anims)

    def unlight_ports(self, run_time: float = 0.4):
        return AnimationGroup(*[p.animate(run_time=run_time).set_color(theme.GRID)
                                for p in (*self.in_ports, *self.out_ports)])

    def link(self, lane: int, a: int, color: str = theme.SIG_DATA, read: bool = True) -> VGroup:
        """Ligação dentro da RAM: porta de entrada da lane → linha ``a`` (e, para leitura, linha → porta de saída)."""
        y, ry = ROW_Y[lane], self.ram.row_y(a)
        label = self.ram.label(a)
        g = VGroup(_wire([(RAM_X[0], y), (RAM_IN_X, y), (RAM_IN_X, ry), (label.get_left()[0] - 0.05, ry)], color, 3,
                         tip=False))
        if read:
            cr = self.ram.cell(a).get_right()[0]
            g.add(_wire([(cr, ry), (RAM_OUT_X, ry), (RAM_OUT_X, y), (RAM_X[1], y)], color, 3, tip=False))
        return g

    # ---- conteúdo por ciclo ------------------------------------------------------------------
    def token(self, lane: int, text: str | None) -> VGroup:
        tok = InstrToken(text, mode="decode", stage="memwb", position=_p(TOKEN_X, ROW_Y[lane])) if text else VGroup()
        self.tokens[lane] = tok
        return tok

    def value(self, key: str, lane: int, text: str | None, color: str = theme.SIG_DATA) -> VGroup:
        g = value_cell(text, _p(COL_X[key], ROW_Y[lane]), COL_W[key], color)
        self.cells[(key, lane)] = g
        return g

    def source(self, lane: int, text: str, color: str) -> VGroup:
        t = styled(text, "small", color).move_to(_p(COL_X["source"], ROW_Y[lane]))
        g = VGroup(t)
        self.cells[("source", lane)] = g
        return g

    def note(self, key: str, lane: int, text: str, color: str = theme.TEXT_DIM, below: bool = True):
        """Nota pequena logo abaixo (ou acima) da célula ``key`` da lane."""
        cell = self.cells[(key, lane)][0]
        t = styled(text, "small", color)
        d = np.array([0, -1, 0]) if below else np.array([0, 1, 0])
        return t.next_to(cell, d, buff=0.05)


# --------------------------------------------------------------------------------------------
class BypassChain(VGroup):
    """Estágios da porta de leitura de uma lane: ``[(título, valor, cor)]``, em sequência, com setas."""

    def __init__(self, nodes: list[tuple[str, str, str]], left: float, gap: float = 0.55, y: float = CHAIN_Y):
        super().__init__()
        self.nodes, self.arrows = VGroup(), VGroup()
        x = left
        prev = None
        for title, value, color in nodes:
            t = styled(title, "small", theme.TEXT_DIM)
            w = max(t.width + 0.2, 1.0)
            box = _cell(w, 0.46, _p(x + w / 2, y), stroke=color)
            v = styled(value, "mono_small", color).move_to(box.get_center())
            t.move_to(_p(x + w / 2, y + CHAIN_TITLE_DY))
            node = VGroup(box, v, t)
            if prev is not None:
                self.arrows.add(_wire([(prev.get_right()[0] + 0.05, y), (x - 0.05, y)], theme.TEXT_DIM, 3))
            self.nodes.add(node)
            prev = box
            x += w + gap
        self.add(self.nodes, self.arrows)

    def step(self, k: int, run_time: float = 0.5):
        """O estágio ``k`` (e a seta que chega nele) aparece."""
        anims = [FadeIn(self.nodes[k], run_time=run_time)]
        if k > 0:
            anims.insert(0, Create(self.arrows[k - 1], run_time=run_time * 0.6))
        return Succession(*anims) if len(anims) > 1 else anims[0]


# --------------------------------------------------------------------------------------------
class WritebackMux(VGroup):
    """Mux do writeback de uma lane: entradas "Execute" (em cima) e "memória" (embaixo), saída à direita."""

    def __init__(self, title: str, inputs: list[tuple[str, str]], out_label: str, left: float, y: float = MUX_Y):
        super().__init__()
        self.title = styled(title, "mono_small", theme.TEXT)
        self.title.move_to(_p(left + self.title.width / 2, y + 0.62))
        self.in_cells, self.in_texts, self.in_names, self.in_wires = VGroup(), VGroup(), VGroup(), VGroup()
        name_w = max(styled(n, "small").width for n, _ in inputs)
        cx = left + name_w + 0.15 + 0.45
        mux_x = cx + 0.45 + 0.55
        for k, (name, value) in enumerate(inputs):
            yy = y + (0.24 if k == 0 else -0.24)
            n = styled(name, "small", theme.TEXT_DIM)
            n.move_to(_p(left + n.width / 2, yy))
            cell = _cell(0.9, 0.36, _p(cx, yy))
            t = styled(value, "mono_small", theme.SIG_DATA).move_to(cell.get_center())
            self.in_names.add(n)
            self.in_cells.add(cell)
            self.in_texts.add(t)
            self.in_wires.add(_wire([(cx + 0.45, yy), (mux_x - 0.2, yy)], theme.TEXT_DIM, 2, tip=False))
        self.body = mux_shape(0.4, 0.8).move_to(_p(mux_x, y))
        ox = mux_x + 0.2 + 0.5 + 0.45
        self.out = _cell(0.9, 0.42, _p(ox, y))
        self.out_wire = _wire([(mux_x + 0.2, y), (ox - 0.45, y)], theme.TEXT_DIM, 2)
        self.out_label = styled(out_label, "small", theme.TEXT_DIM).next_to(self.out, np.array([0, 1, 0]), buff=0.08)
        self.out_text = VGroup()
        self.marks = VGroup()
        self.add(self.title, self.in_names, self.in_wires, self.in_cells, self.in_texts, self.body, self.out_wire,
                 self.out, self.out_label, self.out_text, self.marks)

    def select(self, k: int, color: str, run_time: float = 0.5):
        """A entrada ``k`` é escolhida (``wb_sel``); a outra fica esmaecida, ainda legível."""
        other = 1 - k
        val = self.in_texts[k].copy().set_color(color)
        target = val.copy().move_to(self.out.get_center())
        return AnimationGroup(self.in_wires[k].animate(run_time=run_time).set_color(color),
                              self.in_cells[k].animate(run_time=run_time).set_stroke(color, width=theme.stroke(3)),
                              self.body.animate(run_time=run_time).set_stroke(color),
                              self.out_wire.animate(run_time=run_time).set_color(color),
                              Dim(VGroup(self.in_cells[other], self.in_texts[other], self.in_names[other]), 0.45,
                                  run_time=run_time),
                              CrossFade(self.out_text, target, run_time=run_time),
                              self.out.animate(run_time=run_time).set_stroke(color, width=theme.stroke(3)))


# --------------------------------------------------------------------------------------------
class RetireTimeline(VGroup):
    """Ciclos (colunas) × lanes (linhas, L0 em cima): ● aposenta e escreve · ○ aposenta sem escrever ·
    ✕ anulada em Execute (nunca chegou válida a Memory/Writeback)."""

    def __init__(self, cycles: list[int], cycle_label: str, x0: float = -5.55, x1: float = 6.3,
                 row_y: tuple = (2.15, 1.65, 1.15, 0.65), count_y: float = 0.1):
        super().__init__()
        self.cycles = list(cycles)
        step = (x1 - x0) / (len(cycles) - 1)
        self.col_x = {c: x0 + step * k for k, c in enumerate(cycles)}
        self.row_y, self.count_y = row_y, count_y
        self.header = styled(cycle_label, "small", theme.TEXT_DIM)
        self.header.move_to(_p(x0 - 0.55 - self.header.width / 2 + 0.3, row_y[0] + 0.5))
        self.numbers = VGroup(*[styled(str(c), "mono_small", theme.TEXT_DIM).move_to(_p(x, row_y[0] + 0.5))
                                for c, x in self.col_x.items()])
        self.lane_labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(x0 - 0.55, y))
                                    for i, y in enumerate(row_y)])
        self.guides = VGroup(*[Line(_p(x0 - 0.2, y), _p(x1 + 0.2, y), color=theme.GRID, stroke_width=theme.stroke(1))
                               for y in row_y])
        self.add(self.guides, self.header, self.numbers, self.lane_labels)

    def mark(self, c: int, lane: int, kind: str) -> VGroup:
        p = _p(self.col_x[c], self.row_y[lane])
        if kind == "write":
            return VGroup(Circle(radius=0.15, stroke_color=theme.ST_MEMWB, stroke_width=theme.stroke(2),
                                 fill_color=theme.ST_MEMWB, fill_opacity=1).move_to(p))
        if kind == "nowrite":
            return VGroup(Circle(radius=0.15, stroke_color=theme.ST_MEMWB, stroke_width=theme.stroke(3),
                                 fill_opacity=0).move_to(p))
        if kind == "ghost":
            ring = DashedVMobject(Circle(radius=0.15, stroke_color=theme.TEXT_DIM, stroke_width=theme.stroke(2)),
                                  num_dashes=10).move_to(p)
            return VGroup(ring, cross_icon(0.16, theme.SIG_STALL).move_to(p))
        raise ValueError(kind)

    def count(self, c: int, n: int, color: str = theme.TEXT) -> VGroup:
        return VGroup(styled(str(n), "value", color if n else theme.TEXT_DIM).move_to(_p(self.col_x[c], self.count_y)))

    def legend_item(self, kind: str, text: str, left: float, y: float) -> VGroup:
        m = self.mark(self.cycles[0], 0, kind).move_to(_p(left + 0.15, y))
        t = styled(text, "small", theme.TEXT_DIM)
        t.move_to(_p(left + 0.42 + t.width / 2, y))
        return VGroup(m, t)
