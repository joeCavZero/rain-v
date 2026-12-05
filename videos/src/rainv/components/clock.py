"""Relógio do traço, contador genérico e selo de cena ilustrativa."""

from __future__ import annotations

import numpy as np
from manim import AnimationGroup, Succession, VGroup

from rainv import layout, theme
from rainv.components.anim import CrossFade
from rainv.components.icons import waveform_icon
from rainv.utils.text import styled


class ClockIndicator(VGroup):
    """Forma de onda + "ciclo N", alinhado à direita da faixa superior.

    ``tick()`` = borda de clock (M7: número troca e o flanco de subida pisca);
    ``jump_to(c)`` = salto no traço entre cenas (M8: troca cruzada, sem piscar).
    """

    def __init__(self, cycle: int = 0, right: float = layout.CLOCK_RIGHT, y: float = layout.TOP_BAND_Y):
        super().__init__()
        self.cycle = cycle
        self.right, self.y = right, y
        self.wave = waveform_icon()
        self.number = self._number(cycle)
        self.add(self.wave, self.number)

    def _number(self, cycle: int):
        t = styled(f"ciclo {cycle}", "code")
        t.move_to(np.array([self.right - t.width / 2, self.y, 0]))
        self.wave.move_to(np.array([t.get_left()[0] - 0.2 - self.wave.width / 2, self.y, 0]))
        return t

    def tick(self, run_time: float = theme.TICK_SECONDS):
        self.cycle += 1
        flash = Succession(
            self.wave.rising.animate(run_time=run_time / 2).set_stroke(theme.BRAND_CYAN, opacity=1),
            self.wave.rising.animate(run_time=run_time / 2).set_stroke(theme.BRAND_CYAN, opacity=0))
        return AnimationGroup(CrossFade(self.number, self._number(self.cycle), run_time=run_time), flash)

    def jump_to(self, cycle: int, run_time: float = 0.5):
        self.cycle = cycle
        return CrossFade(self.number, self._number(cycle), run_time=run_time)


class CycleCounter(VGroup):
    """Contador genérico de cenas ilustrativas: "ciclos: N" (contagem, sem forma de onda)."""

    def __init__(self, value: int = 0, label: str = "ciclos", position=np.zeros(3)):
        super().__init__()
        self.value, self.label_text = value, label
        self.text = styled(f"{label}: {value}", "code")
        self.add(self.text)
        self.move_to(position)

    def set_value(self, value: int, run_time: float = 0.3):
        self.value = value
        target = styled(f"{self.label_text}: {value}", "code").move_to(self.text.get_center())
        return CrossFade(self.text, target, run_time=run_time)


class IllustrativeSeal(VGroup):
    """Selo "ilustrativo" (26 px, ``TEXT_DIM``) no canto inferior esquerdo."""

    def __init__(self, text: str = "ilustrativo"):
        super().__init__()
        t = styled(text, "small", theme.TEXT_DIM)
        x, y = layout.SEAL_ANCHOR
        t.move_to(np.array([x + t.width / 2, y + t.height / 2, 0]))
        self.add(t)
