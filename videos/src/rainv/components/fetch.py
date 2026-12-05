"""Vista de busca do EP02: registrador do PC, ROM com janela e bloco Fetch de 4 slots.

Geometria: docs/videos/episodes/02-fetch-visual.md §0.2. Os componentes não
conhecem o traço: recebem PCs e textos prontos (``rainv.utils.frontend``).
"""

from __future__ import annotations

import numpy as np
from manim import AnimationGroup, Rectangle, RoundedRectangle, Succession, VGroup

from rainv import theme
from rainv.components.anim import CrossFade
from rainv.components.instruction import InstrToken
from rainv.utils.text import styled


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


def hex_pc(pc: int) -> str:
    return f"0x{pc:02X}"


class PCRegister(VGroup):
    """Rótulo "PC" + caixa com o valor (mono 30). O valor só muda por ``set_value`` (no tique)."""

    def __init__(self, value: int, center=(-5.35, 2.55), label_left: float = -6.61, size=(1.2, 0.46)):
        super().__init__()
        self.value = value
        self.label = styled("PC", "label")
        self.label.move_to(_p(label_left + self.label.width / 2, center[1]))
        self.box = RoundedRectangle(width=size[0], height=size[1], corner_radius=0.08, stroke_color=theme.ST_FETCH,
                                    stroke_width=theme.stroke(theme.BLOCK_BORDER_PX), fill_color=theme.SURFACE,
                                    fill_opacity=1).move_to(_p(*center))
        self.text = styled(hex_pc(value), "code").move_to(self.box.get_center())
        self.add(self.label, self.box, self.text)

    def set_value(self, value: int, run_time: float = 0.3):
        self.value = value
        return CrossFade(self.text, styled(hex_pc(value), "code").move_to(self.box.get_center()), run_time=run_time)

    def set_border(self, color: str, run_time: float = 0.3):
        return self.box.animate(run_time=run_time).set_stroke(color)

    def flash(self, color: str, run_time: float = theme.TICK_FLASH_SECONDS * 2):
        """Pisca a borda (recarga do valor no tique) e volta à cor do estágio."""
        return Succession(self.box.animate(run_time=run_time / 2).set_stroke(color, width=theme.stroke(6)),
                          self.box.animate(run_time=run_time / 2).set_stroke(theme.ST_FETCH,
                                                                             width=theme.stroke(theme.BLOCK_BORDER_PX)))


class ROMView(VGroup):
    """ROM em linhas "endereço  instrução"; ``window_rect`` cobre ``n`` linhas a partir de um PC."""

    def __init__(self, rows: list[tuple[int, str]], left: float = -6.61, right: float = -3.5,
                 top_row_y: float = 2.05, step: float = 0.29, label_y: float = 2.55):
        super().__init__()
        self.left, self.right, self.step, self.top_row_y = left, right, step, top_row_y
        self.pcs = [pc for pc, _ in rows]
        bottom = top_row_y - step * (len(rows) - 1) - step / 2 - 0.03
        top = top_row_y + step / 2 + 0.03
        self.frame = Rectangle(width=right - left, height=top - bottom, stroke_color=theme.GRID,
                               stroke_width=theme.stroke(2), fill_color=theme.SURFACE, fill_opacity=1)
        self.frame.move_to(_p((left + right) / 2, (top + bottom) / 2))
        self.label = styled("ROM", "small", theme.TEXT_DIM)
        self.label.move_to(_p(right - self.label.width / 2, label_y))
        self.rows: dict[int, VGroup] = {}
        self.row_list = VGroup()
        for k, (pc, asm) in enumerate(rows):
            y = self.row_y(pc)
            addr = styled(hex_pc(pc), "mono_small", theme.TEXT_DIM)
            addr.move_to(_p(left + 0.11 + addr.width / 2, y))
            ins = styled(asm, "mono_small")
            ins.move_to(_p(addr.get_right()[0] + 0.22 + ins.width / 2, y))
            row = VGroup(addr, ins)
            self.rows[pc] = row
            self.row_list.add(row)
        self.add(self.frame, self.label, self.row_list)

    def row_y(self, pc: int) -> float:
        return self.top_row_y - self.step * self.pcs.index(pc)

    def window_rect(self, pc: int, n: int = 4) -> Rectangle:
        r = Rectangle(width=self.right - self.left - 0.06, height=self.step * n, stroke_color=theme.ST_FETCH,
                      stroke_width=theme.stroke(theme.BLOCK_BORDER_PX), fill_opacity=0)
        return r.move_to(self._window_center(pc, n))

    def _window_center(self, pc: int, n: int) -> np.ndarray:
        return _p((self.left + self.right) / 2, self.row_y(pc) - self.step * (n - 1) / 2)

    def move_window(self, rect: Rectangle, pc: int, n: int = 4, run_time: float = 0.6):
        return rect.animate(run_time=run_time).move_to(self._window_center(pc, n))

    def row_anchor(self, pc: int, side: str = "right") -> np.ndarray:
        x = self.right if side == "right" else self.left
        return _p(x, self.row_y(pc))


class FetchSlots(VGroup):
    """Bloco Fetch com 4 lanes (L0 em cima); cada lane recebe um token de modo ``slot``."""

    def __init__(self, x0: float = -3.25, x1: float = -1.05, y0: float = 0.45, y1: float = 2.22,
                 lane_h: float = 0.36, lane_gap: float = 0.06, label: str = "Fetch"):
        super().__init__()
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        self.frame = RoundedRectangle(width=x1 - x0, height=y1 - y0, corner_radius=theme.BLOCK_CORNER_RADIUS,
                                      stroke_color=theme.ST_FETCH, stroke_width=theme.stroke(theme.BLOCK_BORDER_PX),
                                      fill_color=theme.SURFACE, fill_opacity=1).move_to(_p((x0 + x1) / 2, (y0 + y1) / 2))
        self.label = styled(label, "label").move_to(_p((x0 + x1) / 2, y1 + 0.25))
        total = 4 * lane_h + 3 * lane_gap
        top = (y0 + y1) / 2 + total / 2
        self.centers_y = [top - lane_h / 2 - (lane_h + lane_gap) * i for i in range(4)]
        self.lanes = VGroup(*[
            RoundedRectangle(width=x1 - x0 - 0.16, height=lane_h, corner_radius=0.05, stroke_color=theme.GRID,
                             stroke_width=theme.stroke(2), fill_opacity=0).move_to(_p((x0 + x1) / 2, y))
            for y in self.centers_y])
        self.lane_labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(x0 + 0.24, y))
                                    for i, y in enumerate(self.centers_y)])
        self.add(self.frame, self.label, self.lanes, self.lane_labels)

    def slot_center(self, i: int) -> np.ndarray:
        return _p(self.x1 - 0.1 - 1.45 / 2, self.centers_y[i])

    def token(self, i: int, text: str, uid: str | None = None) -> InstrToken:
        return InstrToken(text, uid=uid, mode="slot", stage="fetch", position=self.slot_center(i))

    def appear(self, tokens: list[InstrToken], gap: float = 0.08, run_time: float = 0.4):
        """M1: L0→L3 com intervalo ≤ 0,1 s."""
        from rainv.components.anim import later

        return AnimationGroup(*[later(i * gap, t.appear(run_time)) for i, t in enumerate(tokens)])
