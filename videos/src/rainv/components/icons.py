"""Ícones vetoriais (visual-style §4: nunca glifos de fonte)."""

from __future__ import annotations

from manim import Arc, RoundedRectangle, VGroup, VMobject, Line, Dot

from rainv import theme


def check_icon(size: float = 0.32, color: str = theme.SIG_OK) -> VMobject:
    m = VMobject(stroke_color=color, stroke_width=theme.stroke(5))
    m.set_points_as_corners([[-0.5 * size, 0, 0], [-0.15 * size, -0.35 * size, 0], [0.5 * size, 0.35 * size, 0]])
    return m


def cross_icon(size: float = 0.28, color: str = theme.SIG_KILL) -> VGroup:
    w = theme.stroke(4)
    h = size / 2
    return VGroup(Line([-h, -h, 0], [h, h, 0], stroke_width=w, color=color),
                  Line([-h, h, 0], [h, -h, 0], stroke_width=w, color=color))


def lock_icon(size: float = 0.34, color: str = theme.SIG_STALL) -> VGroup:
    body = RoundedRectangle(width=0.76 * size, height=0.58 * size, corner_radius=0.08 * size,
                            stroke_color=color, stroke_width=theme.stroke(3), fill_color=color, fill_opacity=1)
    body.shift([0, -0.2 * size, 0])
    shackle = Arc(radius=0.24 * size, start_angle=0, angle=3.14159, stroke_color=color,
                  stroke_width=theme.stroke(4)).shift([0, 0.09 * size + 0.0, 0])
    legs = VGroup(Line([-0.24 * size, 0.09 * size, 0], [-0.24 * size, -0.05 * size, 0], color=color, stroke_width=theme.stroke(4)),
                  Line([0.24 * size, 0.09 * size, 0], [0.24 * size, -0.05 * size, 0], color=color, stroke_width=theme.stroke(4)))
    hole = Dot(radius=0.06 * size, color=theme.BG).move_to(body.get_center())
    return VGroup(shackle, legs, body, hole)


def waveform_icon(width: float = 0.6, height: float = 0.25, color: str = theme.TEXT_DIM) -> VMobject:
    """Forma de onda de clock (2 períodos). O submobject ``rising`` é o 1º flanco de subida."""
    q = width / 4
    lo, hi = -height / 2, height / 2
    pts = [[-width / 2, lo], [-width / 2 + q, lo], [-width / 2 + q, hi], [-width / 2 + 2 * q, hi],
           [-width / 2 + 2 * q, lo], [-width / 2 + 3 * q, lo], [-width / 2 + 3 * q, hi], [width / 2, hi]]
    wave = VMobject(stroke_color=color, stroke_width=theme.stroke(2))
    wave.set_points_as_corners([[x, y, 0] for x, y in pts])
    rising = Line([-width / 2 + q, lo, 0], [-width / 2 + q, hi, 0], stroke_width=theme.stroke(3), color=color)
    rising.set_stroke(opacity=0)
    group = VGroup(wave, rising)
    group.wave, group.rising = wave, rising
    return group
