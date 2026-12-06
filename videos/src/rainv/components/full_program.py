"""Componentes do EP07 (programa completo): tira de aposentadorias, painel de evento e listagem.

A vista dos estágios é a ``PipelineView`` do EP01 (mesma geometria da série); aqui ficam só as
peças novas. Nenhum valor técnico é literal: tudo chega do traço pela cena.
"""

from __future__ import annotations

import numpy as np
from manim import AnimationGroup, FadeIn, Line, Rectangle, RoundedRectangle, VGroup

from rainv import theme
from rainv.components.anim import CrossFade
from rainv.utils.text import styled


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


# --------------------------------------------------------------------------------------------
class RetireStrip(VGroup):
    """Ciclos 0..n-1 em colunas; cada coluna empilha até ``width`` quadrados (um por aposentadoria).

    ``show(c, k)`` acende o ciclo ``c`` e seus ``k`` quadrados; os ciclos passados ficam em
    ``TEXT_DIM``, os futuros em ``GRID``.
    """

    SQ_W, SQ_H, SQ_STEP = 0.24, 0.12, 0.16

    def __init__(self, n: int, title: str, left: float, step: float, base_y: float, width: int = theme.LANES):
        super().__init__()
        self.n, self.step, self.depth = n, step, width
        self.xs = [left + 0.15 + step * c for c in range(n)]
        self.numbers = VGroup(*[styled(f"{c:02d}", "mono_small", theme.GRID).move_to(_p(x, base_y))
                                for c, x in enumerate(self.xs)])
        y0 = base_y + 0.3
        self.slots = VGroup(*[VGroup(*[
            Rectangle(width=self.SQ_W, height=self.SQ_H, stroke_color=theme.GRID, stroke_width=theme.stroke(1.5),
                      fill_opacity=0).move_to(_p(x, y0 + self.SQ_STEP * k)) for k in range(width)])
            for x in self.xs])
        self.bars = VGroup()
        self.title = styled(title, "small", theme.TEXT_DIM)
        self.title.move_to(_p(left + self.title.width / 2, y0 + self.SQ_STEP * width + 0.18))
        self.add(self.title, self.slots, self.numbers, self.bars)

    def slot(self, c: int, k: int) -> Rectangle:
        return self.slots[c][k]

    def show(self, c: int, retired: int, run_time: float = 0.4):
        anims = []
        for i, num in enumerate(self.numbers):
            color = theme.BRAND_CYAN if i == c else (theme.TEXT_DIM if i < c else theme.GRID)
            anims.append(num.animate(run_time=run_time).set_color(color))
        new = VGroup()
        for k in range(retired):
            sq = self.slots[c][k].copy().set_stroke(theme.ST_MEMWB, opacity=1).set_fill(theme.ST_MEMWB, opacity=0.85)
            new.add(sq)
            anims.append(FadeIn(sq, scale=0.6, run_time=run_time))
        self.bars.add(*new)
        return AnimationGroup(*anims)

    def top_y(self) -> float:
        return self.slots[0][-1].get_top()[1]


class TotalCounter(VGroup):
    """Rótulo pequeno + número grande (contagem acumulada)."""

    def __init__(self, label: str, value: int, center, color: str = theme.ST_MEMWB):
        super().__init__()
        self.center_pt, self.color = np.asarray(center, float), color
        self.label = styled(label, "small", theme.TEXT_DIM).move_to(self.center_pt + _p(0, 0.3))
        self.number = self._number(value)
        self.add(self.label, self.number)

    def _number(self, value: int):
        return styled(str(value), "scene_title", self.color).move_to(self.center_pt + _p(0, -0.18))

    def set_value(self, value: int, run_time: float = 0.4):
        return CrossFade(self.number, self._number(value), run_time=run_time)


class EventPanel(VGroup):
    """Cartão de evento (previsão × resultado, aprendizado): título colorido + linhas em mono."""

    def __init__(self, title: str, lines: list[tuple[str, str]], left: float, top: float, width: float,
                 color: str = theme.SIG_BRANCH):
        super().__init__()
        head = styled(title, "label", color)
        rows = VGroup(*[styled(text, "mono_small", c) for text, c in lines])
        step = 0.36
        h = 0.2 + head.height + 0.16 + step * len(rows) + 0.06
        self.bg = RoundedRectangle(width=width, height=h, corner_radius=theme.CODE_PANEL_CORNER_RADIUS,
                                   stroke_color=color, stroke_width=theme.stroke(2), fill_color=theme.SURFACE_2,
                                   fill_opacity=1).move_to(_p(left + width / 2, top - h / 2))
        x0 = left + 0.22
        head.move_to(_p(x0 + head.width / 2, top - 0.2 - head.height / 2))
        y = top - 0.2 - head.height - 0.16 - step / 2
        for r in rows:
            if r.width > width - 0.44:
                r.scale_to_fit_width(width - 0.44)
            r.move_to(_p(x0 + r.width / 2, y))
            y -= step
        self.add(self.bg, head, rows)


def token_outline(token, color: str) -> RoundedRectangle:
    """Contorno de destaque ao redor de um token (desvio resolvido: errado/certo)."""
    return RoundedRectangle(width=token.box.width + 0.12, height=token.box.height + 0.12, corner_radius=0.24,
                            stroke_color=color, stroke_width=theme.stroke(4), fill_opacity=0).move_to(token.box)


class ProgramListing(VGroup):
    """Listagem do programa em duas colunas, com faixas laterais agrupando os trechos.

    ``columns`` = [(x do endereço, x do rótulo do trecho)] por coluna.

    ``groups`` = [(rótulo, [pcs], cor da faixa)], em ordem de PC; ``text(pc)`` devolve o assembly.
    """

    ROW = 0.5

    def __init__(self, groups, text, columns=((-6.0, -2.75), (0.3, 4.15)), top: float = 2.2,
                 split: int = 7):
        super().__init__()
        self.rows: dict[int, VGroup] = {}
        self.bands = VGroup()
        self.tags = VGroup()
        pcs = [pc for _, g, _ in groups for pc in g]
        place = {pc: (0 if i < split else 1, i if i < split else i - split) for i, pc in enumerate(pcs)}
        for pc in pcs:
            col, r = place[pc]
            x, _ = columns[col]
            y = top - self.ROW * r
            addr = styled(f"0x{pc:02X}", "code", theme.TEXT_DIM)
            asm = styled(text(pc), "code", theme.TEXT)
            addr.move_to(_p(x + addr.width / 2, y))
            asm.move_to(_p(x + 1.05 + asm.width / 2, y))
            self.rows[pc] = VGroup(addr, asm)
        for label, g, color in groups:
            col = place[g[0]][0]
            x, tag_x = columns[col]
            ys = [top - self.ROW * place[pc][1] for pc in g]
            band = Line(_p(x - 0.22, max(ys) + 0.2), _p(x - 0.22, min(ys) - 0.2), color=color,
                        stroke_width=theme.stroke(5))
            tag = styled(label, "small", theme.TEXT_DIM)
            tag.move_to(_p(tag_x + tag.width / 2, (max(ys) + min(ys)) / 2))
            self.bands.add(band)
            self.tags.add(tag)
        self.lines = VGroup(*self.rows.values())
        self.add(self.bands, self.lines, self.tags)
