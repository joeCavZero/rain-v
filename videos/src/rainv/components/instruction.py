"""Tokens de instrução e etiquetas de valor (visual-style §4, 01-overview-visual §0.2)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import ORIGIN, FadeIn, RoundedRectangle, Transform, VGroup

from rainv import theme
from rainv.components.anim import Shake
from rainv.utils.text import glyph_slice, styled


@dataclass(frozen=True)
class TokenGeometry:
    width: float
    height: float
    corner: float
    text_style: str


MODES = {
    "neutral": TokenGeometry(1.6, 0.5, 0.25, "code"),  # cenas ilustrativas, sem estágio
    "lane": TokenGeometry(1.4, 0.5, 0.25, "code"),
    "cell": TokenGeometry(1.4, 0.30, 0.06, "mono_small"),  # dentro da fila
    "full": TokenGeometry(2.1, 0.5, 0.25, "code"),
    "slot": TokenGeometry(1.45, 0.32, 0.08, "mono_small"),  # EP02: slot de busca ("0x30 blt")
    "decode": TokenGeometry(2.2, 0.46, 0.2, "mono_small"),  # EP03: janela decodificada ("beq x0, x0, 0x24")
    "pipe": TokenGeometry(1.75, 0.46, 0.2, "mono_small"),  # EP07: PC + forma curta ("2C addi x10")
}


class InstrToken(VGroup):
    """Uma instrução RISC-V (InstructionToken do G3).

    ``uid`` identifica a instrução em voo (ex.: ``"10@1"`` do TracePlayer);
    ``text`` é o texto exibido (de ``rainv.utils.rv32``); ``mode`` a geometria;
    ``stage`` a cor (None = neutro); ``ghost`` = fora de foco (M10: só
    contorno, sem texto); ``dim`` multiplica as opacidades (0,3 = esmaecido);
    ``highlights`` = trechos ``(início, fim, cor)`` do texto recoloridos (M9).
    """

    def __init__(self, text: str | None = None, uid: str | None = None, mode: str = "lane",
                 stage: str | None = None, ghost: bool = False, dim: float = 1.0,
                 highlights: tuple = (), position=ORIGIN):
        super().__init__()
        if mode not in MODES:
            raise ValueError(f"modo de token desconhecido: {mode}")
        if not ghost and not text:
            raise ValueError("token visível precisa de texto (use ghost=True para fora de foco)")
        self.text, self.uid, self.mode, self.stage = text, uid, mode, stage
        self.ghost, self.dimming, self.highlights = ghost, dim, tuple(highlights)  # (Mobject.dim = dimensão espacial)
        g = MODES[mode]
        self.box = RoundedRectangle(width=g.width, height=g.height, corner_radius=g.corner)
        if ghost:
            self.box.set_stroke(theme.TEXT_DIM, theme.stroke(2), opacity=theme.DIM_OPACITY * dim).set_fill(opacity=0)
        elif stage is None:
            self.box.set_stroke(theme.TEXT, theme.stroke(2), opacity=dim).set_fill(theme.SURFACE_2, opacity=dim)
        else:
            color = theme.STAGE_COLORS[stage]
            self.box.set_stroke(color, theme.stroke(2), opacity=dim).set_fill(color, opacity=theme.TOKEN_FILL_OPACITY * dim)
        self.add(self.box)
        self.label = None
        if not ghost:
            self.label = styled(text, g.text_style, theme.TEXT)
            for start, end, color in self.highlights:
                self.label[glyph_slice(text, start, end)].set_color(color)
            self.label.set_opacity(dim)
            self.label.move_to(self.box.get_center())
            self.add(self.label)
        self.move_to(position)

    @property
    def width_u(self) -> float:
        return MODES[self.mode].width

    def variant(self, position=None, **changes) -> "InstrToken":
        attrs = dict(text=self.text, uid=self.uid, mode=self.mode, stage=self.stage, ghost=self.ghost,
                     dim=self.dimming, highlights=self.highlights)
        attrs.update(changes)
        pos = self.box.get_center() if position is None else position
        return InstrToken(position=pos, **attrs)

    def morph(self, position=None, run_time: float = 0.7, **changes) -> Transform:
        """Anima até a variante (posição/modo/cor/destaques) e atualiza o estado (M2)."""
        target = self.variant(position, **changes)
        for k in ("text", "mode", "stage", "ghost", "dimming", "highlights"):
            setattr(self, k, getattr(target, k))
        return Transform(self, target, run_time=run_time)

    def appear(self, run_time: float = 0.5):
        """Entrada de instrução (M1)."""
        return FadeIn(self, scale=0.95, run_time=run_time)

    def stall_shake(self, run_time: float = 0.6) -> Shake:
        return Shake(self, run_time=run_time)

    def text_point(self, start: int, end: int, side: str = "center") -> np.ndarray:
        """Ponto sobre um trecho do texto (para setas de dependência)."""
        part = self.label[glyph_slice(self.text, start, end)]
        if side == "top":
            return part.get_top()
        if side == "bottom":
            return part.get_bottom()
        return part.get_center()


class ValueTag(VGroup):
    """Valor de dado (resultado em EX, valor em trânsito)."""

    def __init__(self, value, position=ORIGIN):
        super().__init__()
        self.value = value
        self.chip = RoundedRectangle(width=0.5, height=0.4, corner_radius=0.06, stroke_color=theme.GRID,
                                     stroke_width=theme.stroke(2), fill_color=theme.SURFACE_2, fill_opacity=1)
        self.label = styled(str(value), "code", theme.SIG_DATA).move_to(self.chip.get_center())
        if self.label.width > self.chip.width - 0.1:
            self.chip.stretch_to_fit_width(self.label.width + 0.2)
        self.add(self.chip, self.label)
        self.move_to(position)
