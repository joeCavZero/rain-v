"""EP01 — RAIN-V: quatro instruções por ciclo.

Roteiro: docs/videos/episodes/01-overview.md (status aprovado, G3 2026-12-04)
Especificação visual: docs/videos/episodes/01-overview-visual.md
Dados: videos/data/t1_canonical.json (T1, RTL 2d61cd6), videos/data/t4_benchmark.json

Cada ``scene_NN_*`` segue a tabela de eventos da especificação, em tempo
absoluto (``self.tl.at(t)``). Textos: só de ``CAPTIONS``/``LABELS``
(copiados literalmente do roteiro; ``tests/test_ep01.py`` confere).
Valores técnicos: só do ``TracePlayer`` / JSON — nenhum literal aqui.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import numpy as np
from manim import (DOWN, LEFT, RIGHT, UP, AnimationGroup, Create, DashedLine, FadeIn, FadeOut,
                   GrowFromEdge, Line, ReplacementTransform, Rectangle, RoundedRectangle, Scene,
                   Succession, VGroup, Wait, there_and_back)

from rainv import layout, theme
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator, CycleCounter, IllustrativeSeal
from rainv.components.icons import check_icon, lock_icon
from rainv.components.instruction import InstrToken, ValueTag
from rainv.components.pipeline import Block, DataFlowArrow, PipelineMiniMap, PipelineView, StageBlock
from rainv.components.registers import BitMask, RegisterFile
from rainv.components.verilog import VerilogPanel
from rainv.trace import Trace
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import lines, styled
from rainv.utils.timing import Timeline
from rainv.utils.traces import TracePlayer

EPISODE = "01"
DATA = Path(__file__).resolve().parents[3] / "data"

# Texto na tela — cópia literal do roteiro (chave = cena + letra).
CAPTIONS = {
    "01a": "EP 01 · Quatro instruções por ciclo",
    "02a": "Uma CPU escalar conclui no máximo 1 instrução por ciclo.",
    "03a": "O RAIN-V é superescalar 4-wide: até 4 instruções por ciclo.",
    "03b": "L0 é sempre a mais antiga.",
    "04fetch": "busca 4 instruções",
    "04queue": "guarda até 8",
    "04issue": "decodifica e decide quem pode ir",
    "04exec": "calcula e resolve desvios",
    "04memwb": "acessa memória e grava registradores",
    "05a": "Ciclo 3: as quatro instruções terminam juntas.",
    "05b": "Terminar = aposentar: o resultado vira estado da CPU.",
    "06a": "Se uma instrução precisa esperar, as seguintes esperam também.",
    "06b": "Sem ultrapassagens: isso é execução em ordem (in-order).",
    "07a": "IPC = instruções concluídas por ciclo. O máximo do RAIN-V é 4.",
    "07b": "Instruções independentes: 3,73 · Cadeia de dependências: 0,99",
    "07footer": "Simulação RTL dos programas de teste do repositório (scripts/benchmark_cpu.sh).",
    "08a": "4 lanes · 4 estágios · sempre em ordem",
    "08b": "Próximo: Fetch — buscar 4 e prever o caminho",
}
# Rótulos (linha "Rótulos:" do roteiro).
LABELS = {"cpu": "CPU", "counter": "ciclos", "window": "Janela", "wait": "esperam",
          "max": "máximo teórico", "seal": "ilustrativo"}
# Quebras fixas das legendas de bloco (01-overview-visual.md, cena 4): nº de palavras na 1ª linha.
BLOCK_CAPTION_BREAK = {"issue": 3, "exec": 3, "memwb": 3}
BENCH_PROGRAMS = ("independent", "raw_chain")

# Geometria específica do EP01 (01-overview-visual.md); o resto vem de rainv.layout.
S2_PROGRAM_X, S2_ROWS = -6.2, (1.2, 0.6, 0.0, -0.6)
S2_CPU = (-1.4, 2.2, -0.3, 0.9)
S3_STACK = (-1.4, 2.2, -1.2, 1.8)
S3_WAIT_X, S3_LABEL_X = -2.8, -1.65
OUT_X = 4.9
S6_WINDOW, S6_ISSUE, S6_EXEC = (-4.7, -1.5), (-0.9, 1.5), (2.3, 4.7)
S6_LANE_LABEL_X = -5.1
S7_AXIS_X, S7_UNIT, S7_AXIS_Y, S7_BAR_Y = -2.8, 2.0, -0.6, (1.2, 0.2)
MINIMAP_OUTRO_SCALE = 2.4  # especificação: 2,5 -> 13,70 u, mais largo que a área útil (13,22 u); 2,4 -> 13,15 u (AUDIT_G4_EP01.md)


def P(x, y):
    return np.array([x, y, 0.0])


def later(t: float, anim):
    """``anim`` começando ``t`` segundos depois do início do ``play``."""
    return Succession(Wait(run_time=t), anim) if t > 0 else anim


def pt_br(value: float) -> str:
    return f"{value:.2f}".replace(".", ",")


class Ep01Overview(Scene):
    def construct(self):
        self.trace = Trace.load(DATA / "t1_canonical.json")
        self.player = TracePlayer(self.trace)
        self.bench = json.loads((DATA / "t4_benchmark.json").read_text(encoding="utf-8"))
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        steps = [self.scene_01_abertura, self.scene_02_uma_instrucao, self.scene_03_quatro_lanes,
                 self.scene_04_pipeline, self.scene_05_aposentadorias, self.scene_06_em_ordem,
                 self.scene_07_ipc, self.scene_08_encerramento]
        for n, step in enumerate(steps, start=1):
            with self.tl.scene_block(n):
                step()
        self.tl.save()

    # ------------------------------------------------------------------ util
    def fade_all_except(self, *keep, run_time: float = 0.5):
        """FadeOut de tudo o que está em cena, menos ``keep`` (que pode estar
        dentro de grupos: o grupo é desmembrado antes)."""
        self.remove(*keep)
        self.add(*keep)
        return FadeOut(*[m for m in self.mobjects if m not in keep], run_time=run_time)

    def focus_pcs(self) -> list[int]:
        """As 4 instruções do grupo independente: o grupo buscado no ciclo 0."""
        return [int(u.split("@")[0], 16) for u in self.player.state(0).fetch]

    # ------------------------------------------------------------------ Cena 1
    def scene_01_abertura(self):
        # Roteiro: episodes/01-overview.md, Cena 1 (00:00–00:04)
        tl = self.tl
        logo = RainVLogo()
        title = SeriesTitle(CAPTIONS["01a"])
        falls, build = intro_animations(logo)
        tl.play(*[later(t, a) for t, a in falls],
                *[later(0.85, a) for a in build],
                later(1.0, FadeIn(title, run_time=0.4)))
        tl.at(3.5)
        tl.play(FadeOut(logo, title, run_time=0.5))

    # ------------------------------------------------------------------ Cena 2
    def scene_02_uma_instrucao(self):
        # Roteiro: episodes/01-overview.md, Cena 2 (00:04–00:14)
        tl = self.tl
        pcs = self.focus_pcs()
        instrs = [self.player.instr(pc) for pc in pcs]
        self.program = VGroup(*[styled(i.text(), "code") for i in instrs])
        for line, y in zip(self.program, S2_ROWS):
            line.move_to(P(S2_PROGRAM_X + line.width / 2, y))
        x0, x1, y0, y1 = S2_CPU
        self.cpu = Block(x0, x1, y0, y1, theme.TEXT_DIM, lanes=1, label=LABELS["cpu"])
        self.counter = CycleCounter(0, LABELS["counter"], P((x0 + x1) / 2, -0.8))
        self.seal = IllustrativeSeal(LABELS["seal"])
        self.captions = CaptionBand()
        tl.play(FadeIn(self.program, self.cpu, self.counter, self.seal, run_time=0.5))

        self.tokens = []
        lane = self.cpu.lane_stack
        for i, (ins, line, row_y) in enumerate(zip(instrs, self.program, S2_ROWS)):
            tok = InstrToken(ins.short(), uid=f"{ins.pc:02X}", mode="neutral", position=line.get_center())
            self.tokens.append(tok)
            w = tok.width_u
            enter = P(lane.x0 + layout.LANE_INSET + 0.1 + w / 2, lane.centers_y[0])
            leave = P(lane.x1 - layout.LANE_INSET - 0.1 - w / 2, lane.centers_y[0])
            anims = [
                tok.appear(run_time=0.15),
                line.animate(run_time=0.15).set_color(theme.TEXT_DIM),
                later(0.15, tok.animate(run_time=0.35).move_to(enter)),
                later(0.5, tok.animate(run_time=0.5).move_to(leave)),
                later(1.0, tok.animate(run_time=0.5).move_to(P(OUT_X, row_y))),
                later(1.0, self.counter.set_value(i + 1)),
            ]
            tl.at(4.5 + 1.5 * i)
            if i == 2:
                anims.append(self.captions.add_line(CAPTIONS["02a"]))
            tl.play(*anims)
        tl.at(13.5)
        tl.play(self.captions.clear())

    # ------------------------------------------------------------------ Cena 3
    def scene_03_quatro_lanes(self):
        # Roteiro: episodes/01-overview.md, Cena 3 (00:14–00:26)
        tl = self.tl
        tl.play(*[t.animate(run_time=0.6).move_to(line.get_center()) for t, line in zip(self.tokens, self.program)],
                self.counter.set_value(0))
        x0, x1, y0, y1 = S3_STACK
        stack = Block(x0, x1, y0, y1, theme.TEXT_DIM, lanes=4, label=LABELS["cpu"])
        labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(P(S3_LABEL_X, y))
                          for i, y in enumerate(stack.lane_stack.centers_y)])
        tl.at(14.6)
        tl.play(ReplacementTransform(self.cpu, stack, run_time=1.0),
                FadeIn(labels, run_time=1.0),
                self.counter.animate(run_time=1.0).move_to(P((x0 + x1) / 2, -1.6)),
                *[t.animate(run_time=1.0).move_to(P(S3_WAIT_X, y)) for t, y in zip(self.tokens, stack.lane_stack.centers_y)])
        self.cpu, self.lane_labels_s3 = stack, labels
        tl.at(16.1)
        tl.play(self.captions.add_line(CAPTIONS["03a"]))
        tl.at(17.6)
        tl.play(*[t.animate(run_time=1.5).move_to(P(OUT_X, y)) for t, y in zip(self.tokens, stack.lane_stack.centers_y)],
                later(1.0, self.counter.set_value(1)))
        tl.at(21.1)
        pulse = dict(rate_func=there_and_back, run_time=0.6)
        tl.play(self.captions.add_line(CAPTIONS["03b"]),
                labels[0].animate(run_time=0.4).set_color(theme.TEXT),
                self.tokens[0].animate(**pulse).scale(1.06),
                self.program[0].animate(**pulse).scale(1.06))
        tl.at(25.5)
        tl.play(FadeOut(self.program, stack, labels, self.counter, self.seal, *self.tokens, run_time=0.5),
                self.captions.clear())

    # ------------------------------------------------------------------ Cena 4
    def scene_04_pipeline(self):
        # Roteiro: episodes/01-overview.md, Cena 4 (00:26–00:44)
        tl = self.tl
        self.view = view = PipelineView()
        block_caps = {}
        for stage in theme.STAGES:
            words = CAPTIONS[f"04{stage}"].split()
            k = BLOCK_CAPTION_BREAK.get(stage, len(words))
            parts = [" ".join(words[:k])] + ([" ".join(words[k:])] if words[k:] else [])
            cap = lines(parts, "label")
            cap.move_to(P(view.column_center_x(stage), layout.R_MID[1] - cap.height / 2))
            block_caps[stage] = cap
        previous = None
        for i, stage in enumerate(theme.STAGES):
            part = view.block(stage)
            part.set_active(True)
            anims = [FadeIn(part, scale=0.95, run_time=0.5), later(0.1, FadeIn(block_caps[stage], run_time=0.4))]
            if stage in view.arrows:
                anims.append(Create(view.arrows[stage], run_time=0.4))
            if stage == "fetch":
                anims.append(FadeIn(view.lane_labels, run_time=0.5))
            if previous:
                anims += [view.block(previous).deactivate(), block_caps[previous].animate(run_time=0.3).set_opacity(theme.DIM_OPACITY)]
            tl.at(26.0 + 3.0 * i)
            tl.play(*anims)
            previous = stage
        tl.at(41.0)
        tl.play(FadeOut(*block_caps.values(), run_time=0.5), view.block(previous).deactivate())
        tl.at(42.5)
        self.minimap = PipelineMiniMap()
        tl.play(*[ReplacementTransform(view.block(s).frame.copy(), self.minimap.boxes[s], run_time=1.0) for s in theme.STAGES],
                *[ReplacementTransform(view.block(s).label.copy(), self.minimap.labels[s], run_time=1.0) for s in theme.STAGES])
        self.remove(*self.minimap)  # caixas/rótulos soltos -> um único objeto persistente
        self.add(self.minimap)

    # ------------------------------------------------------------------ Cena 5
    def _token_for(self, uid: str, stage: str, slot: int, focus: set[int]) -> InstrToken:
        mode = "cell" if stage == "queue" else "lane"
        pos = self.view.slot(stage, slot, None if stage == "queue" else 1.4)
        pc = int(uid.split("@")[0], 16)
        if pc in focus and uid.endswith("@0"):
            return InstrToken(self.player.instr(pc).short(), uid, mode, stage, position=pos)
        return InstrToken(None, uid, mode, stage, ghost=True, position=pos)

    def _trace_tick(self, c: int, focus: set[int], skip: set[str] = frozenset()):
        """Animações M2 do tique que encerra o ciclo ``c`` (posições do TracePlayer)."""
        before, after = self.player.state(c), self.player.state(c + 1)
        anims = []
        for stage in ("fetch", "queue", "exec", "memwb"):
            for slot, uid in enumerate(getattr(after, stage)):
                if uid is None or uid in skip:
                    continue
                mode = "cell" if stage == "queue" else "lane"
                pos = self.view.slot(stage, slot, None if stage == "queue" else 1.4)
                if uid in self.tok:
                    anims.append(self.tok[uid].morph(pos, run_time=0.7, mode=mode, stage=stage))
                    if uid in self.values:
                        anims.append(self.values[uid].animate(run_time=0.7).move_to(self._value_pos(stage, slot)))
                else:
                    self.tok[uid] = self._token_for(uid, stage, slot, focus)
                    anims.append(self.tok[uid].appear())
        for uid in before.uids() - after.uids() - set(skip):
            anims.append(FadeOut(self.tok.pop(uid), run_time=0.5))
        return anims

    def _tick(self, *blocks):
        """M7: relógio + flanco + bordas dos blocos visíveis piscam (0,15 s)."""
        return [self.clock.tick(), *[b.border_flash() for b in blocks]]

    def _value_pos(self, stage: str, lane: int):
        x0, _ = self.view.columns[stage]
        return P(x0 + 2 * layout.LANE_INSET + 1.4 + 0.15 + 0.25, layout.lane_y(lane))

    def scene_05_aposentadorias(self):
        # Roteiro: episodes/01-overview.md, Cena 5 (00:44–01:02)
        tl, view, player = self.tl, self.view, self.player
        focus = set(self.focus_pcs())
        self.tok, self.values = {}, {}
        regs = sorted(player.register_writes(3))  # x1..x4: escritos na borda que encerra o ciclo 3
        self.clock = ClockIndicator(0)
        self.regfile = RegisterFile(regs, [0] * len(regs), left=-6.2, top=-0.95)  # 0 = reset (register_bank.v:35-37)
        self.mask = BitMask("retire_valid", self.trace.get(0, "retire.valid"), center=P(-0.7, -1.62))
        tl.play(FadeIn(self.clock, self.regfile, self.mask, run_time=0.6))

        # c0 — M1
        tl.at(44.6)
        st0 = player.state(0)
        for slot, uid in enumerate(st0.fetch):
            self.tok[uid] = self._token_for(uid, "fetch", slot, focus)
        tl.play(*[self.tok[u].appear() for u in st0.fetch], view.block("fetch").activate())

        # tique → 1
        tl.at(46.4)
        tl.play(*self._trace_tick(0, focus), *self._tick(*view.parts.values()), view.block("fetch").deactivate(), view.queue.activate())
        # janela + Decode/Issue
        tl.at(47.9)
        self.window = view.queue.window_outline()
        self.window_label = styled(LABELS["window"], "small", theme.ST_QUEUE)
        self.window_label.next_to(self.window, DOWN, buff=0.08)
        tl.play(Create(self.window, run_time=0.5), FadeIn(self.window_label, run_time=0.5), view.block("issue").activate())

        # tique → 2
        tl.at(49.4)
        tl.play(*self._trace_tick(1, focus), *self._tick(*view.parts.values()), view.queue.deactivate(),
                view.block("issue").deactivate(), view.block("exec").activate())
        # resultados (combinacionais, entre tiques) — M3
        tl.at(50.9)
        results = self.trace.get(2, "ex.result")
        st2 = player.state(2)
        anims = []
        for lane, uid in enumerate(st2.exec):
            if uid in self.tok and self.tok[uid].text:
                tag = ValueTag(results[lane], self._value_pos("exec", lane))
                self.values[uid] = tag
                anims.append(later(0.1 * lane, FadeIn(tag, run_time=0.3)))
        tl.play(*anims)

        # tique → 3
        tl.at(52.4)
        tl.play(*self._trace_tick(2, focus), *self._tick(*view.parts.values()), view.block("exec").deactivate(),
                FadeOut(self.window_label, run_time=0.3))
        # retire_valid = 1111 + legenda 1
        tl.at(53.9)
        tl.play(self.mask.set_bits(self.trace.get(3, "retire.valid")), view.block("memwb").activate(),
                self.captions.add_line(CAPTIONS["05a"]))
        # Verilog
        tl.at(55.9)
        self.code = VerilogPanel("central_processing_unit.v", 293, 294, anchor="assign retire_valid = mem_valid;",
                                 highlight=[293], left=1.4, top=-0.95, width=5.2)
        tl.play(FadeIn(self.code, run_time=0.5))
        tl.play(self.code.highlight())

        # tique → 4: resultados viram estado (M6)
        tl.at(57.9)
        writes = player.register_writes(3)
        st3, st4 = player.state(3), player.state(4)
        retired = [u for u in st3.memwb if u and u not in st4.uids()]
        anims, dissolved = [], []
        for uid in retired:
            reg = player.instr(uid).writes
            target = self.regfile.cell(reg).get_center()
            group = VGroup(self.tok.pop(uid), self.values.pop(uid))
            dissolved += list(group)
            anims.append(group.animate(run_time=0.7).move_to(target).scale(0.5).set_opacity(0))
        anims += [self.regfile.write(r, v) for r, v in writes.items() if r in self.regfile.regs]
        tl.play(*anims, *self._trace_tick(3, focus, skip=set(retired)), *self._tick(*view.parts.values()),
                FadeOut(self.mask, run_time=0.3), self.captions.add_line(CAPTIONS["05b"]))
        self.remove(*dissolved)  # tokens dissolvidos nas células

        tl.at(61.5)
        tl.play(self.fade_all_except(self.minimap, self.clock))
        self.captions = CaptionBand()

    # ------------------------------------------------------------------ Cena 6
    def scene_06_em_ordem(self):
        # Roteiro: episodes/01-overview.md, Cena 6 (01:02–01:14)
        tl, player = self.tl, self.player
        c = 2
        st = player.state(c)
        win_x = (S6_WINDOW[0] + S6_WINDOW[1]) / 2
        window = RoundedRectangle(width=S6_WINDOW[1] - S6_WINDOW[0], height=layout.BLOCK_Y[1] - layout.BLOCK_Y[0],
                                  corner_radius=theme.BLOCK_CORNER_RADIUS, stroke_color=theme.ST_QUEUE,
                                  stroke_width=theme.stroke(4), fill_opacity=0).move_to(P(win_x, layout.BUS_Y))
        win_label = styled(LABELS["window"], "small", theme.ST_QUEUE).next_to(window, UP, buff=0.12)
        issue = StageBlock("issue", *S6_ISSUE)
        exe = StageBlock("exec", *S6_EXEC)
        arrows = VGroup(DataFlowArrow(P(S6_WINDOW[1], layout.BUS_Y), P(S6_ISSUE[0], layout.BUS_Y)),
                        DataFlowArrow(P(S6_ISSUE[1], layout.BUS_Y), P(S6_EXEC[0], layout.BUS_Y)))
        lane_labels = VGroup(*[styled(f"L{i}", "mono_small", theme.TEXT_DIM).move_to(P(S6_LANE_LABEL_X, layout.lane_y(i)))
                               for i in range(theme.LANES)])
        toks = {}
        for lane, uid in enumerate(st.window):
            toks[uid] = InstrToken(player.instr(uid).text(compact=True), uid, "full", "queue",
                                   position=P(win_x, layout.lane_y(lane)))
        ghosts = {uid: InstrToken(None, uid, "lane", "exec", ghost=True, position=exe.slot(lane, 1.4))
                  for lane, uid in enumerate(st.exec) if uid}
        issue.set_active(True)
        tl.play(FadeIn(window, win_label, issue, exe, arrows, lane_labels, *toks.values(), *ghosts.values(), run_time=0.6),
                self.clock.jump_to(c))

        # dependência RAW (M9) — decodificada da ROM, marcada por issue.raw_group
        blocked = player.first_blocked_lane(c)
        producer, reg = player.raw_producer(c, blocked)
        p_tok, c_tok = toks[st.window[producer]], toks[st.window[blocked]]
        name = f"x{reg}"
        p_span = next(m.span() for m in re.finditer(rf"{name}(?!\d)", p_tok.text))
        c_span = next(m.span() for m in re.finditer(rf"{name}(?!\d)", c_tok.text) if m.start() > c_tok.text.index(","))
        tl.at(63.5)
        hl = lambda span: ((span[0], span[1], theme.SIG_STALL),)
        recolor = [p_tok.morph(run_time=0.3, highlights=hl(p_span)), c_tok.morph(run_time=0.3, highlights=hl(c_span))]
        start = p_tok.text_point(*p_span, side="bottom") + DOWN * 0.04
        end = c_tok.text_point(*c_span, side="top") + UP * 0.04
        dep = DataFlowArrow(start, end, kind="dependency", angle=-1.2)
        tl.play(*recolor, later(0.3, Create(dep, run_time=0.8)))

        # decisão de emissão (M4) — issue.valid = só o prefixo pronto
        tl.at(65.0)
        valid = player.get(c, "issue.valid")
        lane_x = (S6_ISSUE[0] + S6_ISSUE[1]) / 2
        marks = VGroup()
        anims = [self.captions.add_line(CAPTIONS["06a"])]
        waiting = [l for l in range(len(st.window)) if not valid[l] and l != blocked]
        for lane in range(len(st.window)):
            if valid[lane]:
                m = check_icon().move_to(P(lane_x, layout.lane_y(lane)))
                anims.append(FadeIn(m, run_time=0.3))
                marks.add(m)
        lock = lock_icon().move_to(P(lane_x, layout.lane_y(blocked)))
        marks.add(lock)
        anims += [later(0.3, FadeIn(lock, run_time=0.3)), later(0.3, c_tok.stall_shake())]
        wait_label = styled(LABELS["wait"], "label", theme.TEXT_DIM)
        wait_label.move_to(P(lane_x, np.mean([layout.lane_y(l) for l in waiting])))
        marks.add(wait_label)
        anims += [later(0.9, toks[st.window[l]].morph(run_time=0.4, dim=theme.DIM_OPACITY)) for l in waiting]
        anims.append(later(0.9, FadeIn(wait_label, run_time=0.4)))
        tl.play(*anims)

        # tique → 3: só as emitidas avançam; as demais sobem em ordem (M2)
        tl.at(68.0)
        nxt = player.state(c + 1)
        anims = [*self._tick(issue, exe), FadeOut(marks, dep, run_time=0.3), issue.deactivate(), exe.activate(),
                 self.captions.add_line(CAPTIONS["06b"])]
        for lane, uid in enumerate(nxt.exec):
            if uid in toks:
                anims.append(toks[uid].morph(exe.slot(lane, 2.1), run_time=0.7, stage="exec", highlights=(), dim=1.0))
        for lane, uid in enumerate(nxt.window):
            if uid in toks:
                anims.append(toks[uid].morph(P(win_x, layout.lane_y(lane)), run_time=0.7, highlights=(), dim=1.0))
            else:
                toks[uid] = InstrToken(None, uid, "full", "queue", ghost=True, position=P(win_x, layout.lane_y(lane)))
                anims.append(toks[uid].appear())
        for uid, g in ghosts.items():
            if uid not in nxt.exec:
                anims.append(FadeOut(g, shift=RIGHT * 1.0, run_time=0.7))
        tl.play(*anims)

        tl.at(73.5)
        tl.play(self.fade_all_except(self.minimap))
        self.captions = CaptionBand()

    # ------------------------------------------------------------------ Cena 7
    def scene_07_ipc(self):
        # Roteiro: episodes/01-overview.md, Cena 7 (01:14–01:25)
        tl = self.tl
        ipc = {}
        for name in BENCH_PROGRAMS:
            run = self.bench["programs"][name]["predicao"]
            ipc[name] = run["retired"] / run["cycles"]
            if pt_br(ipc[name]) not in CAPTIONS["07b"]:
                raise ValueError(f"IPC de {name} ({pt_br(ipc[name])}) não confere com o texto do roteiro")
        max_ipc = theme.LANES
        axis_end = S7_AXIS_X + S7_UNIT * max_ipc
        axis = Line(P(S7_AXIS_X, S7_AXIS_Y), P(axis_end, S7_AXIS_Y), stroke_width=theme.stroke(2), color=theme.TEXT_DIM)
        ticks = VGroup()
        for k in range(max_ipc + 1):
            x = S7_AXIS_X + S7_UNIT * k
            ticks.add(Line(P(x, S7_AXIS_Y), P(x, S7_AXIS_Y - 0.1), stroke_width=theme.stroke(2), color=theme.TEXT_DIM))
            ticks.add(styled(str(k), "mono_small", theme.TEXT_DIM).move_to(P(x, S7_AXIS_Y - 0.3)))
        limit = DashedLine(P(axis_end, S7_AXIS_Y), P(axis_end, 1.9), dash_length=0.1,
                           stroke_width=theme.stroke(2), color=theme.TEXT_DIM)
        limit_label = styled(LABELS["max"], "small", theme.TEXT_DIM).next_to(limit, UP, buff=0.1)
        names = VGroup(*[styled(n, "code").move_to(P(S7_AXIS_X - 0.3, y)) for n, y in zip(BENCH_PROGRAMS, S7_BAR_Y)])
        for n in names:
            n.shift(LEFT * n.width / 2)
        footer = styled(CAPTIONS["07footer"], "small", theme.TEXT_DIM).move_to(P(0, -2.45))
        tl.play(FadeIn(axis, ticks, limit, limit_label, names, footer, run_time=0.6))
        tl.at(74.6)
        tl.play(self.captions.add_line(CAPTIONS["07a"]))
        for i, (name, y) in enumerate(zip(BENCH_PROGRAMS, S7_BAR_Y)):
            bar = Rectangle(width=S7_UNIT * ipc[name], height=0.6, stroke_width=0, fill_color=theme.BRAND_CYAN,
                            fill_opacity=0.8).move_to(P(S7_AXIS_X + S7_UNIT * ipc[name] / 2, y))
            value = styled(pt_br(ipc[name]), "code")
            value.move_to(P(bar.get_right()[0] + 0.15 + value.width / 2, y))
            tl.at(76.1 + 1.5 * i)
            tl.play(GrowFromEdge(bar, LEFT, run_time=1.0), later(1.0, FadeIn(value, run_time=0.3)))
        tl.at(79.1)
        tl.play(self.captions.add_line(CAPTIONS["07b"]))
        tl.at(84.5)
        tl.play(self.fade_all_except(self.minimap))
        self.captions = CaptionBand()

    # ------------------------------------------------------------------ Cena 8
    def scene_08_encerramento(self):
        # Roteiro: episodes/01-overview.md, Cena 8 (01:25–01:30)
        tl = self.tl
        summary = styled(CAPTIONS["08a"], "scene_title").move_to(P(0, 1.2))
        nxt = styled(CAPTIONS["08b"], "body").move_to(P(0, -1.8))
        tl.play(self.minimap.animate(run_time=0.5).scale(MINIMAP_OUTRO_SCALE).move_to(P(0, -0.3)),
                FadeIn(summary, run_time=0.5))
        tl.at(86.5)
        tl.play(FadeIn(nxt, run_time=0.4),
                self.minimap.boxes["fetch"].animate(rate_func=there_and_back, run_time=0.6).scale(1.08))
        tl.at(89.7)
        tl.play(FadeOut(*self.mobjects, run_time=0.3))
