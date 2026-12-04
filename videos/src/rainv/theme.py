"""Tema visual centralizado da série RAIN-V.

Fonte única: ``docs/videos/visual-style.md``. Nenhuma cor, fonte ou tamanho
pode ser escrito fora deste módulo (production-guide.md §3, "Regras").
Valores que não estavam no visual-style e foram decididos na revisão G3
estão marcados com ``# G3`` e documentados em ``docs/AUDIT_G3_EP01.md``.

Este módulo não importa o Manim: é só dados + conversões, para poder ser
testado rapidamente. Use ``font_size(px)`` e ``stroke(px)`` ao criar
objetos Manim.
"""

from __future__ import annotations

from types import MappingProxyType

# --------------------------------------------------------------------------
# Quadro e escala (visual-style.md, introdução e §5)
# --------------------------------------------------------------------------
FRAME_PIXEL_WIDTH = 1920
FRAME_PIXEL_HEIGHT = 1080
FRAME_HEIGHT_UNITS = 8.0
FRAME_WIDTH_UNITS = FRAME_HEIGHT_UNITS * FRAME_PIXEL_WIDTH / FRAME_PIXEL_HEIGHT  # 14.222…
PX_PER_UNIT = FRAME_PIXEL_HEIGHT / FRAME_HEIGHT_UNITS  # 135.0 ("1 unidade ≈ 135 px")
FPS = 30  # G3: série em 30 fps (antes 60; ver AUDIT_G3_EP01.md)

SAFE_MARGIN = 0.5  # unidades (≈ 68 px) em todas as bordas
TOP_BAND_HEIGHT = 0.6  # faixa superior (mini-mapa à esquerda, relógio à direita)


def px(value_px: float) -> float:
    """Converte pixels @1080p em unidades Manim."""
    return value_px / PX_PER_UNIT


# Manim CE: Text(font_size=f) tem corpo (em) de f/72 unidades
# (DEFAULT_FONT_SIZE=48 -> 2/3 u). Medido: Inter "H" com f=48 tem 65,5 px
# de altura de maiúscula = 0,727 em de 90 px.  G3: "px" no visual-style é
# o tamanho do corpo (em), como em CSS.
_FONT_UNITS_PER_POINT = 1 / 72


def font_size(size_px: float) -> float:
    """Tamanho tipográfico do visual-style (px @1080p) -> ``font_size`` do Manim."""
    return px(size_px) / _FONT_UNITS_PER_POINT


# Cairo (Manim CE): stroke_width w desenha w * 0.01 unidades -> 1,35 px @1080p.
_STROKE_UNITS_PER_WIDTH = 0.01


def stroke(width_px: float) -> float:
    """Espessura em px @1080p -> ``stroke_width`` do Manim."""
    return px(width_px) / _STROKE_UNITS_PER_WIDTH


# --------------------------------------------------------------------------
# Paleta (visual-style.md §2) — não acrescentar cores aqui sem alterar o doc
# --------------------------------------------------------------------------
BG = "#0B1020"
SURFACE = "#141B2E"
SURFACE_2 = "#1C2540"
GRID = "#24304D"
TEXT = "#E6EDF7"
TEXT_DIM = "#8A97B0"
BRAND_BLUE = "#2F6BFF"
BRAND_CYAN = "#18C8E8"

ST_FETCH = "#22D3EE"
ST_QUEUE = "#60A5FA"
ST_ISSUE = "#A78BFA"
ST_EXEC = "#FB923C"
ST_MEMWB = "#34D399"

SIG_FORWARD = "#FACC15"
SIG_STALL = "#F87171"
SIG_BRANCH = "#F472B6"
SIG_KILL = "#64748B"
SIG_OK = "#34D399"
SIG_DATA = "#E6EDF7"

BASE_COLORS = MappingProxyType({
    "BG": BG, "SURFACE": SURFACE, "SURFACE_2": SURFACE_2, "GRID": GRID,
    "TEXT": TEXT, "TEXT_DIM": TEXT_DIM, "BRAND_BLUE": BRAND_BLUE,
    "BRAND_CYAN": BRAND_CYAN,
})
SEMANTIC_COLORS = MappingProxyType({
    "SIG_FORWARD": SIG_FORWARD, "SIG_STALL": SIG_STALL, "SIG_BRANCH": SIG_BRANCH,
    "SIG_KILL": SIG_KILL, "SIG_OK": SIG_OK, "SIG_DATA": SIG_DATA,
})

# Estágios, na ordem do pipeline. "queue" não é estágio (é a fila entre
# Fetch e Decode/Issue), mas tem cor própria. Rótulos = visual-style §2.2.
STAGES = ("fetch", "queue", "issue", "exec", "memwb")
STAGE_COLORS = MappingProxyType({
    "fetch": ST_FETCH, "queue": ST_QUEUE, "issue": ST_ISSUE,
    "exec": ST_EXEC, "memwb": ST_MEMWB,
})
STAGE_LABELS = MappingProxyType({
    "fetch": "Fetch", "queue": "Fila", "issue": "Decode/Issue",
    "exec": "Execute", "memwb": "Memory/Writeback",
})
# Rótulos curtos do mini-mapa (visual-style §6).
MINIMAP_LABELS = MappingProxyType({
    "fetch": "Fetch", "queue": "Fila", "issue": "Decode/Issue",
    "exec": "Execute", "memwb": "Mem/WB",
})
PIPELINE_STAGE_COUNT = 4  # Fetch, Decode/Issue, Execute, Memory/Writeback (+ fila)
LANES = 4  # L0 (mais antiga) em cima ... L3 embaixo

# Restrições de contraste (visual-style §2.3)
MIN_TEXT_PX_BRAND_BLUE = 48  # BRAND_BLUE só em texto >= 48 px
NEVER_TEXT = frozenset({"SIG_KILL"})  # SIG_KILL nunca em texto

# --------------------------------------------------------------------------
# Opacidades (visual-style §1, §4)
# --------------------------------------------------------------------------
DIM_OPACITY = 0.30  # "o resto fica em 30% de opacidade"
TOKEN_FILL_OPACITY = 0.20  # token: preenchimento 20% da cor do estágio
CODE_HIGHLIGHT_OPACITY = 0.15  # faixa de destaque de linha de código
CODE_DIM_OPACITY = 0.50  # demais linhas do painel de código

# --------------------------------------------------------------------------
# Tipografia (visual-style §3)
# --------------------------------------------------------------------------
FONT_SANS = "Inter"
FONT_SANS_FALLBACK = "sans-serif"
FONT_MONO = "JetBrains Mono"
FONT_MONO_FALLBACK = "DejaVu Sans Mono"

# (fonte lógica, tamanho px @1080p, peso Pango)
TYPE_SCALE = MappingProxyType({
    "episode_title": ("sans", 72, "BOLD"),
    "scene_title": ("sans", 48, "SEMIBOLD"),
    "body": ("sans", 36, "NORMAL"),  # texto explicativo / legendas
    "label": ("sans", 30, "MEDIUM"),  # rótulos de bloco
    "code": ("mono", 30, "NORMAL"),  # Verilog / assembly
    "value": ("mono", 30, "MEDIUM"),  # valores, bits, PCs
    "small": ("sans", 26, "NORMAL"),  # rodapé, selo "ilustrativo", L3…L0
    "mono_small": ("mono", 26, "NORMAL"),  # tokens dentro da fila, cabeçalho de código
})
MIN_TEXT_PX = 26
MAX_WORDS_PER_LINE = 12
MAX_CAPTION_LINES = 2
LINE_SPACING_EM = 1.25  # G3: entrelinha das legendas de 2 linhas

# --------------------------------------------------------------------------
# Formas e linhas (visual-style §4)
# --------------------------------------------------------------------------
BLOCK_CORNER_RADIUS = 0.12  # u
CODE_PANEL_CORNER_RADIUS = 0.10  # u
BLOCK_BORDER_PX = 3
BUS_PX = 4
CONTROL_PX = 2
TOKEN_SIZE = (2.4, 0.5)  # u, pílula completa
MAX_HIGHLIGHTED_BLOCKS = 3
CODE_PANEL_LINES = (6, 10)  # painel de código: 6–10 linhas (EP01 usa 2: exceção G3)

# --------------------------------------------------------------------------
# Tempos (visual-style §1, §7) — segundos
# --------------------------------------------------------------------------
READING_WORDS_PER_SECOND = 3.0
MIN_CAPTION_SECONDS = 2.0
MIN_SECONDS_BETWEEN_EVENTS = 1.5
QUICK_GROUP_MAX_SECONDS = 2.0
CYCLE_SECONDS_DETAILED = (1.2, 2.0)
CYCLE_SECONDS_TIMELAPSE = 0.5
TICK_SECONDS = 0.3
TICK_FLASH_SECONDS = 0.15
EPISODE_SECONDS = 90.0
RENDER_TOLERANCE_SECONDS = 3.0  # vídeo renderizado: 87–93 s

DURATIONS = MappingProxyType({
    "block_in": (0.4, 0.6),
    "stage_advance": (0.6, 0.8),
    "tick": (0.3, 0.3),
    "bus_value": (0.5, 0.8),
    "forward": (0.8, 0.8),
    "stall": (0.6, 0.6),
    "flush": (0.8, 0.8),
    "code_highlight": (0.4, 0.4),
    "scene_change": (0.5, 0.5),
})


def count_words(text: str) -> int:
    """Conta palavras como na revisão G3: separadores sem letra/dígito
    ("·", "=", "—", "→") não contam; números ("3,73", "4-wide") contam."""
    return sum(1 for tok in text.split() if any(ch.isalnum() for ch in tok))


def min_caption_seconds(words: int) -> float:
    """Tempo mínimo em tela: max(2 s, palavras / 3)."""
    return max(MIN_CAPTION_SECONDS, words / READING_WORDS_PER_SECOND)
