"""Logotipo vetorial RAIN-V para fundo escuro, abertura e encerramento da série.

**Proposta pendente de aprovação visual (G4).** Redesenho simplificado de
``docs/assets/rain-v-logo.png`` (só referência): chip geométrico, "V"
estilizado com a barra paralela ciano e três gotas. Cores só ``BRAND_*``;
o grafite do original não é usado (some sobre ``BG``).
"""

from __future__ import annotations

import numpy as np
from manim import (Annulus, Arc, Create, FadeIn, Line, Polygon, RoundedRectangle, VGroup, VMobject,
                   rush_into)

from rainv import theme
from rainv.utils.text import styled


def _p(x, y):
    return np.array([x, y, 0.0])


def drop(width: float = 0.32, height: float = 0.5, color: str = theme.BRAND_CYAN, bulge_deg: float = 4.0) -> VMobject:
    """Gota de chuva como **um único caminho fechado** de curvas Bézier cúbicas.

    Geometria da referência ``docs/assets/rain-v-logo.png``: base circular de
    raio ``width/2`` e flancos que sobem tangentes ao círculo até a ponta. Os
    flancos são cúbicas (não retas): partem do círculo um pouco abaixo do ponto
    de tangência da reta que vem da ponta (``bulge_deg``), com a primeira alça
    na tangente do círculo, o que dá uma leve convexidade. Arco e flancos se
    emendam com a mesma tangente, sem quina e sem sobreposição; a ponta é a
    única quina. Simétrica em x; base em y = 0, ponta em y = ``height``.
    """
    r = width / 2
    center = np.array([0.0, r, 0.0])
    tip = np.array([0.0, height, 0.0])
    alpha = np.arcsin(r / (height - r))  # ponto de tangência da reta ponta→círculo
    phi = alpha - np.deg2rad(bulge_deg)
    shoulder = center + r * np.array([np.cos(phi), np.sin(phi), 0.0])
    span = np.linalg.norm(tip - shoulder)
    up = np.array([-np.sin(phi), np.cos(phi), 0.0])  # tangente do círculo, subindo à direita
    to_shoulder = (shoulder - tip) / span
    rot = np.deg2rad(bulge_deg)  # alça da ponta girada para fora, como a do ombro
    c, s_ = np.cos(rot), np.sin(rot)
    tip_dir = np.array([c * to_shoulder[0] - s_ * to_shoulder[1], s_ * to_shoulder[0] + c * to_shoulder[1], 0.0])
    h_side = shoulder + up * span / 3
    h_tip = tip + tip_dir * span / 3

    def mirror(v):
        return v * np.array([-1.0, 1.0, 1.0])

    base = Arc(radius=r, start_angle=phi, angle=-(np.pi + 2 * phi), num_components=12, arc_center=center)
    shape = VMobject()
    shape.add_cubic_bezier_curve(tip, h_tip, h_side, shoulder)  # flanco direito, descendo
    shape.append_points(base.points)  # base, da direita para a esquerda (sentido horário)
    shape.add_cubic_bezier_curve(mirror(shoulder), mirror(h_side), mirror(h_tip), tip)  # flanco esquerdo
    shape.set_stroke(width=0).set_fill(color, 1)
    return shape


class RainVLogo(VGroup):
    """Logotipo; ``chip_center`` e ``size`` em unidades. Partes: ``chip``, ``pins``,
    ``v_mark``, ``traces`` (trilhas das gotas) e ``drops`` (posições finais)."""

    def __init__(self, chip_center=(0.0, 1.1), size: float = 1.8):
        super().__init__()
        cx, cy = chip_center
        s = size / 1.8
        self.chip = RoundedRectangle(width=size, height=size, corner_radius=0.25 * s, stroke_color=theme.BRAND_BLUE,
                                     stroke_width=theme.stroke(6), fill_opacity=0).move_to(_p(cx, cy))
        pin_w = theme.stroke(6)
        pins = VGroup()
        half = size / 2
        for k in range(4):
            off = (-0.54 + 0.36 * k) * s
            pins.add(Line(_p(cx - half - 0.28 * s, cy + off), _p(cx - half, cy + off), stroke_width=pin_w, color=theme.BRAND_BLUE))
            pins.add(Line(_p(cx + half, cy + off), _p(cx + half + 0.28 * s, cy + off), stroke_width=pin_w, color=theme.BRAND_BLUE))
            pins.add(Line(_p(cx + off, cy - half - 0.28 * s), _p(cx + off, cy - half), stroke_width=pin_w, color=theme.BRAND_BLUE))
        self.pins = pins
        v = Polygon(*[_p(cx + x * s, cy - 0.12 * s + y * s) for x, y in
                      [(-0.55, 0.42), (-0.30, 0.42), (0.0, -0.10), (0.30, 0.42), (0.55, 0.42), (0.08, -0.42), (-0.08, -0.42)]])
        v.set_stroke(width=0).set_fill(theme.BRAND_BLUE, 1)
        bar = Polygon(*[_p(cx + x * s, cy - 0.12 * s + y * s) for x, y in
                        [(0.20, -0.42), (0.40, -0.42), (0.66, 0.04), (0.46, 0.04)]])
        bar.set_stroke(width=0).set_fill(theme.BRAND_CYAN, 1)
        self.v_mark = VGroup(v, bar)
        top = cy + half
        xs = [-0.45 * s, 0.0, 0.45 * s]
        # Medidas tiradas da referência (gota central mais alta e ~8% maior):
        # (base da gota acima do chip, topo da trilha, centro da via abaixo do topo, largura, altura)
        layout = [(0.24, 0.16, 0.40, 0.33, 0.53), (0.50, 0.42, 0.56, 0.36, 0.57), (0.24, 0.16, 0.40, 0.33, 0.53)]
        self.traces = VGroup()
        self.drops = VGroup()
        jog = 0.14 * s  # dobra diagonal da trilha, para a esquerda (como na referência)
        for x, (base, start, via_y, w, h) in zip(xs, layout):
            via = _p(cx + x - jog, top - via_y * s)
            r_out, r_in = 0.08 * s, 0.035 * s
            path = VMobject(stroke_width=theme.stroke(4), stroke_color=theme.BRAND_CYAN)
            path.set_points_as_corners([_p(cx + x, top + start * s), _p(cx + x, top - 0.12 * s),
                                        _p(cx + x - jog, top - 0.26 * s), via + _p(0, r_out)])
            ring = Annulus(inner_radius=r_in, outer_radius=r_out, fill_color=theme.BRAND_CYAN, fill_opacity=1,
                           stroke_width=0).move_to(via)
            self.traces.add(VGroup(path, ring))
            d = drop(w * s, h * s)
            d.shift(_p(cx + x, top + base * s))
            self.drops.add(d)
        self.add(self.chip, self.pins, self.v_mark, self.traces, self.drops)


class SeriesTitle(VGroup):
    """"RAIN-V" (72 px, "V" em ``BRAND_BLUE``) + subtítulo do episódio (48 px)."""

    def __init__(self, subtitle: str, title_y: float = -0.9, subtitle_y: float = -1.8):
        super().__init__()
        self.title = styled("RAIN-V", "episode_title")
        self.title[-1].set_color(theme.BRAND_BLUE)
        self.title.move_to(_p(0, title_y))
        self.subtitle = styled(subtitle, "scene_title").move_to(_p(0, subtitle_y))
        self.add(self.title, self.subtitle)


def intro_animations(logo: RainVLogo, start_y: float = 4.6):
    """(queda das gotas, trilhas + chip + V) — tempos da cena 1 do EP01."""
    falls = []
    for i, d in enumerate(logo.drops):
        target = d.get_center()
        d.move_to(_p(target[0], start_y))
        falls.append((i * 0.15, d.animate(rate_func=rush_into, run_time=0.7).move_to(target)))
    build = [Create(t, run_time=0.5) for t in logo.traces] + [Create(logo.chip, run_time=0.5),
             Create(logo.pins, run_time=0.5), FadeIn(logo.v_mark, scale=0.95, run_time=0.5)]
    return falls, build
