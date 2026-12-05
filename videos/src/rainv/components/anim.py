"""Animações auxiliares genéricas."""

from __future__ import annotations

from manim import Animation, Mobject


class CrossFade(Animation):
    """Troca o conteúdo de ``mobject`` por ``target`` com FadeOut/FadeIn cruzado,
    no mesmo objeto (mantém a posição dele dentro de grupos)."""

    def __init__(self, mobject: Mobject, target: Mobject, **kwargs):
        self.target_copy = target.copy()
        super().__init__(mobject, **kwargs)

    def begin(self) -> None:
        self.start_copy = self.mobject.copy()
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        a = self.rate_func(alpha)
        if a < 0.5:
            self.mobject.become(self.start_copy)
            self.mobject.fade(2 * a)
        else:
            self.mobject.become(self.target_copy)
            self.mobject.fade(2 * (1 - a))

    def finish(self) -> None:
        super().finish()
        self.mobject.become(self.target_copy)


class Shake(Animation):
    """Tremor horizontal (convenção M4: 2 oscilações)."""

    def __init__(self, mobject: Mobject, amplitude: float = 0.08, oscillations: int = 2, **kwargs):
        self.amplitude, self.oscillations = amplitude, oscillations
        super().__init__(mobject, **kwargs)

    def begin(self) -> None:
        self.start_copy = self.mobject.copy()
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        import math

        self.mobject.become(self.start_copy)
        self.mobject.shift([self.amplitude * math.sin(2 * math.pi * self.oscillations * alpha), 0, 0])
