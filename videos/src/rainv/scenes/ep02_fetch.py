"""EP02 — Fetch: buscar 4 e prever o caminho.

Roteiro: docs/videos/episodes/02-fetch.md (aprovado; G3 em docs/AUDIT_G3_EP02.md)
Especificação visual: docs/videos/episodes/02-fetch-visual.md
Dados: videos/data/t1_frontend.json (T1 + front-end, RTL 2d61cd6)

Cada ``scene_NN_*`` segue a linha do tempo absoluta da especificação
(``self.tl.at(t)``). Textos: só de ``CAPTIONS``/``LABELS`` (cópia literal do
roteiro; ``tests/test_ep02.py`` confere). Valores técnicos (PCs, ciclos,
máscaras, ponteiros, estados, alvos): só de ``FrontEndTrace`` — nenhum
literal na classe da cena. Valores registrados (PC, fila, contador, BTB) só
mudam nos tiques (visual-style §7, M7).
"""

from __future__ import annotations

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, AnimationGroup, Create, CurvedArrow, FadeIn, FadeOut, Line,
                   RoundedRectangle, Scene, Succession, VGroup, Wait, there_and_back, CubicBezier, Triangle, PI)

from rainv import theme
from rainv.components.anim import Dim, later
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator
from rainv.components.fetch import FetchSlots, PCRegister, ROMView, hex_pc
from rainv.components.icons import check_icon, cross_icon, lock_icon
from rainv.components.instruction import InstrToken
from rainv.components.pipeline import PipelineMiniMap
from rainv.components.predictor import BTBTable, CounterFSM, btb_index, next_state
from rainv.components.queue import EntryData, QueueBuffer
from rainv.components.registers import BitMask
from rainv.components.verilog import VerilogPanel
from rainv.utils.frontend import FrontEndTrace, bp_index
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import styled
from rainv.utils.timing import Timeline

EPISODE = "02"

# Texto na tela — cópia literal do roteiro (chave = cena + letra).
CAPTIONS = {
    "01b": "EP 02 · Fetch: buscar 4 e prever o caminho",
    "02a": "A cada ciclo, o PC seleciona 4 instruções consecutivas.",
    "02b": "Sem desvio previsto: próximo PC = PC + 16.",
    "03a": "Cada entrada guarda a instrução, PC e previsão feita no Fetch.",
    "03b": "Ciclo 3: só 1 vaga. Um grupo precisa de 4 — Fetch espera.",
    "04a": "Depois de 0x30, buscar 0x34 ou voltar para 0x2C?",
    "04b": "O desvio só é resolvido em Execute. O Fetch precisa adivinhar antes.",
    "05a": "BTB: este PC é um desvio? Para onde ele vai?",
    "05b": "Contador de 2 bits: ele costuma ser tomado?",
    "05c": "Previsto tomado = acerto no BTB E (contador ≥ 10 ou salto incondicional).",
    "06a": "O grupo é cortado no primeiro desvio previsto tomado.",
    "06b": "O PC salta direto para o alvo: 0x2C.",
    "06c": "Ciclo 12: a próxima volta já está na fila — sem bolha.",
    "07a": "Resolvido em Execute, treina o contador; se tomado, também o BTB.",
    "07b": "Quando a previsão erra, a CPU corrige o caminho (EP 04).",
    "08a": "PC + 16 · fila de 8 · prever o caminho",
    "08b": "Próximo: Decode e Issue — quem pode ir agora?",
}
# Rótulos (linhas "Rótulos:" do roteiro).
LABELS = {
    "plus16": "+16", "instr": "instrução", "pc": "PC", "pred": "previsão",
    "taken": "tomado", "not_taken": "não tomado", "question": "?",
    "fetch": "Fetch", "queue": "Fila", "issue": "Decode/Issue", "exec": "Execute",
    "cyc_n": "ciclo n", "cyc_n1": "n + 1", "cyc_n2": "n + 2", "ge2": "≥ 2 ciclos",
    "btb": "BTB", "btb_entries": "16 entradas", "btb_index": "índice = PC[5:2]", "btb_tag": "tag = PC[31:6]",
    "hit": "acerto", "state_after": "estado após o ciclo 9",
    "fsm": "Contador de 2 bits", "fsm_count": "64 contadores", "fsm_index": "índice = PC[7:2]",
    "fsm_marker": "contador 12", "predicts": "prevê tomado",
    "dropped": "não entram", "push": "push", "lanes": "L3…L0", "window": "Janela",
    "card_title": "fim do ciclo {n}", "real_t": "real: tomado", "real_nt": "real: não tomado",
    "pred_t": "previsto: tomado", "pred_nt": "previsto: não tomado",
}

# Geometria específica do EP02 (02-fetch-visual.md); o resto vem dos componentes.
PANEL_LEFT_WIDE, PANEL_LEFT_QUEUE = -3.35, -0.75
PANEL_TOP = {2: -0.2, 3: -1.35, 5: -1.3, 6: -0.7}
PLUS16_X = -4.45
QUESTION_X, ARROW_LABEL_X = -2.6, -2.35
MINI_PIPE_X0, MINI_PIPE_Y, MINI_PIPE_GAP = -0.15, 1.6, 0.3
MINI_PIPE_BOXES = (("fetch", 1.5, 0.7), ("queue", 0.9, 0.45), ("issue", 1.9, 0.7), ("exec", 1.5, 0.7))
BTB_FOOT_Y, BTB_STATE_Y = -0.55, -0.9
DROPPED_Y = -0.5
CARD_X, CARD_Y, CARD_W, CARD_H = (-4.2, 0.0, 4.2), -1.8, 3.9, 1.6
MINIMAP_OUTRO_SCALE, MINIMAP_OUTRO_Y = 2.4, -0.3
FSM5_CENTER_X, FSM5_SPACING = 3.75, 1.35  # cena 5: deixa espaço para "acerto" ao lado do BTB
MASK_CELLS_CENTER = (-1.95, 0.12)


def P(x, y):
    return np.array([x, y, 0.0])


def side_arrow(start, end, color, bulge: float = 0.75) -> VGroup:
    """Seta em laço pela direita, de ``start`` a ``end`` (linhas vizinhas da ROM):
    curva cúbica que sai e volta na horizontal, ponta apontando para a ROM."""
    curve = CubicBezier(start, start + RIGHT * bulge, end + RIGHT * bulge, end + RIGHT * 0.1)
    curve.set_stroke(color, theme.stroke(4))
    tip = Triangle(fill_color=color, fill_opacity=1, stroke_width=0).scale(0.08).rotate(PI / 2)
    tip.move_to(end + RIGHT * 0.06)  # Triangle aponta para cima; girado 90° aponta para a esquerda
    return VGroup(curve, tip)


class Ep02Fetch(Scene):
    def construct(self):
        self.fe = FrontEndTrace()
        self._derive()
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        steps = [self.scene_01_abertura, self.scene_02_pc_rom, self.scene_03_fila, self.scene_04_desvios,
                 self.scene_05_btb_contador, self.scene_06_previsao, self.scene_07_treino,
                 self.scene_08_encerramento]
        for n, step in enumerate(steps, start=1):
            with self.tl.scene_block(n):
                step()
        self.tl.save()

    # ------------------------------------------------------------------ dados
    def _derive(self):
        """Ciclos e PCs de cada cena, a partir do traço (02-fetch.md, seção H)."""
        fe = self.fe
        cycles = [r["cycle"] for r in fe.doc["cycles"]]
        self.stall_cycle = next(c for c in cycles if not fe.fetch_enable(c))  # 1º ciclo sem vagas
        self.seq_cycles = list(range(cycles[0], self.stall_cycle))  # busca sequencial antes do stall
        self.pred_cycles = [c for c in cycles if fe.fetch_enable(c) and any(s.taken for s in fe.slots(c))][:3]
        taken = next(s for s in fe.slots(self.pred_cycles[0]) if s.taken)
        self.branch_pc, self.branch_target = taken.pc, taken.btb_target
        self.events = fe.train_events(self.branch_pc)  # treinos observados do desvio (fim dos ciclos 9, 13, 14)
        shown = [c for c in [*self.seq_cycles, self.stall_cycle, *self.pred_cycles]]
        last = max(s.pc for c in shown for s in fe.slots(c))
        self.rom_pcs = [pc for pc in sorted(fe.rom) if pc <= last]

    def entry_data(self, c_after: int, cell: int) -> EntryData:
        e = next(x for x in self.fe.entries(c_after) if x.cell == cell)
        return EntryData(self.fe.mnemonic(e.pc), e.pc, e.predicted_taken, e.predicted_target)

    # ------------------------------------------------------------------ util
    def fade_all_except(self, *keep, run_time: float = 0.6):
        self.remove(*keep)
        self.add(*keep)
        # Um FadeOut por objeto: se outro FadeOut do mesmo play (ex.: legendas)
        # remover um membro de um Group comum, o Manim desmembra o Group e
        # devolveria tudo à cena.
        return AnimationGroup(*[FadeOut(m, run_time=run_time) for m in self.mobjects if m not in keep])

    def build_fetch_view(self, c: int, panel: VerilogPanel | None = None):
        self.pc = PCRegister(self.fe.fetch_pc(c))
        self.rom = ROMView([(pc, self.fe.asm(pc)) for pc in self.rom_pcs])
        self.fetch = FetchSlots(label=LABELS["fetch"])
        self.window = self.rom.window_rect(self.fe.fetch_pc(c))
        return VGroup(self.pc, self.rom, self.fetch, self.window)

    def slot_tokens(self, c: int) -> list[InstrToken]:
        fe = self.fe
        toks = []
        for s in fe.slots(c):
            if s.valid:
                tok = self.fetch.token(s.lane, f"{hex_pc(s.pc)} {fe.mnemonic(s.pc)}", uid=f"{s.pc:x}@{c}")
                tok.lane = s.lane
                toks.append(tok)
        return toks

    def fetch_advance(self, c: int, tokens, queue: QueueBuffer | None, run_time: float = 0.7):
        """Tique que encerra o ciclo ``c`` (M7): busca → fila, PC, janela e relógio."""
        fe = self.fe
        anims = [self.clock.tick()]
        nxt = fe.fetch_pc(c + 1)
        if nxt != self.pc.value:
            anims.append(self.pc.set_value(nxt))
        anims.append(self.rom.move_window(self.window, nxt))
        slots = {s.lane: s for s in fe.slots(c)}
        pushes, leaving = [], []
        for tok in tokens:
            (pushes if slots[tok.lane].pushed else leaving).append((tok.lane, tok))
        if queue is not None:
            push_n, pop_n = fe.push_pop(c)
            if push_n != len(pushes):
                raise ValueError(f"ciclo {c}: {len(pushes)} tokens empurrados × push_amount {push_n}")
            head, tail = fe.pointers(c + 1)
            cells = [(queue.tail + i) % queue.n_cells for i in range(push_n)]
            anims.append(queue.tick(pop_n, [(tok, self.entry_data(c + 1, cell)) for (_, tok), cell in zip(pushes, cells)],
                                    head, tail, fe.occupancy(c + 1), run_time=run_time))
        else:
            leaving += pushes
        anims += [FadeOut(tok, shift=RIGHT * 0.6, run_time=0.5) for _, tok in leaving]
        return AnimationGroup(*anims)

    def mark_prediction(self, c: int, tokens, run_time: float = 0.5, animate: bool = True):
        """Consulta do ciclo ``c``: slot previsto tomado em ``SIG_BRANCH``; slots cortados em ``SIG_KILL`` + ✕.

        ``animate=False`` aplica o estilo direto (tokens que ainda vão aparecer, já consultados)."""
        slots = {s.lane: s for s in self.fe.slots(c)}
        taken, dropped = [], []
        for tok in tokens:
            s = slots[tok.lane]
            if s.taken:
                target = tok.box.copy().set_stroke(theme.SIG_BRANCH, width=theme.stroke(3)).set_fill(theme.SIG_BRANCH,
                                                                                                    opacity=0.3)
                if animate:
                    taken.append(tok.box.animate(run_time=run_time).become(target))
                else:
                    tok.box.become(target)
            if not s.kept:
                # texto encosta à esquerda para o ✕ não cobrir o mnemônico
                icon = cross_icon(0.2).move_to(tok.box.get_right() + LEFT * 0.18)
                box_t = tok.box.copy().set_stroke(theme.SIG_KILL).set_fill(theme.SIG_KILL, opacity=0.15)
                lbl_t = tok.label.copy().set_color(theme.TEXT_DIM)
                lbl_t.align_to(tok.box.get_left() + RIGHT * 0.1, LEFT)
                if animate:
                    dropped.append(AnimationGroup(tok.box.animate(run_time=run_time).become(box_t),
                                                  tok.label.animate(run_time=run_time).become(lbl_t),
                                                  FadeIn(icon, run_time=run_time)))
                else:
                    tok.box.become(box_t)
                    tok.label.become(lbl_t)
                tok.add(icon)
        return taken, dropped

    # ------------------------------------------------------------------ Cena 1
    def scene_01_abertura(self):
        # Roteiro: episodes/02-fetch.md, Cena 1 (00:00–00:04)
        tl = self.tl
        logo = RainVLogo()
        title = SeriesTitle(CAPTIONS["01b"])
        falls, build = intro_animations(logo)
        self.minimap = PipelineMiniMap(lit=("fetch",))
        tl.play(*[later(t, a) for t, a in falls], *[later(0.85, a) for a in build],
                later(0.3, FadeIn(title, run_time=0.4)))
        # o mini-mapa só entra quando o logotipo sai: na abertura, nada solto em R-TOP
        tl.at(3.7)
        tl.play(FadeOut(logo, title, run_time=0.3), FadeIn(self.minimap, run_time=0.3))

    # ------------------------------------------------------------------ Cena 2
    def scene_02_pc_rom(self):
        # Roteiro: episodes/02-fetch.md, Cena 2 (00:04–00:16)
        tl, fe = self.tl, self.fe
        c0, c1, c2 = self.seq_cycles[:3]
        view = self.build_fetch_view(c0)
        self.clock = ClockIndicator(c0)
        panel = VerilogPanel("program_counter.v", 10, 14, anchor="else if (redirect)", highlight=[13],
                             left=PANEL_LEFT_WIDE, top=PANEL_TOP[2], highlight_color=theme.ST_FETCH)
        self.captions = CaptionBand()
        tl.play(FadeIn(self.pc, self.rom, self.fetch, self.clock, panel, run_time=0.6))
        tl.at(4.6)
        toks = self.slot_tokens(c0)
        tl.play(Create(self.window, run_time=0.5), self.fetch.appear(toks), self.captions.add_line(CAPTIONS["02a"]))
        plus = styled(LABELS["plus16"], "mono_small", theme.ST_FETCH).move_to(P(PLUS16_X, self.pc.box.get_center()[1]))
        for c, t_tick in ((c0, 7.0), (c1, 11.0)):
            tl.at(t_tick)
            new = self.slot_tokens(c + 1)
            tl.play(self.fetch_advance(c, toks, None),
                    Succession(FadeIn(plus, run_time=0.2), FadeOut(plus, run_time=0.4, rate_func=lambda a: a)),
                    later(0.4, self.fetch.appear(new)))
            toks = new
            if c == c0:
                tl.at(8.8)
                tl.play(panel.highlight([13]), self.captions.add_line(CAPTIONS["02b"]))
        del view, c2, fe
        tl.at(15.4)
        tl.play(self.captions.clear(0.6), FadeOut(panel, *toks, run_time=0.6))

    # ------------------------------------------------------------------ Cena 3
    def scene_03_fila(self):
        # Roteiro: episodes/02-fetch.md, Cena 3 (00:16–00:30)
        tl, fe = self.tl, self.fe
        cycles = [*self.seq_cycles, self.stall_cycle]
        c0 = cycles[0]
        head, tail = fe.pointers(c0)
        self.queue = q = QueueBuffer(head=head, tail=tail, occupancy=fe.occupancy(c0), label=LABELS["queue"],
                                     dest_label=LABELS["issue"])
        q.fill([(e.cell, EntryData(fe.mnemonic(e.pc), e.pc, e.predicted_taken, e.predicted_target))
                for e in fe.entries(c0)])
        panel = VerilogPanel("instruction_queue.v", 38, 38, anchor="assign can_push", left=PANEL_LEFT_QUEUE,
                             top=PANEL_TOP[3], highlight_color=theme.ST_QUEUE)
        tl.play(self.clock.jump_to(c0, run_time=0.5), self.pc.set_value(fe.fetch_pc(c0)),
                self.rom.move_window(self.window, fe.fetch_pc(c0)), FadeIn(q, panel, run_time=0.6))
        tl.at(16.6)
        toks = self.slot_tokens(c0)
        tl.play(self.fetch.appear(toks))
        times = {cycles[0]: 17.4, cycles[1]: 21.2, cycles[2]: 22.8}
        for c in cycles[:-1]:
            tl.at(times[c])
            new = self.slot_tokens(c + 1)
            tl.play(self.fetch_advance(c, toks, q), later(0.4, self.fetch.appear(new)))
            toks = new
            if c == cycles[0]:
                tl.at(19.0)
                last = q.occupied_cells()[-1]
                anatomy = q.anatomy(last, (LABELS["instr"], LABELS["pc"], LABELS["pred"]),
                                    label_x=q.cell_center((last + 1) % q.n_cells)[0] - q.cell_w / 2 + 0.12)
                tl.play(FadeIn(anatomy, run_time=0.5), self.captions.add_line(CAPTIONS["03a"]))
                tl.at(20.7)
                tl.play(FadeOut(anatomy, run_time=0.3))
        # ciclo de stall: can_push = 0
        c = cycles[-1]
        if fe.can_push(c) or fe.fetch_enable(c):
            raise ValueError(f"ciclo {c}: esperado stall do fetch")
        tl.at(24.4)
        lock = lock_icon().move_to(P(PLUS16_X, self.pc.box.get_center()[1]))
        tl.play(self.pc.set_border(theme.SIG_STALL), FadeIn(lock, scale=0.9, run_time=0.4),
                *[t.stall_shake() for t in toks], panel.highlight([38]), self.captions.add_line(CAPTIONS["03b"]))
        self.stall_lock = lock
        tl.at(29.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.rom, self.pc, self.minimap),
                self.pc.set_border(theme.ST_FETCH, run_time=0.6))

    # ------------------------------------------------------------------ Cena 4
    def scene_04_desvios(self):
        # Roteiro: episodes/02-fetch.md, Cena 4 (00:30–00:42)
        tl, rom = self.tl, self.rom
        br, tgt, fall = self.branch_pc, self.branch_target, self.branch_pc + 4
        others = [row for pc, row in rom.rows.items() if pc != br]
        tl.play(FadeOut(self.pc, run_time=0.6), *[Dim(r, 0.5, run_time=0.6) for r in others],
                rom.rows[br][1].animate(run_time=0.6).set_color(theme.SIG_BRANCH))
        tl.at(30.6)
        start = rom.row_anchor(br) + RIGHT * 0.08
        up = side_arrow(start, rom.row_anchor(tgt) + RIGHT * 0.08, theme.SIG_BRANCH)
        down = side_arrow(start, rom.row_anchor(fall) + RIGHT * 0.08, theme.TEXT_DIM)
        q = styled(LABELS["question"], "scene_title", theme.SIG_BRANCH).move_to(P(QUESTION_X, rom.row_y(br)))
        lt = styled(LABELS["taken"], "small", theme.SIG_BRANCH)
        lt.move_to(P(ARROW_LABEL_X + lt.width / 2, rom.row_y(tgt) + 0.18))
        lnt = styled(LABELS["not_taken"], "small", theme.TEXT_DIM)
        lnt.move_to(P(ARROW_LABEL_X + lnt.width / 2, rom.row_y(fall) - 0.18))
        tl.play(Create(up, run_time=0.8), Create(down, run_time=0.8), FadeIn(q, lt, lnt, run_time=0.6),
                self.captions.add_line(CAPTIONS["04a"]))
        tl.at(32.1)
        tl.play(Succession(*[q.animate(rate_func=there_and_back, run_time=0.8).scale(1.15) for _ in range(2)]))
        # mini-pipeline: a regra estrutural "≥ 2 ciclos"
        tl.at(33.9)
        boxes, x = {}, MINI_PIPE_X0
        for stage, w, h in MINI_PIPE_BOXES:
            col = theme.STAGE_COLORS[stage]
            b = RoundedRectangle(width=w, height=h, corner_radius=0.08, stroke_color=col, stroke_width=theme.stroke(3),
                                 fill_color=col, fill_opacity=theme.TOKEN_FILL_OPACITY).move_to(P(x + w / 2, MINI_PIPE_Y))
            boxes[stage] = VGroup(b, styled(LABELS[stage], "small").move_to(b.get_center()))
            x += w + MINI_PIPE_GAP
        cyc = {s: styled(LABELS[k], "small", theme.TEXT_DIM).move_to(boxes[s].get_bottom() + DOWN * 0.25)
               for s, k in (("fetch", "cyc_n"), ("issue", "cyc_n1"), ("exec", "cyc_n2"))}
        tok = InstrToken(self.fe.mnemonic(br), mode="slot", stage=None).scale_to_fit_width(1.0)
        tok.box.set_stroke(theme.SIG_BRANCH).set_fill(theme.SIG_BRANCH, opacity=0.3)
        tok.move_to(boxes["fetch"].get_top() + UP * 0.32)
        tl.play(FadeIn(*boxes.values(), cyc["fetch"], tok, run_time=0.6))
        tl.at(35.4)
        hop = lambda s: tok.animate(run_time=0.7).move_to(boxes[s].get_top() + UP * 0.32)  # noqa: E731
        tl.play(Succession(AnimationGroup(hop("issue"), FadeIn(cyc["issue"], run_time=0.7)), Wait(run_time=0.1),
                           AnimationGroup(hop("exec"), FadeIn(cyc["exec"], run_time=0.7))), duration=1.5)
        tl.at(36.9)
        y = cyc["fetch"].get_bottom()[1] - 0.15
        x0, x1 = boxes["fetch"].get_center()[0], boxes["exec"].get_center()[0]
        brace = VGroup(Line(P(x0, y), P(x1, y)), Line(P(x0, y), P(x0, y + 0.1)), Line(P(x1, y), P(x1, y + 0.1)))
        brace.set_stroke(theme.TEXT_DIM, theme.stroke(2))
        ge = styled(LABELS["ge2"], "small").move_to(P((x0 + x1) / 2, y - 0.22))
        tl.play(Create(brace, run_time=0.4), FadeIn(ge, run_time=0.4), self.captions.add_line(CAPTIONS["04b"]))
        tl.at(41.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    # ------------------------------------------------------------------ Cena 5
    def scene_05_btb_contador(self):
        # Roteiro: episodes/02-fetch.md, Cena 5 (00:42–00:58)
        tl, fe = self.tl, self.fe
        c = self.pred_cycles[0]  # estado durante o ciclo 10 = depois do treino do fim do ciclo 9
        slots = fe.slots(c)
        rows = [fe.btb_row(c, i) for i in sorted({btb_index(s.pc) for s in slots})]
        btb = BTBTable(rows, [s.pc for s in slots], title=f"{LABELS['btb']} · {LABELS['btb_entries']}")
        foot = styled(f"{LABELS['btb_index']} · {LABELS['btb_tag']}", "mono_small", theme.TEXT_DIM)
        foot.move_to(P(-6.61 + foot.width / 2, BTB_FOOT_Y))
        state_lbl = styled(LABELS["state_after"], "small", theme.TEXT_DIM)
        state_lbl.move_to(P(-6.61 + state_lbl.width / 2, BTB_STATE_Y))
        tl.play(FadeIn(btb, foot, state_lbl, run_time=0.6))
        tl.at(42.8)
        tl.play(AnimationGroup(*[FadeIn(lbl, run_time=0.3) for lbl in btb.pc_labels], lag_ratio=0.33),
                self.captions.add_line(CAPTIONS["05a"]))
        tl.at(44.3)
        icons, hit_rows = [], []
        for s, row in zip(slots, [fe.btb_row(c, btb_index(s.pc)) for s in slots]):
            hit, icon = btb.lookup(s.pc, row)
            if hit != s.btb_hit:
                raise ValueError(f"ciclo {c}: consulta de 0x{s.pc:X} diverge do traço")
            icons.append(icon)
            if hit:
                hit_rows.append(row["index"])
        hit_lbl = styled(LABELS["hit"], "small", theme.SIG_OK).next_to(icons[[s.btb_hit for s in slots].index(True)],
                                                                      RIGHT, buff=0.08)
        tl.play(*[Create(a, run_time=0.5) for a in btb.arrows],
                later(0.5, AnimationGroup(*[btb.select(i) for i in hit_rows], *[FadeIn(ic, run_time=0.4) for ic in icons],
                                          FadeIn(hit_lbl, run_time=0.4))))
        tl.at(46.8)
        tl.play(*[btb.pulse_fields(i) for i in hit_rows])
        tl.at(49.6)
        btb_all = VGroup(btb, *icons, hit_lbl)
        tl.play(Dim(btb_all, 0.6, run_time=0.4))
        # contador de 2 bits do desvio, antes do treino do fim do ciclo 9
        tl.at(50.0)
        ev = self.events[0]
        self.fsm_state0 = ev.counter_before
        fsm = CounterFSM(center_x=FSM5_CENTER_X, spacing=FSM5_SPACING, state=ev.counter_before, title=LABELS["fsm"],
                         subtitle=f"{LABELS['fsm_count']} · {LABELS['fsm_index']}",
                         marker_label=LABELS["fsm_marker"],
                         labels=(LABELS["taken"], LABELS["not_taken"], LABELS["predicts"]))
        if LABELS["fsm_marker"] != f"contador {bp_index(self.branch_pc)}":
            raise ValueError("rótulo do contador diverge do índice PC[7:2] do desvio")
        tl.play(FadeIn(fsm, run_time=0.6), self.captions.clear(0.4), later(0.2, self.captions.add_line(CAPTIONS["05b"])))
        tl.at(51.5)
        tl.play(self._train(fsm, ev))
        tl.at(53.0)
        panel = VerilogPanel("branch_control.v", 133, 134, anchor="assign slot_taken[g]", highlight=[133, 134],
                             left=0, top=PANEL_TOP[5], highlight_color=theme.SIG_BRANCH)
        panel.move_to(P(0, panel.get_center()[1]))
        tl.play(fsm.predict(), Dim(btb_all, 1.0, run_time=0.4),
                *[btb.pulse_fields(i, fields=(0, 1, 2, 3, 4)) for i in hit_rows], FadeIn(panel, run_time=0.6),
                self.captions.add_line(CAPTIONS["05c"]))
        tl.at(57.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    def _train(self, fsm: CounterFSM, ev):
        """Treino observado no fim do ciclo ``ev.cycle`` — confere ``saturate`` contra o traço."""
        if fsm.state != ev.counter_before or next_state(ev.counter_before, ev.taken) != ev.counter_after:
            raise ValueError(f"ciclo {ev.cycle}: contador {ev.counter_before}->{ev.counter_after} incoerente")
        return fsm.train(ev.taken)

    # ------------------------------------------------------------------ Cena 6
    def scene_06_previsao(self):
        # Roteiro: episodes/02-fetch.md, Cena 6 (00:58–01:14)
        tl, fe = self.tl, self.fe
        cs = self.pred_cycles
        c0 = cs[0]
        self.build_fetch_view(c0)
        self.clock = ClockIndicator(c0)
        head, tail = fe.pointers(c0)
        q = QueueBuffer(head=head, tail=tail, occupancy=fe.occupancy(c0), label=LABELS["queue"],
                        dest_label=LABELS["issue"])
        q.fill([(e.cell, EntryData(fe.mnemonic(e.pc), e.pc, e.predicted_taken, e.predicted_target))
                for e in fe.entries(c0)])
        panel = VerilogPanel("branch_control.v", 193, 196, anchor="assign pc_load", highlight=[193, 196],
                             left=PANEL_LEFT_WIDE, top=PANEL_TOP[6], highlight_color=theme.SIG_BRANCH)
        toks = self.slot_tokens(c0)
        tl.play(FadeIn(self.pc, self.rom, self.window, self.fetch, self.clock, q, panel, run_time=0.6),
                later(0.2, self.fetch.appear(toks)))
        tl.at(59.0)
        taken, dropped = self.mark_prediction(c0, toks)
        tl.play(*taken)
        tl.at(60.6)
        mask = BitMask(LABELS["push"], fe.rec(c0)["x_fetch"]["push"], legend=LABELS["lanes"], cell=0.36)
        mask.name_label.next_to(mask.cells, LEFT, buff=0.15)
        mask.shift(P(*MASK_CELLS_CENTER) - mask.cells.get_center())
        drop_lbl = styled(LABELS["dropped"], "small", theme.TEXT_DIM)
        zeros = [mask.cells[col] for col in range(4) if not mask.bits[3 - col]]
        drop_lbl.move_to(P(VGroup(*zeros).get_center()[0], DROPPED_Y))
        tl.play(*dropped, FadeIn(mask, drop_lbl, run_time=0.6), self.captions.add_line(CAPTIONS["06a"]))
        tl.at(62.4)
        load, value = fe.pc_load(c0)
        if not load:
            raise ValueError(f"ciclo {c0}: esperado pc_load")
        src = next(t for t in toks if fe.slots(c0)[t.lane].taken)
        # M9: o alvo previsto viaja como etiqueta do slot tomado até o PC (pc_load_value)
        val = VGroup(RoundedRectangle(width=0.8, height=0.3, corner_radius=0.06, stroke_color=theme.SIG_BRANCH,
                                      stroke_width=theme.stroke(2), fill_color=theme.SURFACE_2, fill_opacity=1),
                     styled(hex_pc(value), "mono_small", theme.SIG_BRANCH))
        val[1].move_to(val[0].get_center())
        val.move_to(src.box.get_center())
        dest = P(PLUS16_X, self.pc.box.get_center()[1])
        tl.play(panel.highlight([193, 196]), FadeIn(val, run_time=0.2),
                later(0.2, val.animate(run_time=0.6, path_arc=-0.6).move_to(dest)),
                self.captions.add_line(CAPTIONS["06b"]))
        arrow = val
        times = {cs[0]: 64.0, cs[1]: 67.0}
        for c in cs[:-1]:
            tl.at(times[c])
            new = self.slot_tokens(c + 1)
            self.mark_prediction(c + 1, new, animate=False)
            extra = [FadeOut(arrow, run_time=0.3)] if c == cs[0] else []
            tl.play(self.fetch_advance(c, toks, q), self.pc.flash(theme.SIG_BRANCH), *extra,
                    later(0.4, self.fetch.appear(new)))
            toks = new
        tl.at(68.5)
        win = q.window_outline()
        win_lbl = styled(LABELS["window"], "small", theme.ST_QUEUE).move_to(P(win.get_center()[0], q.frame.get_top()[1] + 0.25))
        if [p for p in fe.window(cs[-1])] != [q.entries[cell].data.pc if cell in q.entries else None
                                               for cell in [(q.head + i) % q.n_cells for i in range(4)]]:
            raise ValueError(f"ciclo {cs[-1]}: janela desenhada diverge de window.pc do traço")
        tl.play(Create(win, run_time=0.5), FadeIn(win_lbl, run_time=0.5), self.captions.add_line(CAPTIONS["06c"]))
        tl.at(73.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    # ------------------------------------------------------------------ Cena 7
    def scene_07_treino(self):
        # Roteiro: episodes/02-fetch.md, Cena 7 (01:14–01:25)
        tl = self.tl
        evs = self.events
        fsm = CounterFSM(center_x=0, state=evs[0].counter_before, title=LABELS["fsm"],
                         subtitle=f"{LABELS['fsm_count']} · {LABELS['fsm_index']}", marker_label=LABELS["fsm_marker"],
                         labels=(LABELS["taken"], LABELS["not_taken"], LABELS["predicts"]))
        tl.play(FadeIn(fsm, run_time=0.6))
        times = (74.6, 77.4, 80.2)
        captions = {0: "07a", 2: "07b"}
        for i, (ev, t) in enumerate(zip(evs, times)):
            tl.at(t)
            card = self._card(ev, CARD_X[i])
            anims = [FadeIn(card, shift=UP * 0.1, run_time=0.6), self._train(fsm, ev)]
            if i in captions:
                anims.append(self.captions.add_line(CAPTIONS[captions[i]]))
            tl.play(*anims)
        tl.at(84.4)
        tl.play(self.captions.clear(0.6), self.fade_all_except(self.minimap))

    def _card(self, ev, x: float) -> VGroup:
        ok = ev.taken == ev.predicted_taken
        box = RoundedRectangle(width=CARD_W, height=CARD_H, corner_radius=0.1, stroke_color=theme.GRID,
                               stroke_width=theme.stroke(2), fill_color=theme.SURFACE_2, fill_opacity=1)
        box.move_to(P(x, CARD_Y))
        lines = [styled(LABELS["card_title"].format(n=ev.cycle), "label"),
                 styled(LABELS["real_t"] if ev.taken else LABELS["real_nt"], "small"),
                 styled(LABELS["pred_t"] if ev.predicted_taken else LABELS["pred_nt"], "small"),
                 styled(f"{ev.counter_before:02b} → {ev.counter_after:02b}", "mono_small", theme.BRAND_CYAN)]
        if ev.btb_write:
            lines.append(styled(f"{LABELS['btb']}[{btb_index(ev.pc)}] ← {hex_pc(ev.btb_target)}", "mono_small"))
        y = box.get_top()[1] - 0.25
        left = box.get_left()[0] + 0.25
        for ln in lines:
            ln.move_to(P(left + ln.width / 2, y))
            y -= 0.29
        icon = (check_icon(0.3) if ok else cross_icon(0.28, color=theme.SIG_STALL))
        icon.move_to(box.get_corner(UP + RIGHT) + P(-0.3, -0.3))
        return VGroup(box, *lines, icon)

    # ------------------------------------------------------------------ Cena 8
    def scene_08_encerramento(self):
        # Roteiro: episodes/02-fetch.md, Cena 8 (01:25–01:30)
        tl = self.tl
        summary = styled(CAPTIONS["08a"], "scene_title").move_to(P(0, 1.2))
        nxt = styled(CAPTIONS["08b"], "body").move_to(P(0, -1.8))
        tl.play(self.minimap.animate(run_time=0.6).scale(MINIMAP_OUTRO_SCALE).move_to(P(0, MINIMAP_OUTRO_Y)),
                later(0.4, FadeIn(summary, run_time=0.4)))
        tl.at(86.5)
        tl.play(FadeIn(nxt, run_time=0.4),
                self.minimap.boxes["fetch"].animate(rate_func=there_and_back, run_time=0.6).scale(1.08))
        tl.at(89.7)
        tl.play(FadeOut(*self.mobjects, run_time=0.3))
