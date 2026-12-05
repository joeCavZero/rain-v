"""Fila de instruções detalhada (EP02+): buffer circular de 8 entradas físicas.

Representa ``src/instruction_queue.v`` como ele é: as células 0…7 são as
posições do ``storage`` e **não se movem**; ``tail`` aponta a próxima célula a
ser escrita e ``head`` a próxima a ser lida, ambos módulo 8. Uma célula só
mostra conteúdo se estiver ocupada (``head`` … ``head + ocupação − 1``).

``tick()`` aplica a borda que encerra um ciclo: ``pop_amount`` entradas saem
a partir de ``head`` e as entradas novas entram a partir de ``tail``. A
regra de push do RTL (``can_push = (DEPTH − occupancy) >= 4``, avaliada no
estado do ciclo) é verificada, assim como os ponteiros e a ocupação
resultantes; um estado incoerente gera ``ValueError`` (nunca é desenhado).

Geometria: docs/videos/episodes/02-fetch-visual.md §0.2. Não substitui o
``InstructionQueue`` (coluna da vista do pipeline, EP01).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from manim import (AnimationGroup, FadeIn, Line, Rectangle, ReplacementTransform, RoundedRectangle, Triangle,
                   VGroup)

from rainv import theme
from rainv.components.anim import CrossFade
from rainv.utils.text import styled

DEPTH = 8
PUSH_GROUP = 4  # o fetch empurra um grupo de até 4 e exige 4 vagas


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


@dataclass(frozen=True)
class EntryData:
    """Conteúdo de uma entrada (o que o RTL grava: instrução, PC e previsão)."""

    mnemonic: str
    pc: int
    predicted_taken: bool = False
    predicted_target: int = 0


def can_push(occupancy: int, depth: int = DEPTH) -> bool:
    """``instruction_queue.v:38``."""
    return depth - occupancy >= PUSH_GROUP


class QueueEntry(VGroup):
    """Entrada de 3 faixas: instrução, PC e previsão (faixa rosa com o alvo quando prevista tomada)."""

    def __init__(self, data: EntryData, center: np.ndarray, width: float = 0.84, height: float = 1.1):
        super().__init__()
        self.data = data
        cx, cy = center[0], center[1]
        self.box = RoundedRectangle(width=width - 0.06, height=height - 0.06, corner_radius=0.06,
                                    stroke_color=theme.ST_QUEUE, stroke_width=theme.stroke(2),
                                    fill_color=theme.ST_QUEUE, fill_opacity=theme.TOKEN_FILL_OPACITY).move_to(center)
        top = cy + height / 2
        self.instr = styled(data.mnemonic, "mono_small").move_to(_p(cx, top - 0.28))
        self.pc = styled(f"0x{data.pc:02X}", "mono_small", theme.TEXT_DIM).move_to(_p(cx, top - 0.6))
        strip_y = cy - height / 2 + 0.07 + 0.13
        self.strip = Rectangle(width=width - 0.16, height=0.26, stroke_width=0, fill_color=theme.SURFACE_2,
                               fill_opacity=1).move_to(_p(cx, strip_y))
        self.add(self.box, self.instr, self.pc, self.strip)
        self.target = None
        if data.predicted_taken:
            self.strip.set_fill(theme.SIG_BRANCH, opacity=0.4)
            self.target = styled(f"→0x{data.predicted_target:02X}", "mono_small").move_to(self.strip.get_center())
            self.add(self.target)

    def band_points(self) -> dict[str, np.ndarray]:
        """Pontos à direita de cada faixa (para a anatomia "instrução / PC / previsão")."""
        x = self.box.get_right()[0]
        return {"instr": _p(x, self.instr.get_center()[1]), "pc": _p(x, self.pc.get_center()[1]),
                "pred": _p(x, self.strip.get_center()[1])}


class QueueBuffer(VGroup):
    def __init__(self, x0: float = -0.75, y0: float = 0.65, y1: float = 1.75, cell_w: float = 0.84,
                 gap: float = 0.08, depth: int = DEPTH, head: int = 0, tail: int = 0, occupancy: int = 0,
                 label: str = "Fila", dest_label: str = "Decode/Issue", dest_color: str = theme.ST_ISSUE):
        super().__init__()
        self.x0, self.y0, self.y1, self.cell_w, self.gap, self.n_cells = x0, y0, y1, cell_w, gap, depth
        self.head, self.tail, self.occupancy = head, tail, occupancy
        right = x0 + depth * cell_w + (depth - 1) * gap
        self.frame = RoundedRectangle(width=right - x0 + 0.16, height=y1 - y0 + 0.47, corner_radius=0.1,
                                      stroke_color=theme.ST_QUEUE, stroke_width=theme.stroke(theme.BLOCK_BORDER_PX),
                                      fill_color=theme.SURFACE, fill_opacity=1)
        self.frame.move_to(_p((x0 + right) / 2, (y0 + y1) / 2 + 0.155))
        self.label = styled(label, "label")
        self.label.move_to(_p(self.frame.get_left()[0] + self.label.width / 2, self.frame.get_top()[1] + 0.25))
        self.cells = VGroup(*[
            Rectangle(width=cell_w, height=y1 - y0, stroke_color=theme.GRID, stroke_width=theme.stroke(2),
                      fill_opacity=0).move_to(self.cell_center(k)) for k in range(depth)])
        self.indices = VGroup(*[styled(str(k), "mono_small", theme.TEXT_DIM).move_to(_p(self.cell_center(k)[0], y1 + 0.22))
                                for k in range(depth)])
        # ponteiros: triângulos sob a célula (head à esquerda do centro, tail à direita) + rótulos em linhas fixas
        self.head_tri = self._triangle(theme.ST_QUEUE)
        self.tail_tri = self._triangle(theme.ST_FETCH)
        self.head_lbl = styled("head", "mono_small", theme.ST_QUEUE)
        self.tail_lbl = styled("tail", "mono_small", theme.ST_FETCH)
        self._place_pointers(head, tail)
        self.occ_text = self._occ_text(occupancy)
        dest_w = 2.0
        self.dest = RoundedRectangle(width=dest_w, height=0.5, corner_radius=0.08, stroke_color=dest_color,
                                     stroke_width=theme.stroke(2), stroke_opacity=theme.DIM_OPACITY, fill_opacity=0)
        self.dest.move_to(_p(right - dest_w / 2 + 0.08, self.frame.get_top()[1] + 0.35))
        self.dest_label = styled(dest_label, "small", dest_color).move_to(self.dest.get_center())
        self.dest_label.set_opacity(theme.DIM_OPACITY)
        self.entries: dict[int, QueueEntry] = {}
        self.add(self.frame, self.label, self.cells, self.indices, self.head_tri, self.tail_tri, self.head_lbl,
                 self.tail_lbl, self.occ_text, self.dest, self.dest_label)

    # ---- geometria ----------------------------------------------------------------
    def cell_center(self, k: int) -> np.ndarray:
        return _p(self.x0 + self.cell_w / 2 + k * (self.cell_w + self.gap), (self.y0 + self.y1) / 2)

    def _triangle(self, color: str) -> Triangle:
        return Triangle(stroke_width=0, fill_color=color, fill_opacity=1).scale_to_fit_height(0.16)

    def _pointer_targets(self, head: int, tail: int):
        y_tri = self.y0 - 0.29
        hx, tx = self.cell_center(head)[0], self.cell_center(tail)[0]
        return (_p(hx - 0.14, y_tri), _p(tx + 0.14, y_tri), _p(hx, self.y0 - 0.57), _p(tx, self.y0 - 0.83))

    def _place_pointers(self, head: int, tail: int) -> None:
        h_tri, t_tri, h_lbl, t_lbl = self._pointer_targets(head, tail)
        self.head_tri.move_to(h_tri)
        self.tail_tri.move_to(t_tri)
        self.head_lbl.move_to(h_lbl)
        self.tail_lbl.move_to(t_lbl)

    def _occ_text(self, occ: int) -> VGroup:
        free = self.n_cells - occ
        a = styled(f"ocupação: {occ} · ", "mono_small")
        b = styled(f"vagas: {free}", "mono_small", theme.TEXT if can_push(occ, self.n_cells) else theme.SIG_STALL)
        b.next_to(a, np.array([1, 0, 0]), buff=0.08)
        g = VGroup(a, b)
        g.move_to(_p(self.x0 + g.width / 2, self.y0 - 1.2))
        return g

    def occupied_cells(self) -> list[int]:
        return [(self.head + i) % self.n_cells for i in range(self.occupancy)]

    # ---- estado ---------------------------------------------------------------------
    def entry(self, data: EntryData, cell: int) -> QueueEntry:
        return QueueEntry(data, self.cell_center(cell), self.cell_w, self.y1 - self.y0)

    def fill(self, entries: list[tuple[int, EntryData]]) -> VGroup:
        """Estado inicial sem animação: ``[(célula, dados)]`` nas células ocupadas, na ordem de idade."""
        cells = [c for c, _ in entries]
        if cells != self.occupied_cells():
            raise ValueError(f"células {cells} ≠ ocupadas {self.occupied_cells()}")
        group = VGroup()
        for c, d in entries:
            self.entries[c] = self.entry(d, c)
            group.add(self.entries[c])
        self.add(group)
        return group

    def tick(self, pops: int, pushes: list[tuple[object, EntryData]], head: int, tail: int, occupancy: int,
             run_time: float = 0.7) -> AnimationGroup:
        """Borda que encerra o ciclo: ``pops`` saem por ``head``; ``pushes`` = ``[(token de origem ou None,
        dados)]`` entram por ``tail``. ``head``/``tail``/``occupancy`` = estado observado do ciclo seguinte."""
        if pops > min(self.occupancy, PUSH_GROUP):
            raise ValueError(f"pop de {pops} com ocupação {self.occupancy}")
        if pushes and not can_push(self.occupancy, self.n_cells):
            raise ValueError(f"push com só {self.n_cells - self.occupancy} vaga(s) (can_push = 0)")
        if len(pushes) > PUSH_GROUP:
            raise ValueError("o fetch empurra no máximo 4 entradas por ciclo")
        exp = ((self.head + pops) % self.n_cells, (self.tail + len(pushes)) % self.n_cells,
               self.occupancy - pops + len(pushes))
        if exp != (head, tail, occupancy):
            raise ValueError(f"estado incoerente: esperado head/tail/ocupação {exp}, traço {(head, tail, occupancy)}")
        anims = []
        for i in range(pops):
            cell = (self.head + i) % self.n_cells
            ent = self.entries.pop(cell, None)
            if ent is None:
                raise ValueError(f"pop da célula {cell}, que não tem entrada desenhada")
            anims.append(ent.animate(run_time=run_time).move_to(self.dest.get_center()).scale(0.5).set_opacity(0))
        for i, (src, data) in enumerate(pushes):
            cell = (self.tail + i) % self.n_cells
            if cell in self.entries:
                raise ValueError(f"push na célula {cell}, ainda ocupada")
            ent = self.entry(data, cell)
            self.entries[cell] = ent
            if src is not None:  # o token do Fetch vira a entrada (sai de cena; a entrada fica)
                anims.append(ReplacementTransform(src, ent, run_time=run_time))
            else:
                anims.append(FadeIn(ent, scale=0.95, run_time=run_time))
        self.head, self.tail, self.occupancy = head, tail, occupancy
        h_tri, t_tri, h_lbl, t_lbl = self._pointer_targets(head, tail)
        anims += [self.head_tri.animate(run_time=run_time).move_to(h_tri),
                  self.tail_tri.animate(run_time=run_time).move_to(t_tri),
                  self.head_lbl.animate(run_time=run_time).move_to(h_lbl),
                  self.tail_lbl.animate(run_time=run_time).move_to(t_lbl),
                  CrossFade(self.occ_text, self._occ_text(occupancy), run_time=run_time)]
        return AnimationGroup(*anims)

    def window_outline(self, n: int = 4) -> VGroup:
        """Contorno das ``n`` posições a partir de ``head`` (janela do decode); divide-se se der a volta."""
        cells = [(self.head + i) % self.n_cells for i in range(n)]
        runs, cur = [], [cells[0]]
        for c in cells[1:]:
            if c == cur[-1] + 1:
                cur.append(c)
            else:
                runs.append(cur)
                cur = [c]
        runs.append(cur)
        g = VGroup()
        for run in runs:
            a, b = self.cell_center(run[0]), self.cell_center(run[-1])
            w = b[0] - a[0] + self.cell_w + 0.08
            g.add(Rectangle(width=w, height=self.y1 - self.y0 + 0.08, stroke_color=theme.ST_QUEUE,
                            stroke_width=theme.stroke(4), fill_opacity=0).move_to((a + b) / 2))
        return g

    def anatomy(self, cell: int, texts: tuple[str, str, str], label_x: float) -> VGroup:
        """Rótulos das 3 faixas da entrada em ``cell``, à direita, ligados por linhas finas."""
        pts = self.entries[cell].band_points()
        g = VGroup()
        for key, text in zip(("instr", "pc", "pred"), texts):
            lbl = styled(text, "small", theme.TEXT_DIM)
            lbl.move_to(_p(label_x + lbl.width / 2, pts[key][1]))
            g.add(Line(pts[key] + _p(0.04, 0), _p(label_x - 0.06, pts[key][1]), stroke_color=theme.TEXT_DIM,
                       stroke_width=theme.stroke(2)), lbl)
        return g

