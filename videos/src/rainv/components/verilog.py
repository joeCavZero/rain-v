"""Painel de trecho Verilog lido de ``src/`` em tempo de render (VerilogSnippet do G3)."""

from __future__ import annotations

import textwrap
from pathlib import Path

import numpy as np
from xml.sax.saxutils import escape

from manim import AnimationGroup, LEFT, MarkupText, Rectangle, RoundedRectangle, VGroup

from rainv import theme
from rainv.fonts import font_family
from rainv.utils.text import styled

SRC = Path(__file__).resolve().parents[4] / "src"


class AnchorError(RuntimeError):
    pass


def read_snippet(file: str, first: int, last: int, anchor: str) -> list[str]:
    """Linhas ``first..last`` (1-based, inclusivo) de ``src/<file>``; falha se a âncora sumiu."""
    lines = (SRC / file).read_text(encoding="utf-8").splitlines()
    if last > len(lines) or first < 1 or first > last:
        raise AnchorError(f"{file}:{first}-{last} fora do arquivo ({len(lines)} linhas)")
    chunk = lines[first - 1:last]
    if anchor not in "\n".join(chunk):
        raise AnchorError(f"âncora {anchor!r} não está em {file}:{first}-{last} — o RTL mudou?")
    return textwrap.dedent("\n".join(chunk)).splitlines()


def _code_no_ligatures(text: str, style: str = "code"):
    """Linha de código sem as ligaduras de programação da JetBrains Mono (``calt``):
    ``!=``, ``==`` e ``<=`` aparecem como no arquivo, não como ≠, ═, ≤.
    (``Text(disable_ligatures=True)`` não desliga ``calt``; a marcação Pango desliga.)"""
    role, size_px, weight = theme.TYPE_SCALE[style]
    return MarkupText(f'<span font_features="calt 0, liga 0">{escape(text)}</span>', font=font_family(role),
                      font_size=theme.font_size(size_px), weight=weight, color=theme.TEXT)


class VerilogPanel(VGroup):
    def __init__(self, file: str, first: int, last: int, anchor: str, highlight=None,
                 left: float = 0.0, top: float = 0.0, width: float | None = None,
                 highlight_color: str = theme.ST_MEMWB, pad: float = 0.2, ligatures: bool = True):
        super().__init__()
        self.file, self.first, self.last = file, first, last
        self.highlight_lines = list(highlight or [])
        self.highlight_color = highlight_color
        code = read_snippet(file, first, last, anchor)
        self.header = styled(f"{file}:{first}-{last}", "mono_small", theme.TEXT_DIM)
        make = styled if ligatures else _code_no_ligatures
        self.code = VGroup(*[make(line if line.strip() else " ", "code") for line in code])
        step = theme.px(30) * 1.35
        inner_w = max([self.header.width] + [c.width for c in self.code])
        w = width or inner_w + 2 * pad
        h = pad * 2 + self.header.height + 0.15 + step * len(code)
        self.bg = RoundedRectangle(width=w, height=h, corner_radius=theme.CODE_PANEL_CORNER_RADIUS,
                                   stroke_color=theme.GRID, stroke_width=theme.stroke(2), fill_color=theme.SURFACE_2,
                                   fill_opacity=1)
        self.bg.move_to(np.array([left + w / 2, top - h / 2, 0]))
        x0 = left + pad
        self.header.move_to(np.array([x0 + self.header.width / 2, top - pad - self.header.height / 2, 0]))
        y = top - pad - self.header.height - 0.15 - step / 2
        self.line_y = {}
        for n, c in zip(range(first, last + 1), self.code):
            c.move_to(np.array([x0 + c.width / 2, y, 0]))
            self.line_y[n] = y
            y -= step
        self.bands = VGroup()
        self.add(self.bg, self.bands, self.header, self.code)
        self._left, self._w, self._step = left, w, step

    def highlight(self, lines=None, run_time: float = theme.DURATIONS["code_highlight"][0]):
        """Faixa de destaque entra da esquerda; demais linhas a 50% (M9)."""
        lines = list(lines or self.highlight_lines)
        anims = []
        for n in lines:
            band = Rectangle(width=self._w - 0.06, height=self._step * 0.95, stroke_width=0,
                             fill_color=self.highlight_color, fill_opacity=theme.CODE_HIGHLIGHT_OPACITY)
            band.move_to(np.array([self._left + self._w / 2, self.line_y[n], 0]))
            full = band.width
            band.stretch_to_fit_width(1e-3, about_edge=LEFT)
            self.bands.add(band)  # fica sob o código (ordem do grupo); o painel já deve estar em cena
            anims.append(band.animate(run_time=run_time).stretch_to_fit_width(full, about_edge=LEFT))
        for n, c in zip(range(self.first, self.last + 1), self.code):
            if n not in lines:
                anims.append(c.animate(run_time=run_time).set_opacity(theme.CODE_DIM_OPACITY))
        return AnimationGroup(*anims)
