"""Decode/Issue (EP03+): janela decodificada, comparações RAW, máscaras por lane e cadeia de prefixo.

Geometria: docs/videos/episodes/03-decode-issue-visual.md §0.2. As linhas
de todos os componentes ficam nas alturas das lanes de ``layout.lane_y``
(L0 em cima), as mesmas do bloco Execute (``StageBlock``) ao lado: uma lane
da janela e a lane de Execute em que ela entra estão sempre na mesma altura.

* ``DecodeTable`` — uma linha por lane: rótulo, token da instrução e os
  campos decodificados ``rd``/``rs1``/``rs2`` (``—`` = campo não usado:
  ``uses_rs*`` = 0, ou ``rd`` que não gera dependência — ``reg_write`` = 0
  ou ``x0``).
* ``CompareMatrix`` — as 6 comparações do ``dependency_checker`` (pares
  ``j < l``): linha = lane que lê, coluna = lane mais antiga que escreve.
* ``MaskColumn`` — máscara de 4 bits **em coluna** (bit *i* na altura da
  lane *i*), com a forma escrita do RTL (lane 3 à esquerda) no rodapé.
* ``PrefixChain`` — os elos ``consumed[i-1] → consumed[i]`` entre as
  células da coluna ``issue_valid``.
* ``BinaryFields`` — a palavra de 32 bits separada nos campos do tipo R.
* ``RegisterReadPorts`` — banco x0…x7 em coluna e as 8 leituras da janela.
"""

from __future__ import annotations

import numpy as np
from manim import AnimationGroup, Create, Dot, FadeIn, Line, MoveAlongPath, Rectangle, Succession, VGroup

from rainv import layout, theme
from rainv.components.anim import CrossFade
from rainv.components.icons import lock_icon
from rainv.components.instruction import InstrToken
from rainv.utils.text import styled

ROW_Y = tuple(layout.lane_y(i) for i in range(theme.LANES))
HEADER_Y = layout.BLOCK_Y[1] + 0.22
FOOTER_Y = ROW_Y[-1] - 0.5
CELL_H = 0.46
EMPTY = "—"


def _p(x: float, y: float) -> np.ndarray:
    return np.array([x, y, 0.0])


def reg_text(r: int | None) -> str:
    return EMPTY if r is None else f"x{r}"


class DecodeTable(VGroup):
    """Janela decodificada: tokens em ``token_x`` e campos em ``field_x`` (rd, rs1, rs2)."""

    FIELDS = ("rd", "rs1", "rs2")

    def __init__(self, rows: list[tuple[str | None, int | None, int | None, int | None]], token_x: float = -5.0,
                 field_x: tuple[float, float, float] = (-3.4, -2.75, -2.1), label_x: float = -6.4,
                 cell_w: float = 0.58, stage: str = "issue", headers: tuple[str, str, str] = FIELDS):
        super().__init__()
        self.token_x, self.field_x, self.cell_w, self.stage_name = token_x, field_x, cell_w, stage
        self.labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(_p(label_x, y))
                               for i, y in enumerate(ROW_Y)])
        self.headers = VGroup(*[styled(h, "mono_small", theme.TEXT_DIM).move_to(_p(x, HEADER_Y))
                                for h, x in zip(headers, field_x)])
        self.tokens: list[InstrToken | None] = []
        self.cells = VGroup()   # 4 × 3 caixas
        self.texts = VGroup()   # 4 × 3 textos
        self.values: list[str] = []  # texto atual de cada célula (o Text de um CrossFade não guarda .text)
        self.marked: set[int] = set()
        for i, (text, rd, rs1, rs2) in enumerate(rows):
            self.tokens.append(self._token(text, i))
            for k, (x, r) in enumerate(zip(field_x, (rd, rs1, rs2))):
                box = Rectangle(width=cell_w, height=CELL_H, stroke_color=theme.GRID, stroke_width=theme.stroke(2),
                                fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(x, ROW_Y[i]))
                self.cells.add(box)
                self.texts.add(self._value(r, box))
                self.values.append(reg_text(r))
        self.token_group = VGroup(*[t for t in self.tokens if t is not None])
        self.add(self.labels, self.headers, self.cells, self.texts, self.token_group)

    # ---- peças ---------------------------------------------------------------------------
    def _token(self, text: str | None, lane: int) -> InstrToken | None:
        if text is None:
            return None
        return InstrToken(text, mode="decode", stage=self.stage_name, position=_p(self.token_x, ROW_Y[lane]))

    @staticmethod
    def _value(r: int | None, box) -> VGroup:
        return styled(reg_text(r), "mono_small", theme.TEXT if r is not None else theme.TEXT_DIM).move_to(box.get_center())

    def cell(self, lane: int, field: str):
        return self.cells[lane * 3 + self.FIELDS.index(field)]

    def text(self, lane: int, field: str):
        return self.texts[lane * 3 + self.FIELDS.index(field)]

    def fields_group(self) -> VGroup:
        return VGroup(self.headers, self.cells, self.texts)

    # ---- animações ------------------------------------------------------------------------
    def set_fields(self, rows, run_time: float = 0.4):
        """Troca os campos (novo ciclo) e desfaz as marcas: anima só as células que mudam (M9)."""
        anims = []
        for i, (_, rd, rs1, rs2) in enumerate(rows):
            for f, r in zip(self.FIELDS, (rd, rs1, rs2)):
                k = i * 3 + self.FIELDS.index(f)
                box = self.cells[k]
                if self.values[k] != reg_text(r) or k in self.marked:
                    anims.append(CrossFade(self.texts[k], self._value(r, box), run_time=run_time))
                if k in self.marked:
                    anims.append(box.animate(run_time=run_time).set_stroke(theme.GRID, width=theme.stroke(2))
                                 .set_fill(theme.SURFACE, opacity=1))
                self.values[k] = reg_text(r)
        self.marked.clear()
        return AnimationGroup(*anims) if anims else None

    def mark(self, lane: int, field: str, color: str = theme.SIG_STALL, run_time: float = 0.3):
        """Campo envolvido numa dependência: contorno e texto na cor do sinal (M9)."""
        self.marked.add(lane * 3 + self.FIELDS.index(field))
        box = self.cell(lane, field)
        target = box.copy().set_stroke(color, width=theme.stroke(3)).set_fill(color, opacity=0.18)
        return AnimationGroup(box.animate(run_time=run_time).become(target),
                              self.text(lane, field).animate(run_time=run_time).set_color(color))

    def anchor(self, lane: int, field: str, side: str) -> np.ndarray:
        box = self.cell(lane, field)
        return {"top": box.get_top(), "bottom": box.get_bottom(), "right": box.get_right(),
                "left": box.get_left()}[side]


class CompareMatrix(VGroup):
    """Triângulo de comparações ``(j, l)``, ``j < l``: célula na linha da lane ``l``, coluna ``j``."""

    def __init__(self, col_x: tuple[float, float, float] = (-1.25, -0.75, -0.25), cell: float = 0.42,
                 footer: str | None = None):
        super().__init__()
        self.col_x = col_x
        self.headers = VGroup(*[styled(f"L{j}", "mono_small", theme.TEXT_DIM).move_to(_p(x, HEADER_Y))
                                for j, x in enumerate(col_x)])
        self.boxes: dict[tuple[int, int], Rectangle] = {}
        self.signs: dict[tuple[int, int], object] = {}
        grid = VGroup()
        for lane in range(1, theme.LANES):
            for j in range(lane):
                b = Rectangle(width=cell, height=cell, stroke_color=theme.GRID, stroke_width=theme.stroke(2),
                              fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(col_x[j], ROW_Y[lane]))
                self.boxes[(j, lane)] = b
                grid.add(b)
        self.grid = grid
        self.signs_group = VGroup()
        self.footer = styled(footer, "mono_small", theme.TEXT_DIM).move_to(_p(col_x[1], FOOTER_Y)) if footer else None
        self.add(self.headers, self.grid, self.signs_group)
        if self.footer is not None:
            self.add(self.footer)

    def evaluate(self, result: dict[tuple[int, int], bool], run_time: float = 0.6, lag: float = 0.08):
        """Cada comparação acende (``SIG_STALL`` + "=" se a lane lê o que a mais antiga escreve; senão "≠" apagado)."""
        anims = []
        for key in sorted(self.boxes, key=lambda k: (k[1], k[0])):
            hit = result[key]
            box = self.boxes[key]
            sign = styled("=" if hit else "≠", "mono_small", theme.SIG_STALL if hit else theme.TEXT_DIM)
            sign.move_to(box.get_center())
            self.signs[key] = sign
            self.signs_group.add(sign)
            target = box.copy()
            if hit:
                target.set_stroke(theme.SIG_STALL, width=theme.stroke(3)).set_fill(theme.SIG_STALL, opacity=0.2)
            anims.append(AnimationGroup(box.animate(run_time=run_time).become(target), FadeIn(sign, run_time=run_time)))
        return AnimationGroup(*anims, lag_ratio=lag)


class MaskColumn(VGroup):
    """Máscara de 4 bits em coluna (bit da lane *i* na altura da lane *i*) + forma escrita do RTL no rodapé."""

    def __init__(self, name: str, bits: list[bool], x: float, on_color: str = theme.SIG_OK, cell: float = 0.42,
                 header_style: str = "mono_small", show_word: bool = True):
        super().__init__()
        self.col_x, self.on_color, self.show_word = x, on_color, show_word
        self.bits = [bool(b) for b in bits]
        self.header = styled(name, header_style, theme.TEXT_DIM).move_to(_p(x, HEADER_Y))
        self.boxes, self.digits = VGroup(), VGroup()
        for i, y in enumerate(ROW_Y):
            b = Rectangle(width=cell, height=cell, stroke_width=theme.stroke(2)).move_to(_p(x, y))
            self.boxes.add(b)
            self.digits.add(styled("0", "value").move_to(b.get_center()))
        self.word = self._word(self.bits)
        self._paint(self.bits)
        self.add(self.header, self.boxes, self.digits)
        if show_word:
            self.add(self.word)

    def _word(self, bits) -> object:
        return styled("".join("1" if b else "0" for b in reversed(bits)), "value").move_to(_p(self.col_x, FOOTER_Y))

    def _style(self, box, on: bool, color: str | None = None):
        if on:
            c = color or self.on_color
            box.set_stroke(c, opacity=1).set_fill(c, opacity=0.35)
        else:
            box.set_stroke(theme.GRID, opacity=1).set_fill(theme.SURFACE, opacity=1)

    def _paint(self, bits):
        for i in range(theme.LANES):
            self._style(self.boxes[i], bits[i])
            self.digits[i].become(styled("1" if bits[i] else "0", "value").move_to(self.boxes[i].get_center()))

    def set_bits(self, bits: list[bool], run_time: float = 0.4):
        """Só os bits que mudam são animados (M9); o rodapé troca junto."""
        anims = []
        for i in range(theme.LANES):
            if bool(bits[i]) == self.bits[i]:
                continue
            box_t = self.boxes[i].copy()
            self._style(box_t, bool(bits[i]))
            anims += [self.boxes[i].animate(run_time=run_time).become(box_t),
                      CrossFade(self.digits[i], styled("1" if bits[i] else "0", "value")
                                .move_to(self.boxes[i].get_center()), run_time=run_time)]
        self.bits = [bool(b) for b in bits]
        if self.show_word:
            anims.append(CrossFade(self.word, self._word(self.bits), run_time=run_time))
        return AnimationGroup(*anims) if anims else None

    def cell_point(self, lane: int, side: str = "center") -> np.ndarray:
        b = self.boxes[lane]
        return {"center": b.get_center(), "top": b.get_top(), "bottom": b.get_bottom(), "left": b.get_left(),
                "right": b.get_right()}[side]


class PrefixChain(VGroup):
    """Elos verticais ``consumed[i-1] → consumed[i]`` entre as células de uma ``MaskColumn``."""

    def __init__(self, column: MaskColumn):
        super().__init__()
        self.column = column
        self.links = VGroup()
        for i in range(1, theme.LANES):
            a, b = column.cell_point(i - 1, "bottom"), column.cell_point(i, "top")
            self.links.add(Line(a, b, stroke_color=theme.GRID, stroke_width=theme.stroke(4)))
        self.add(self.links)

    def run(self, ready: list[bool], consumed: list[bool], step: float = 0.45):
        """Acende a cadeia de cima para baixo e para no primeiro elo que falha.

        Devolve ``(animação, cadeado)``: o cadeado fica na célula da primeira lane não pronta."""
        col = self.column
        seq, lock = [], None
        for i in range(theme.LANES):
            if consumed[i]:
                box_t = col.boxes[i].copy()
                col._style(box_t, True)
                seq.append(AnimationGroup(col.boxes[i].animate(run_time=step).become(box_t),
                                          CrossFade(col.digits[i], styled("1", "value").move_to(col.boxes[i].get_center()),
                                                    run_time=step)))
                col.bits[i] = True
                if i + 1 < theme.LANES:
                    seq.append(self.links[i].animate(run_time=step * 0.6).set_stroke(theme.SIG_OK))
                continue
            # primeira lane que não sai: elo de entrada vermelho e cadeado; os seguintes ficam apagados
            lock = lock_icon(0.3).move_to(col.cell_point(i) + np.array([0.42, 0, 0]))
            seq.append(AnimationGroup(FadeIn(lock, scale=0.9, run_time=step),
                                      *([self.links[i - 1].animate(run_time=step).set_stroke(theme.SIG_STALL)]
                                        if i > 0 else [])))
            break
        return Succession(*seq), lock


class BinaryFields(VGroup):
    """Palavra de 32 bits separada nos campos (nomes acima, bits no meio, significado abaixo)."""

    def __init__(self, fields, meanings: dict[str, str], left: float, y: float, gap: float = 0.16,
                 reg_fields: tuple[str, ...] = ("rs2", "rs1", "rd")):
        super().__init__()
        self.names, self.bitrows, self.meanings, self.frames = VGroup(), VGroup(), VGroup(), VGroup()
        x = left
        for f in fields:
            t = styled(f.bits, "value", theme.TEXT if f.name in reg_fields else theme.TEXT_DIM)
            t.move_to(_p(x + t.width / 2, y))
            fr = Rectangle(width=t.width + 0.1, height=0.42, stroke_color=theme.GRID, stroke_width=theme.stroke(2),
                           fill_opacity=0).move_to(t.get_center())
            nm = styled(f.name, "mono_small", theme.TEXT_DIM).move_to(_p(t.get_center()[0], y + 0.38))
            self.bitrows.add(t)
            self.frames.add(fr)
            self.names.add(nm)
            m = meanings.get(f.name)
            if m:
                mm = styled(m, "mono_small", theme.BRAND_CYAN if f.name in reg_fields else theme.TEXT)
                mm.move_to(_p(t.get_center()[0], y - 0.38))
                self.meanings.add(mm)
            x = fr.get_right()[0] + gap
        self.add(self.frames, self.bitrows, self.names, self.meanings)


class RegisterReadPorts(VGroup):
    """Banco x0…x(n−1) em coluna e as leituras ``(x, y) → registrador`` da janela (8 setas finas)."""

    def __init__(self, x: float, top: float, regs: int = 8, cell_w: float = 0.8, cell_h: float = 0.3,
                 gap: float = 0.04, title: str = "", more: str = "⋮"):
        super().__init__()
        self.bank_x = x
        self.cells, self.names = VGroup(), VGroup()
        self.row_y = {}
        for r in range(regs):
            cy = top - cell_h / 2 - r * (cell_h + gap)
            self.row_y[r] = cy
            box = Rectangle(width=cell_w, height=cell_h, stroke_color=theme.GRID, stroke_width=theme.stroke(2),
                            fill_color=theme.SURFACE, fill_opacity=1).move_to(_p(x, cy))
            self.cells.add(box)
            self.names.add(styled(f"x{r}", "mono_small", theme.TEXT).move_to(box.get_center()))
        self.more = styled(more, "mono_small", theme.TEXT_DIM).next_to(self.cells, np.array([0, -1, 0]), buff=0.06)
        self.title = styled(title, "label").move_to(_p(x, top + 0.3)) if title else VGroup()
        self.add(self.title, self.cells, self.names, self.more)
        self.reads = VGroup()

    def port(self, r: int) -> np.ndarray:
        return self.cells[r].get_left()

    def read_arrows(self, sources: list[tuple[np.ndarray, int]], run_time: float = 0.8):
        """Uma seta fina (2 px ``TEXT_DIM``) por leitura, todas desenhadas juntas."""
        arrows = []
        for src, r in sources:
            ln = Line(src, self.port(r) + np.array([-0.04, 0, 0]), stroke_color=theme.TEXT_DIM,
                      stroke_width=theme.stroke(2))
            ln.add_tip(tip_length=0.1, tip_width=0.1)
            arrows.append(ln)
            self.reads.add(ln)
        return AnimationGroup(*[Create(a, run_time=run_time) for a in arrows]), arrows

    def return_pulses(self, arrows, run_time: float = 0.7):
        """Os 8 dados voltam juntos (pontos sem valor numérico: o valor real pode vir do forwarding, EP05)."""
        anims = []
        for ln in arrows:
            dot = Dot(radius=0.05, color=theme.SIG_DATA).move_to(ln.get_end())
            path = Line(ln.get_end(), ln.get_start())
            anims.append(Succession(FadeIn(dot, run_time=0.01), MoveAlongPath(dot, path, run_time=run_time),
                                    dot.animate(run_time=0.15).set_opacity(0)))
        return AnimationGroup(*anims)

    def highlight(self, r: int, color: str = theme.BRAND_CYAN, run_time: float = 0.4):
        box = self.cells[r]
        return box.animate(run_time=run_time).set_stroke(color, width=theme.stroke(3))


