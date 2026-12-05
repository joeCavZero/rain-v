"""Faixa de legendas R-CAP: até 2 linhas, na ordem do roteiro (regra 9 do modelo)."""

from __future__ import annotations

import numpy as np
from manim import AnimationGroup, FadeIn, FadeOut, VGroup

from rainv import layout, theme
from rainv.utils.text import styled


class CaptionBand(VGroup):
    def __init__(self):
        super().__init__()
        self.items: list = []

    def add_line(self, text: str, run_time: float = 0.4):
        """Nova linha; se já houver 2, a mais antiga sai e a outra sobe."""
        if theme.count_words(text) > theme.MAX_WORDS_PER_LINE:
            raise ValueError(f"legenda com mais de {theme.MAX_WORDS_PER_LINE} palavras: {text!r}")
        line = styled(text, "body")
        if line.width > layout.CAPTION_MAX_WIDTH:
            raise ValueError(f"legenda mais larga que R-CAP ({line.width:.2f} u): {text!r}")
        anims = []
        if len(self.items) == theme.MAX_CAPTION_LINES:
            old = self.items.pop(0)
            anims.append(FadeOut(old, run_time=run_time))
            for i, it in enumerate(self.items):
                anims.append(it.animate(run_time=run_time).move_to(np.array([0, layout.CAPTION_LINE_Y[i], 0])))
        line.move_to(np.array([0, layout.CAPTION_LINE_Y[len(self.items)], 0]))
        self.items.append(line)
        anims.append(FadeIn(line, run_time=run_time))
        return AnimationGroup(*anims)

    def clear(self, run_time: float = 0.5):
        items, self.items = self.items, []
        return AnimationGroup(*[FadeOut(i, run_time=run_time) for i in items]) if items else None
