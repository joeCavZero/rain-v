"""Animações auxiliares genéricas."""

from __future__ import annotations

from manim import Animation, Mobject, Succession, Wait


def later(t: float, anim):
    """``anim`` começando ``t`` segundos depois do início do ``play`` (``Timeline.play``)."""
    return Succession(Wait(run_time=t), anim) if t > 0 else anim


class Dim(Animation):
    """Esmaece ``mobject`` para ``factor`` das opacidades *originais* de traço e
    preenchimento de cada parte (``factor = 1`` restaura).

    Ao contrário de ``set_opacity``, não preenche retângulos vazados (fill 0
    continua 0). As opacidades de base são gravadas na primeira chamada.
    """

    def __init__(self, mobject: Mobject, factor: float, **kwargs):
        self.factor = factor
        super().__init__(mobject, **kwargs)

    def begin(self) -> None:
        self.parts = [m for m in self.mobject.get_family() if hasattr(m, "get_stroke_opacity")]
        for m in self.parts:
            if not hasattr(m, "_dim_base"):
                m._dim_base = (m.get_stroke_opacity(), m.get_fill_opacity())
        self.start = [(m.get_stroke_opacity(), m.get_fill_opacity()) for m in self.parts]
        super().begin()

    def interpolate_mobject(self, alpha: float) -> None:
        a = self.rate_func(alpha)
        for m, (s0, f0) in zip(self.parts, self.start):
            sb, fb = m._dim_base
            m.set_stroke(opacity=s0 + (sb * self.factor - s0) * a, family=False)
            m.set_fill(opacity=f0 + (fb * self.factor - f0) * a, family=False)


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
