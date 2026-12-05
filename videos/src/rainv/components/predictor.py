"""Preditor do front-end (EP02+): BTB e contador saturante de 2 bits.

* ``CounterFSM``: os 4 estados de ``branch_predictor.v`` (00 forte NT … 11
  forte T) com as transições reais de ``saturate`` (tomado: +1 até 11; não
  tomado: −1 até 00). **Previsão** (``predict``) só lê o bit 1 e não muda
  nada; **atualização** (``update``) move o marcador pelo arco correspondente
  e só acontece quando a cena a chama, no tique de um treino do traço.
* ``BTBTable``: linhas do ``branch_target_buffer.v`` (válido, tag, alvo,
  tipo), consulta por PC (índice ``PC[5:2]``, tag ``PC[31:6]``), acerto ou
  falha, linha selecionada e escrita (``update``).

Geometria: docs/videos/episodes/02-fetch-visual.md §0.3.
"""

from __future__ import annotations

import numpy as np
from manim import (AnimationGroup, ArcBetweenPoints, Arrow, Circle, CurvedArrow, Line, MoveAlongPath, Rectangle,
                   RoundedRectangle, Succession, VGroup, there_and_back)

from rainv import theme
from rainv.components.anim import CrossFade
from rainv.components.icons import check_icon, cross_icon
from rainv.utils.text import styled

STRONG_NT, WEAK_NT, WEAK_T, STRONG_T = 0, 1, 2, 3
STATE_NAMES = ("forte NT", "fraco NT", "fraco T", "forte T")
BTB_ENTRIES = 16
KIND_NAMES = {0: "condicional", 1: "JAL", 2: "JALR"}


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


def next_state(state: int, taken: bool) -> int:
    """``saturate`` de ``branch_predictor.v:50-59``."""
    if not 0 <= state <= 3:
        raise ValueError(f"estado {state} fora de 0..3")
    if taken:
        return STRONG_T if state == STRONG_T else state + 1
    return STRONG_NT if state == STRONG_NT else state - 1


def predicts_taken(state: int) -> bool:
    """Previsão = bit 1 do contador (``branch_predictor.v:71``)."""
    return bool(state >> 1)


def btb_index(pc: int, entries: int = BTB_ENTRIES) -> int:
    return (pc >> 2) & (entries - 1)


def btb_tag(pc: int) -> int:
    return pc >> 6


class CounterFSM(VGroup):
    def __init__(self, center_x: float = 3.4, y: float = 1.15, spacing: float = 1.45, radius: float = 0.36,
                 state: int = WEAK_NT, title: str = "Contador de 2 bits",
                 subtitle: str | None = "64 contadores · índice = PC[7:2]", marker_label: str = "contador 12",
                 labels=("tomado", "não tomado", "prevê tomado")):
        super().__init__()
        self.state, self.y, self.r = state, y, radius
        self.xs = [center_x + (i - 1.5) * spacing for i in range(4)]
        self.circles = VGroup(*[Circle(radius=radius, stroke_color=theme.TEXT_DIM, stroke_width=theme.stroke(3),
                                       fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(x, y)) for x in self.xs])
        self.codes = VGroup(*[styled(f"{s:02b}", "code").move_to(_p(x, y)) for s, x in enumerate(self.xs)])
        self.names = VGroup(*[styled(n, "small", theme.TEXT_DIM).move_to(_p(x, y - 0.65))
                              for n, x in zip(STATE_NAMES, self.xs)])
        lt, lnt, lpred = labels
        # fundo "prevê tomado" atrás dos estados 10 e 11
        x2, x3 = self.xs[2], self.xs[3]
        self.taken_zone = RoundedRectangle(width=x3 - x2 + 2 * radius + 0.4, height=2 * radius + 0.95,
                                           corner_radius=0.15, stroke_width=0, fill_color=theme.SIG_BRANCH,
                                           fill_opacity=0.15).move_to(_p((x2 + x3) / 2, y - 0.25))
        self.zone_label = styled(lpred, "small", theme.SIG_BRANCH).move_to(_p((x2 + x3) / 2, y - 1.4))
        # arcos: tomado por cima (→), não tomado por baixo (←), laços nas pontas
        self.arcs_taken = VGroup()
        self.arcs_not = VGroup()
        for i in range(3):
            a = CurvedArrow(_p(self.xs[i] + radius * 0.7, y + radius * 0.75), _p(self.xs[i + 1] - radius * 0.7, y + radius * 0.75),
                            angle=-np.pi / 2.6, color=theme.TEXT_DIM, stroke_width=theme.stroke(2), tip_length=0.14)
            b = CurvedArrow(_p(self.xs[i + 1] - radius * 0.7, y - radius * 0.75), _p(self.xs[i] + radius * 0.7, y - radius * 0.75),
                            angle=-np.pi / 2.6, color=theme.TEXT_DIM, stroke_width=theme.stroke(2), tip_length=0.14)
            self.arcs_taken.add(a)
            self.arcs_not.add(b)
        self.loop_taken = CurvedArrow(_p(self.xs[3] + radius * 0.5, y + radius * 0.85), _p(self.xs[3] + radius * 0.95, y - 0.05),
                                      angle=-np.pi * 1.2, color=theme.TEXT_DIM, stroke_width=theme.stroke(2), tip_length=0.12)
        self.loop_not = CurvedArrow(_p(self.xs[0] - radius * 0.5, y - radius * 0.85), _p(self.xs[0] - radius * 0.95, y + 0.05),
                                    angle=-np.pi * 1.2, color=theme.TEXT_DIM, stroke_width=theme.stroke(2), tip_length=0.12)
        mid = (self.xs[1] + self.xs[2]) / 2
        self.label_taken = styled(lt, "small", theme.TEXT_DIM).move_to(_p(mid, y + 0.78))
        self.label_not = styled(lnt, "small", theme.TEXT_DIM).move_to(_p(mid, y - 1.02))
        self.title = styled(title, "label").move_to(_p(center_x, y + 1.4))
        self.subtitle = styled(subtitle, "mono_small", theme.TEXT_DIM).move_to(_p(center_x, y + 1.05)) if subtitle else VGroup()
        self.marker = Circle(radius=radius + 0.1, stroke_color=theme.BRAND_CYAN, stroke_width=theme.stroke(4),
                             fill_opacity=0).move_to(_p(self.xs[state], y))
        self.marker_label = styled(marker_label, "small").move_to(_p(self.xs[state], y - 1.75))
        self.add(self.taken_zone, self.zone_label, self.arcs_taken, self.arcs_not, self.loop_taken, self.loop_not,
                 self.circles, self.codes, self.names, self.label_taken, self.label_not, self.title, self.subtitle,
                 self.marker, self.marker_label)

    def arc(self, state: int, taken: bool):
        """Arco que a transição percorre a partir de ``state``."""
        if taken:
            return self.loop_taken if state == STRONG_T else self.arcs_taken[state]
        return self.loop_not if state == STRONG_NT else self.arcs_not[state - 1]

    def predict(self, run_time: float = 0.6):
        """Leitura: o bit 1 do estado atual pulsa (``SIG_BRANCH`` se prevê tomado). Não muda o estado."""
        bit1 = self.codes[self.state][0]
        color = theme.SIG_BRANCH if predicts_taken(self.state) else theme.TEXT
        return Succession(bit1.animate(run_time=run_time / 2).set_color(color).scale(1.3),
                          bit1.animate(run_time=run_time / 2).scale(1 / 1.3))

    def train(self, taken: bool, run_time: float = 0.8) -> AnimationGroup:
        """Treino (no tique): o marcador percorre o arco de ``saturate`` e o rótulo o acompanha."""
        new = next_state(self.state, taken)
        arc = self.arc(self.state, taken)
        flash = arc.animate(rate_func=there_and_back, run_time=run_time).set_color(theme.BRAND_CYAN)
        if new == self.state:  # saturado: o laço pulsa e o marcador fica
            anims = [flash]
        else:  # mesmo sentido dos arcos desenhados: por cima indo à direita, por baixo indo à esquerda
            path = ArcBetweenPoints(self.marker.get_center(), _p(self.xs[new], self.y), angle=-np.pi / 2.6)
            anims = [MoveAlongPath(self.marker, path, run_time=run_time),
                     self.marker_label.animate(run_time=run_time).move_to(
                         _p(self.xs[new], self.marker_label.get_center()[1])),
                     flash]
        self.state = new
        return AnimationGroup(*anims)

    def highlight_arcs(self, taken: bool, run_time: float = 0.5):
        group = VGroup(self.arcs_taken, self.loop_taken, self.label_taken) if taken else \
            VGroup(self.arcs_not, self.loop_not, self.label_not)
        return group.animate(rate_func=there_and_back, run_time=run_time).set_color(theme.TEXT)


class BTBTable(VGroup):
    """Subconjunto de linhas do BTB com consulta pelos PCs de um grupo de busca."""

    COLS = (("índice", 0.7), ("válido", 0.8), ("tag", 0.8), ("alvo", 1.1), ("tipo", 1.6))

    def __init__(self, rows: list[dict], lookup_pcs: list[int] | None = None, left: float = -5.3,
                 header_y: float = 2.1, first_row_y: float = 1.4, step: float = 0.4,
                 title: str = "BTB · 16 entradas", pc_x: float = -6.25, icon_x: float = -0.05):
        super().__init__()
        self.left, self.step, self.first_row_y, self.icon_x = left, step, first_row_y, icon_x
        self.col_x = []
        x = left
        for _, w in self.COLS:
            self.col_x.append(x + w / 2)
            x += w
        self.right_x = x
        self.title = styled(title, "label")
        self.title.move_to(_p(left + self.title.width / 2, header_y + 0.45))
        self.header = VGroup(*[styled(n, "small", theme.TEXT_DIM).move_to(_p(cx, header_y))
                               for (n, _), cx in zip(self.COLS, self.col_x)])
        self.indices = [r["index"] for r in rows]
        self.row_groups: dict[int, VGroup] = {}
        self.cells: dict[int, list] = {}
        self.grid = VGroup()
        top = header_y - 0.2
        bottom = first_row_y - step * (len(rows) - 1) - step / 2
        self.grid.add(Line(_p(left, top), _p(self.right_x, top), stroke_color=theme.GRID, stroke_width=theme.stroke(2)))
        for i, r in enumerate(rows):
            y = self.row_y(r["index"])
            vals = self.format_row(r)
            texts = [styled(v, "mono_small", theme.TEXT if (r["valid"] or k < 2) else theme.TEXT_DIM).move_to(_p(cx, y))
                     for k, (v, cx) in enumerate(zip(vals, self.col_x))]
            box = Rectangle(width=self.right_x - left, height=step, stroke_color=theme.GRID, stroke_width=theme.stroke(1),
                            fill_opacity=0).move_to(_p((left + self.right_x) / 2, y))
            g = VGroup(box, *texts)
            self.row_groups[r["index"]] = g
            self.cells[r["index"]] = texts
        self.dots = VGroup(styled("⋮", "mono_small", theme.TEXT_DIM).move_to(_p(self.col_x[0], top - 0.12)),
                           styled("⋮", "mono_small", theme.TEXT_DIM).move_to(_p(self.col_x[0], bottom - 0.2)))
        self.add(self.title, self.header, self.grid, *self.row_groups.values(), self.dots)
        self.pc_labels = VGroup()
        self.arrows = VGroup()
        for pc in lookup_pcs or []:
            idx = btb_index(pc)
            if idx not in self.row_groups:
                raise ValueError(f"PC 0x{pc:X} consulta a linha {idx}, que não está na tabela")
            lbl = styled(f"0x{pc:02X}", "code").move_to(_p(pc_x, self.row_y(idx)))
            self.pc_labels.add(lbl)
            self.arrows.add(Arrow(lbl.get_right() + _p(0.05, 0), _p(left - 0.03, self.row_y(idx)), buff=0,
                                  stroke_width=theme.stroke(2), color=theme.TEXT_DIM, tip_length=0.12,
                                  max_tip_length_to_length_ratio=0.5))

    def row_y(self, index: int) -> float:
        return self.first_row_y - self.step * self.indices.index(index)

    @staticmethod
    def format_row(r: dict) -> list[str]:
        if not r["valid"]:
            return [str(r["index"]), "0", "—", "—", "—"]
        return [str(r["index"]), "1", str(r["tag"]), f"0x{r['target']:02X}", KIND_NAMES[r["kind"]]]

    def lookup(self, pc: int, row: dict) -> tuple[bool, VGroup]:
        """Acerto = entrada válida e tag igual (``branch_target_buffer.v:68-69``); devolve (acerto, ícone)."""
        hit = bool(row["valid"]) and row["tag"] == btb_tag(pc)
        icon = check_icon() if hit else cross_icon()
        icon.move_to(_p(self.icon_x, self.row_y(row["index"])))
        return hit, icon

    def select(self, index: int, run_time: float = 0.4):
        box = self.row_groups[index][0]
        return box.animate(run_time=run_time).set_stroke(theme.SIG_BRANCH, width=theme.stroke(3))

    def pulse_fields(self, index: int, fields=(3, 4), run_time: float = 0.6):
        return AnimationGroup(*[self.cells[index][k].animate(rate_func=there_and_back, run_time=run_time).scale(1.08)
                                for k in fields])

    def write_entry(self, row: dict, run_time: float = 0.5):
        """Escrita de uma linha (no tique do treino)."""
        anims = []
        for k, (v, cx) in enumerate(zip(self.format_row(row), self.col_x)):
            new = styled(v, "mono_small").move_to(_p(cx, self.row_y(row["index"])))
            anims.append(CrossFade(self.cells[row["index"]][k], new, run_time=run_time))
        return AnimationGroup(*anims)
