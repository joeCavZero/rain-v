"""Blocos de estágio, lanes, fila, vista do pipeline, mini-mapa e setas de fluxo.

Correspondência com os nomes do G3: PipelineStage → ``StageBlock``,
LaneGroup → ``LaneStack``, PipelineDiagram (estágios e conexões) →
``PipelineView``, DataFlowArrow → ``DataFlowArrow``.
"""

from __future__ import annotations

import numpy as np
from manim import (AnimationGroup, Arrow, CurvedArrow, DashedLine, FadeIn, FadeOut, Rectangle,
                   RoundedRectangle, Succession, VGroup)

from rainv import layout, theme
from rainv.utils.text import styled

ACTIVATE_SECONDS = 0.3


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


class LaneStack(VGroup):
    """``n`` lanes horizontais em ordem fixa (L0 em cima) dentro de [x0, x1] × [y0, y1]."""

    def __init__(self, n: int, x0: float, x1: float, y0: float, y1: float,
                 show_labels: bool = False, label_x: float | None = None):
        super().__init__()
        self.n, self.x0, self.x1 = n, x0, x1
        total = n * layout.LANE_HEIGHT + (n - 1) * layout.LANE_GAP
        top = (y0 + y1) / 2 + total / 2
        self.centers_y = [top - layout.LANE_HEIGHT / 2 - (layout.LANE_HEIGHT + layout.LANE_GAP) * i for i in range(n)]
        self.lanes = VGroup(*[
            RoundedRectangle(width=x1 - x0 - 2 * layout.LANE_INSET, height=layout.LANE_HEIGHT, corner_radius=0.06,
                             stroke_color=theme.GRID, stroke_width=theme.stroke(2), fill_opacity=0)
            .move_to(_p((x0 + x1) / 2, y)) for y in self.centers_y])
        self.add(self.lanes)
        self.labels = VGroup()
        if show_labels:
            lx = label_x if label_x is not None else x0 - 0.2
            for i, y in enumerate(self.centers_y):
                self.labels.add(styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(lx, y)))
            self.add(self.labels)

    def slot(self, i: int, width: float | None = None) -> np.ndarray:
        """Centro de um objeto de largura ``width`` alinhado à esquerda da lane ``i``
        (sem ``width``: centro da lane)."""
        if width is None:
            return _p((self.x0 + self.x1) / 2, self.centers_y[i])
        return _p(self.x0 + layout.LANE_INSET + 0.1 + width / 2, self.centers_y[i])


class Block(VGroup):
    """Retângulo arredondado com lanes; base de ``StageBlock`` e da CPU genérica."""

    def __init__(self, x0, x1, y0, y1, color, lanes: int = 4, label: str | None = None,
                 label_style: str = "label"):
        super().__init__()
        self.stage_color = color
        self.x0, self.x1, self.y0, self.y1 = x0, x1, y0, y1
        w, h = x1 - x0, y1 - y0
        center = _p((x0 + x1) / 2, (y0 + y1) / 2)
        self.glow = RoundedRectangle(width=w + 0.08, height=h + 0.08, corner_radius=theme.BLOCK_CORNER_RADIUS + 0.04,
                                     stroke_color=color, stroke_width=theme.stroke(6), stroke_opacity=0,
                                     fill_opacity=0).move_to(center)
        self.frame = RoundedRectangle(width=w, height=h, corner_radius=theme.BLOCK_CORNER_RADIUS,
                                      stroke_color=color, stroke_width=theme.stroke(theme.BLOCK_BORDER_PX),
                                      fill_color=theme.SURFACE, fill_opacity=1).move_to(center)
        self.add(self.glow, self.frame)
        self.lane_stack = LaneStack(lanes, x0, x1, y0, y1) if lanes else None
        if self.lane_stack:
            self.add(self.lane_stack)
        self.label = None
        if label:
            self.label = styled(label, label_style)
            self.label.move_to(_p((x0 + x1) / 2, y1 + layout.STAGE_LABEL_GAP + self.label.height / 2))
            self.add(self.label)
        self.active = False

    def lane_center(self, i: int) -> np.ndarray:
        return self.lane_stack.slot(i)

    def slot(self, i: int, width: float | None = None) -> np.ndarray:
        return self.lane_stack.slot(i, width)

    def set_active(self, active: bool = True):
        """Estado ativo/inativo imediato (sem animação) — para blocos que ainda
        vão entrar em cena: animar só ``frame`` antes da entrada o promoveria a
        objeto de topo da cena, cobrindo as lanes."""
        self.active = active
        self.frame.set_fill(theme.SURFACE_2 if active else theme.SURFACE, 1)
        self.glow.set_stroke(opacity=0.25 if active else 0)
        return self

    def activate(self, run_time: float = ACTIVATE_SECONDS):
        self.active = True
        return AnimationGroup(self.frame.animate.set_fill(theme.SURFACE_2, 1),
                              self.glow.animate.set_stroke(opacity=0.25), run_time=run_time)

    def deactivate(self, run_time: float = ACTIVATE_SECONDS):
        self.active = False
        return AnimationGroup(self.frame.animate.set_fill(theme.SURFACE, 1),
                              self.glow.animate.set_stroke(opacity=0), run_time=run_time)

    def border_flash(self, run_time: float = theme.TICK_FLASH_SECONDS):
        """Pisca a borda no tique (M7): contorno ``TEXT`` sobreposto que entra e sai.

        Usa uma cópia do contorno para poder tocar junto com ``activate()``/
        ``deactivate()`` (que animam o mesmo ``frame``) sem conflito.
        """
        overlay = self.frame.copy().set_fill(opacity=0).set_stroke(theme.TEXT, opacity=1)
        return Succession(FadeIn(overlay, run_time=run_time / 2), FadeOut(overlay, run_time=run_time / 2))


class StageBlock(Block):
    """Um estágio: nome e cor de ``theme`` (PipelineStage do G3)."""

    def __init__(self, stage: str, x0: float, x1: float, y0: float = layout.BLOCK_Y[0],
                 y1: float = layout.BLOCK_Y[1], lanes: int = theme.LANES, label: str | None = None):
        self.stage = stage
        super().__init__(x0, x1, y0, y1, theme.STAGE_COLORS[stage], lanes,
                         label if label is not None else theme.STAGE_LABELS[stage])


class InstructionQueue(VGroup):
    """Fila como coluna de ``depth`` células, entrada mais antiga (head) em cima."""

    def __init__(self, x0: float, x1: float, y0: float = layout.BLOCK_Y[0], y1: float = layout.BLOCK_Y[1],
                 depth: int = layout.QUEUE_DEPTH, label: str | None = None):
        super().__init__()
        self.stage = "queue"
        self.stage_color = theme.ST_QUEUE
        self.x0, self.x1, self.y0, self.y1, self.n_cells = x0, x1, y0, y1, depth
        w = x1 - x0
        center = _p((x0 + x1) / 2, (y0 + y1) / 2)
        self.glow = RoundedRectangle(width=w + 0.08, height=y1 - y0 + 0.08, corner_radius=0.16,
                                     stroke_color=self.stage_color, stroke_width=theme.stroke(6), stroke_opacity=0,
                                     fill_opacity=0).move_to(center)
        self.frame = RoundedRectangle(width=w, height=y1 - y0, corner_radius=theme.BLOCK_CORNER_RADIUS,
                                      stroke_color=self.stage_color, stroke_width=theme.stroke(theme.BLOCK_BORDER_PX),
                                      fill_color=theme.SURFACE, fill_opacity=1).move_to(center)
        h = layout.queue_cell_height(y0, y1, depth)
        self.cells = VGroup(*[
            Rectangle(width=w - 2 * layout.LANE_INSET, height=h, stroke_color=theme.GRID,
                      stroke_width=theme.stroke(2), fill_opacity=0).move_to(self.cell_center(k))
            for k in range(depth)])
        self.add(self.glow, self.frame, self.cells)
        self.label = styled(label if label is not None else theme.STAGE_LABELS["queue"], "label")
        self.label.move_to(_p((x0 + x1) / 2, y1 + layout.STAGE_LABEL_GAP + self.label.height / 2))
        self.add(self.label)

    def cell_center(self, k: int) -> np.ndarray:
        return _p((self.x0 + self.x1) / 2, layout.queue_cell_y(k, self.y0, self.y1, self.n_cells))

    def window_outline(self, n: int = theme.LANES) -> Rectangle:
        h = layout.queue_cell_height(self.y0, self.y1, self.n_cells)
        top = self.y1 - layout.BLOCK_PAD
        return Rectangle(width=self.x1 - self.x0 - 0.06, height=h * n + 0.04, stroke_color=self.stage_color,
                         stroke_width=theme.stroke(4), fill_opacity=0).move_to(_p((self.x0 + self.x1) / 2, top - h * n / 2))

    set_active = Block.set_active
    border_flash = Block.border_flash
    activate = Block.activate
    deactivate = Block.deactivate


class DataFlowArrow(VGroup):
    """Seta de fluxo com estilo semântico: ``bus`` (dados, 4 px ``TEXT_DIM``),
    ``control`` (2 px tracejado), ``forward`` (tracejado ``SIG_FORWARD``),
    ``dependency`` (curva sólida ``SIG_STALL``)."""

    def __init__(self, start, end, kind: str = "bus", color: str | None = None, angle: float = -1.0):
        super().__init__()
        self.kind = kind
        if kind == "bus":
            arrow = Arrow(start, end, buff=0, color=color or theme.TEXT_DIM, stroke_width=theme.stroke(theme.BUS_PX),
                          tip_length=0.14, max_tip_length_to_length_ratio=0.5, max_stroke_width_to_length_ratio=100)
        elif kind == "dependency":
            arrow = CurvedArrow(np.asarray(start, float), np.asarray(end, float), angle=angle,
                                color=color or theme.SIG_STALL, stroke_width=theme.stroke(3), tip_length=0.12)
        elif kind in ("forward", "control"):
            c = color or (theme.SIG_FORWARD if kind == "forward" else theme.TEXT_DIM)
            width = theme.stroke(3 if kind == "forward" else theme.CONTROL_PX)
            arrow = DashedLine(start, end, color=c, stroke_width=width, dash_length=0.08)
            arrow.add_tip(tip_length=0.12)
        else:
            raise ValueError(f"tipo de seta desconhecido: {kind}")
        self.arrow = arrow
        self.add(arrow)


class PipelineView(VGroup):
    """4 ``StageBlock``s + ``InstructionQueue`` + barramentos, na geometria de
    ``layout.PIPE_COLUMNS`` (01-overview-visual.md §0.1)."""

    def __init__(self, columns: dict[str, tuple[float, float]] | None = None, lane_labels: bool = True):
        super().__init__()
        self.columns = dict(columns or layout.PIPE_COLUMNS)
        self.parts: dict[str, VGroup] = {}
        for stage in theme.STAGES:
            x0, x1 = self.columns[stage]
            self.parts[stage] = InstructionQueue(x0, x1) if stage == "queue" else StageBlock(stage, x0, x1)
        self.arrows: dict[str, DataFlowArrow] = {}
        for a, b in zip(theme.STAGES, theme.STAGES[1:]):
            self.arrows[b] = DataFlowArrow(_p(self.columns[a][1], layout.BUS_Y), _p(self.columns[b][0], layout.BUS_Y))
        self.lane_labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(layout.LANE_LABEL_X, layout.lane_y(i)))
                                    for i in range(theme.LANES)])
        self.add(*self.parts.values(), *self.arrows.values())
        if lane_labels:
            self.add(self.lane_labels)

    def block(self, stage: str):
        return self.parts[stage]

    @property
    def queue(self) -> InstructionQueue:
        return self.parts["queue"]

    def slot(self, stage: str, index: int, width: float | None = None) -> np.ndarray:
        if stage == "queue":
            return self.queue.cell_center(index)
        return self.parts[stage].slot(index, width)

    def column_center_x(self, stage: str) -> float:
        x0, x1 = self.columns[stage]
        return (x0 + x1) / 2


class PipelineMiniMap(VGroup):
    """Mini-mapa persistente (visual-style §6): caixas com rótulo; Fila mais baixa."""

    def __init__(self, left: float = layout.MINIMAP_LEFT, y: float = layout.TOP_BAND_Y, lit=theme.STAGES):
        super().__init__()
        self.boxes: dict[str, RoundedRectangle] = {}
        self.labels: dict[str, VGroup] = {}
        x = left
        for stage in theme.STAGES:
            label = styled(theme.MINIMAP_LABELS[stage], "small")
            h = layout.MINIMAP_QUEUE_H if stage == "queue" else layout.MINIMAP_BOX_H
            w = label.width + layout.MINIMAP_PAD
            color = theme.STAGE_COLORS[stage]
            box = RoundedRectangle(width=w, height=h, corner_radius=0.06, stroke_color=color,
                                   stroke_width=theme.stroke(2), fill_color=color,
                                   fill_opacity=theme.TOKEN_FILL_OPACITY).move_to(_p(x + w / 2, y))
            label.move_to(box.get_center())
            self.boxes[stage], self.labels[stage] = box, label
            self.add(box, label)
            x += w + layout.MINIMAP_GAP
        self.set_lit(lit)

    def set_lit(self, stages) -> "PipelineMiniMap":
        for s in theme.STAGES:
            k = 1.0 if s in stages else theme.DIM_OPACITY
            self.boxes[s].set_stroke(opacity=k).set_fill(opacity=theme.TOKEN_FILL_OPACITY * k)
            self.labels[s].set_opacity(k)
        return self
