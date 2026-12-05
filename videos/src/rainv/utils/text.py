"""Criação de texto com a tipografia da série (visual-style.md §3)."""

from __future__ import annotations

from manim import Text, VGroup

from rainv import theme
from rainv.fonts import font_family

_COLOR_NAMES = {v.upper(): k for k, v in {**theme.BASE_COLORS, **theme.SEMANTIC_COLORS}.items()}


def styled(text: str, style: str = "body", color: str = theme.TEXT, **kwargs) -> Text:
    """``Text`` no estilo ``theme.TYPE_SCALE[style]``, com as regras de contraste."""
    role, size_px, weight = theme.TYPE_SCALE[style]
    name = _COLOR_NAMES.get(str(color).upper())
    if name in theme.NEVER_TEXT:
        raise ValueError(f"{name} nunca é usado em texto (visual-style §2.3)")
    if name == "BRAND_BLUE" and size_px < theme.MIN_TEXT_PX_BRAND_BLUE:
        raise ValueError("BRAND_BLUE só em texto >= 48 px")
    return Text(text, font=font_family(role), font_size=theme.font_size(size_px),
                weight=weight, color=color, **kwargs)


def lines(texts: list[str], style: str = "body", color: str = theme.TEXT, spacing_em: float = theme.LINE_SPACING_EM) -> VGroup:
    """Várias linhas centradas, uma abaixo da outra (entrelinha em ``em``)."""
    _, size_px, _ = theme.TYPE_SCALE[style]
    step = theme.px(size_px) * spacing_em
    group = VGroup()
    for i, t in enumerate(texts):
        line = styled(t, style, color)
        line.move_to([0, -i * step, 0])
        group.add(line)
    return group


def glyph_slice(text: str, start: int, end: int) -> slice:
    """Converte índices de caractere em índices de glifo (Manim ignora espaços)."""
    def g(i: int) -> int:
        return i - text[:i].count(" ")
    return slice(g(start), g(end))
