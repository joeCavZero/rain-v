"""Banco de registradores (RegisterBank do G3) e máscara de 4 bits."""

from __future__ import annotations

import numpy as np
from manim import AnimationGroup, Rectangle, Succession, VGroup

from rainv import theme
from rainv.components.anim import CrossFade
from rainv.utils.text import styled


class RegisterFile(VGroup):
    """Subconjunto de registradores em linha: cabeçalho ``xN`` e valor abaixo."""

    def __init__(self, regs: list[int], values: list[int], left: float, top: float,
                 cell_w: float = 0.9, cell_h: float = 0.5):
        super().__init__()
        if len(regs) != len(values):
            raise ValueError("regs e values com tamanhos diferentes")
        self.regs = list(regs)
        self.values = dict(zip(regs, values))
        self.headers, self.cells, self.texts = VGroup(), VGroup(), VGroup()
        for i, r in enumerate(regs):
            cx = left + cell_w * (i + 0.5)
            h = styled(f"x{r}", "mono_small", theme.TEXT_DIM).move_to(np.array([cx, top - 0.15, 0]))
            cell = Rectangle(width=cell_w, height=cell_h, stroke_color=theme.GRID, stroke_width=theme.stroke(2),
                             fill_color=theme.SURFACE, fill_opacity=1).move_to(np.array([cx, top - 0.35 - cell_h / 2, 0]))
            self.headers.add(h)
            self.cells.add(cell)
            self.texts.add(styled(str(self.values[r]), "code").move_to(cell.get_center()))
        self.add(self.headers, self.cells, self.texts)

    def cell(self, reg: int):
        return self.cells[self.regs.index(reg)]

    def write(self, reg: int, value: int, run_time: float = 0.7):
        """Escrita no tique (M6): a célula pisca ``ST_MEMWB`` e mostra o novo valor."""
        i = self.regs.index(reg)
        self.values[reg] = value
        cell = self.cells[i]
        target = styled(str(value), "code").move_to(cell.get_center())
        flash = Succession(cell.animate(run_time=theme.TICK_FLASH_SECONDS).set_fill(theme.ST_MEMWB, 0.6),
                           cell.animate(run_time=run_time - theme.TICK_FLASH_SECONDS).set_fill(theme.SURFACE, 1))
        return AnimationGroup(flash, CrossFade(self.texts[i], target, run_time=0.3))


class BitMask(VGroup):
    """Máscara de 4 bits exibida com a lane 3 à esquerda; ``bits`` = ``[L0..L3]``."""

    def __init__(self, name: str, bits: list[bool], center=np.zeros(3), cell: float = 0.45,
                 legend: str = "L3…L0"):
        super().__init__()
        self.bits = [bool(b) for b in bits]
        self.name_label = styled(name, "mono_small", theme.TEXT_DIM)
        self.cells, self.digits = VGroup(), VGroup()
        for col in range(4):
            lane = 3 - col
            box = Rectangle(width=cell, height=cell, stroke_width=theme.stroke(2))
            box.move_to(np.array([(col - 1.5) * cell, 0, 0]))
            self.cells.add(box)
            self.digits.add(styled("0", "value").move_to(box.get_center()))
        self.name_label.next_to(self.cells, direction=np.array([0, 1, 0]), buff=0.12)
        self.legend = styled(legend, "small", theme.TEXT_DIM).next_to(self.cells, np.array([0, -1, 0]), buff=0.1)
        self.add(self.name_label, self.cells, self.digits, self.legend)
        self._paint(self.bits)
        self.move_to(center)

    def _cell_style(self, box, on: bool):
        if on:
            box.set_stroke(theme.SIG_OK, opacity=1).set_fill(theme.SIG_OK, opacity=0.35)
        else:
            box.set_stroke(theme.GRID, opacity=1).set_fill(theme.SURFACE, opacity=1)

    def _paint(self, bits):
        for col in range(4):
            lane = 3 - col
            self._cell_style(self.cells[col], bits[lane])
            self.digits[col].become(styled("1" if bits[lane] else "0", "value").move_to(self.cells[col].get_center()))

    def set_bits(self, bits: list[bool], run_time: float = 0.4):
        """Só os bits que mudam são animados (M9)."""
        anims = []
        for col in range(4):
            lane = 3 - col
            if bool(bits[lane]) == self.bits[lane]:
                continue
            box_t = self.cells[col].copy()
            self._cell_style(box_t, bool(bits[lane]))
            anims.append(self.cells[col].animate(run_time=run_time).become(box_t))
            anims.append(CrossFade(self.digits[col], styled("1" if bits[lane] else "0", "value")
                                   .move_to(self.cells[col].get_center()), run_time=run_time))
        self.bits = [bool(b) for b in bits]
        return AnimationGroup(*anims) if anims else None
