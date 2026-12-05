"""Geometria comum da série (visual-style.md §5 e 01-overview-visual.md §0).

Coordenadas em unidades Manim (origem no centro, 1 u = 135 px @1080p).
Toda posição reutilizada por mais de um componente/cena fica aqui.
"""

from __future__ import annotations

from rainv import theme

X_MIN = -theme.FRAME_WIDTH_UNITS / 2 + theme.SAFE_MARGIN  # −6,61
X_MAX = -X_MIN
Y_MIN = -theme.FRAME_HEIGHT_UNITS / 2 + theme.SAFE_MARGIN  # −3,5
Y_MAX = -Y_MIN

R_TOP = (2.9, 3.5)
R_MAIN = (-0.75, 2.85)
R_MID = (-2.6, -0.9)
R_CAP = (-3.5, -2.75)
TOP_BAND_Y = 3.2
CAPTION_MAX_WIDTH = 11.0
CAPTION_LINE_Y = (-2.92, -3.25)  # 1ª e 2ª linha de R-CAP (entrelinha 1,25 em de 36 px)

# Vista do pipeline (01-overview-visual.md §0.1)
BLOCK_Y = (-0.6, 2.4)
BLOCK_PAD = 0.075
LANE_HEIGHT = 0.6
LANE_GAP = 0.15
LANE_INSET = 0.1  # margem horizontal das lanes dentro do bloco
STAGE_LABEL_GAP = 0.25
PIPE_COLUMNS = {
    "fetch": (-6.2, -3.8),
    "queue": (-3.4, -1.8),
    "issue": (-1.4, 1.0),
    "exec": (1.4, 3.8),
    "memwb": (4.2, 6.6),
}
LANE_LABEL_X = -6.45
BUS_Y = (BLOCK_Y[0] + BLOCK_Y[1]) / 2
QUEUE_DEPTH = 8


def lane_y(i: int, top: float = BLOCK_Y[1]) -> float:
    """Centro da lane i (L0 em cima) num bloco cujo topo está em ``top``."""
    return top - BLOCK_PAD - LANE_HEIGHT / 2 - (LANE_HEIGHT + LANE_GAP) * i


def queue_cell_height(y0: float = BLOCK_Y[0], y1: float = BLOCK_Y[1], depth: int = QUEUE_DEPTH) -> float:
    return (y1 - y0 - 2 * BLOCK_PAD) / depth


def queue_cell_y(k: int, y0: float = BLOCK_Y[0], y1: float = BLOCK_Y[1], depth: int = QUEUE_DEPTH) -> float:
    h = queue_cell_height(y0, y1, depth)
    return y1 - BLOCK_PAD - h * (k + 0.5)


# Elementos persistentes
MINIMAP_LEFT = X_MIN
MINIMAP_BOX_H = 0.4
MINIMAP_QUEUE_H = 0.28
MINIMAP_GAP = 0.12
MINIMAP_PAD = 0.3
CLOCK_RIGHT = X_MAX
SEAL_ANCHOR = (X_MIN, Y_MIN)
