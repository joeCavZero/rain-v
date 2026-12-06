"""EP07 — Um programa completo, ciclo a ciclo (roteiro: docs/videos/episodes/07-full-execution.md).

O programa T1 inteiro (ciclos 0–18) na vista de pipeline do EP01: cada instrução em voo é um
token com identidade estável (``TracePlayer``, conferido contra o traço a cada ciclo), que anda
Fetch → Fila → Decode/Issue → Execute → Memory/Writeback. Abaixo, a tira de aposentadorias por
ciclo e o total acumulado; à direita, o cartão do evento do ciclo (desvio errado, acerto,
aprendizado do preditor).

Valores técnicos: só de ``data/t1_full_program.json`` — nenhum literal aqui. ``_check_captions``
confere os números das legendas contra o traço.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from manim import LEFT, RIGHT, AnimationGroup, Create, DashedLine, FadeIn, FadeOut, VGroup, Scene, Transform

from rainv import layout, theme
from rainv.components.anim import later
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator
from rainv.components.forwarding import strike
from rainv.components.full_program import EventPanel, ProgramListing, RetireStrip, TotalCounter, token_outline
from rainv.components.instruction import InstrToken
from rainv.components.pipeline import DataFlowArrow, PipelineMiniMap, PipelineView
from rainv.components.verilog import VerilogPanel
from rainv.trace import Trace
from rainv.utils.rv32 import decode
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import styled
from rainv.utils.timing import Timeline
from rainv.utils.traces import TracePlayer, uid_pc

EPISODE = "07"
DATA = Path(__file__).resolve().parents[3] / "data" / "t1_full_program.json"

# Texto na tela (exato) — 07-full-execution.md, seção E
CAPTIONS = {
    "01b": "EP 07 · Um programa completo, ciclo a ciclo",
    "02a": "14 instruções. Um teste do próprio repositório.",
    "02f": "tests/central_processing_unit_tb.v",
    "03a": "A cadeia x5 → x6 → x7 sai uma por ciclo, com forwarding.",
    "03b": "Ciclo 3: quatro instruções aposentam juntas.",
    "04a": "Ciclo 5: o beq era tomado, mas foi previsto não tomado.",
    "04b": "As mais jovens são anuladas; x8 nunca é escrito.",
    "05a": "1ª volta: erro. O contador e o BTB aprendem.",
    "05b": "2ª volta: previsto tomado. O fetch segue o laço sem bolha.",
    "06a": "Saída do laço: previsto tomado, não foi. Mais uma correção.",
    "06b": "Ciclo 18: a parada do teste aposenta. Fim do programa.",
    "07a": "19 ciclos · 17 instruções · 4 previsões erradas",
    "07b": "IPC 0,89: programa curto, cheio de desvios e dependências.",
    "08a": "Buscar · decidir · executar · aposentar — 4 de cada vez, sempre em ordem.",
    "08b": "Fim da série RAIN-V",
}
LABELS = {
    "prog": "programa T1",
    "independent": "independentes",
    "raw": "cadeia RAW",
    "branch": "desvio",
    "wrong": "caminho errado",
    "setup": "preparação",
    "loop": "laço · {n} voltas",
    "halt": "parada do teste",
    "strip": "aposentadas por ciclo",
    "total": "total",
    "cycles": "ciclos",
    "retired": "aposentadas",
    "queue": "{n} de {d}",
    "issue": "emite {k}",
    "bubble": "bolha",
    "wrong_title": "{op} · 0x{pc:02X} · erro",
    "right_title": "{op} · 0x{pc:02X} · acerto",
    "learn_title": "o preditor aprendeu",
    "predicted": "previsto: {v}",
    "real": "real:     {v}",
    "redirect": "PC ← 0x{pc:02X}",
    "taken": "tomado",
    "not_taken": "não tomado",
    "counter": "contador 0x{pc:02X}: {a} → {b}",
    "btb": "BTB: 0x{pc:02X} → 0x{t:02X}",
    "fetch_follows": "a busca já segue o laço",
    "width": "largura: {w} por ciclo",
    "ipc": "IPC ≈ {v}",
    "ipc_note": "{r} ÷ {c}",
}

# geometria (unidades Manim; área segura em layout)
TOK_MODE, TOK_W = "pipe", 1.75
WAIT_DIM = 0.4                       # janela: instrução que espera (não emitida)
KILL_DIM = 0.3
NOTE_Y = layout.BLOCK_Y[0] - 0.24    # rótulos sob os blocos
STRIP_LEFT, STRIP_STEP, STRIP_BASE_Y = -6.25, 0.38, -2.45
COUNTER_CENTER = (1.75, -1.85)
EVENT_LEFT, EVENT_TOP, EVENT_W = 2.95, -1.0, 3.65
STRIP_SCALE, STRIP7_CENTER_Y = 1.35, 1.5
RIGHT_COL_X = 4.9
PANEL7_TOP = 0.15
MINIMAP_OUTRO_SCALE, MINIMAP_OUTRO_Y = 2.0, -0.85
LOGO_OUTRO = ((0.0, 2.0), 1.15)


def P(x, y):
    return np.array([x, y, 0.0])


def bits2(v: int) -> str:
    return f"{v:02b}"


class Ep07FullProgram(Scene):
    def construct(self):
        self.trace = Trace.load(DATA)
        self.player = TracePlayer(self.trace)
        doc = json.loads(DATA.read_text(encoding="utf-8"))
        self.rows = {r["cycle"]: r for r in doc["cycles"]}
        self.cycles = sorted(self.rows)
        self.retired = [sum(self.rows[c]["retire"]["valid"]) for c in self.cycles]
        self.counts = [int(x) for x in np.cumsum(self.retired)]
        self.mispredicts = [c for c in self.cycles if self.rows[c]["branch"]["mispredict"]]
        self._check_captions()
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        steps = [self.scene_01_abertura, self.scene_02_programa, self.scene_03_largura,
                 self.scene_04_beq, self.scene_05_laco, self.scene_06_saida,
                 self.scene_07_placar, self.scene_08_encerramento]
        for n, step in enumerate(steps, start=1):
            with self.tl.scene_block(n):
                step()
        self.tl.save()

    # ------------------------------------------------------------------ dados
    def row(self, c: int) -> dict:
        return self.rows[c]

    def instr(self, uid_or_pc):
        return self.player.instr(uid_or_pc)

    def branch_lane(self, c: int) -> int:
        return self.row(c)["x_recovery"]["mispredict_lane"]

    def resolved_correct(self) -> list[int]:
        """Ciclos com desvio válido em Execute, previsto tomado e tomado (sem correção)."""
        out = []
        for c in self.cycles:
            r = self.row(c)
            for lane, u in enumerate(self.player.state(c).exec):
                if u and self.instr(u).mnemonic.startswith("b") and r["ex"]["taken"][lane] \
                        and r["x_exec"]["predicted_taken"][lane] and not r["branch"]["mispredict"]:
                    out.append(c)
        return out

    def _check_captions(self):
        c_last = self.cycles[-1]
        assert len(self.cycles) == 19 and self.counts[-1] == 17, "T1: 19 ciclos, 17 aposentadas"
        assert self.retired[3] == 4, CAPTIONS["03b"]
        assert self.mispredicts[0] == 5 and self.instr(self.player.state(5).exec[self.branch_lane(5)]).mnemonic == "beq"
        assert len(self.mispredicts) == 4, CAPTIONS["07a"]
        assert f"{self.counts[-1] / len(self.cycles):.2f}".replace(".", ",") == "0,89", CAPTIONS["07b"]
        halt = self.player.state(c_last).memwb[0]
        assert halt and self.instr(halt).mnemonic == "jal" and self.retired[-1] == 1, CAPTIONS["06b"]
        assert self.player.issued(2) == ["10@1"] and self.player.issued(3) == ["14@1"], CAPTIONS["03a"]
        assert self.row(c_last)["x_regfile"][8] == 0, CAPTIONS["04b"]  # x8 nunca escrito
        assert self.resolved_correct() == [13], CAPTIONS["05b"]

    # ------------------------------------------------------------------ apoio
    def token_text(self, uid: str) -> str:
        return f"{uid_pc(uid):02X} {self.instr(uid).short()}"

    def layout_for(self, c: int) -> dict:
        """Chave (estágio, uid) → (posição, modo, estágio de cor, opacidade) no ciclo ``c``."""
        st, v = self.player.state(c), self.view
        valid = self.row(c)["issue"]["valid"]
        out = {}
        for i, u in enumerate(st.fetch):
            out[("f", u)] = (v.slot("fetch", i, TOK_W), TOK_MODE, "fetch", 1.0)
        for k, u in enumerate(st.queue):
            out[("q", u)] = (v.slot("queue", k), "cell", "queue", 1.0)
        for i, u in enumerate(st.window):
            out[("i", u)] = (v.slot("issue", i, TOK_W), TOK_MODE, "issue", 1.0 if valid[i] else WAIT_DIM)
        for stage, key in (("exec", "e"), ("memwb", "m")):
            for i, u in enumerate(getattr(st, stage)):
                if u:
                    out[(key, u)] = (v.slot(stage, i, TOK_W), TOK_MODE, stage, 1.0)
        return out

    SOURCE = {"q": "f", "e": "i", "m": "e"}

    def go_to(self, c: int) -> list:
        """Animações do tique que leva o pipeline ao ciclo ``c``."""
        want = self.layout_for(c)
        old, anims = self.toks, []
        self.toks = {}
        for key, (pos, mode, stage, dim) in want.items():
            kind, uid = key
            src = old.pop(key, None) or old.pop((self.SOURCE.get(kind), uid), None)
            if src is not None:
                anims.append(src.morph(pos, run_time=0.7, mode=mode, stage=stage, dim=dim))
                self.toks[key] = src
            else:
                tok = InstrToken(self.token_text(uid), uid, mode, stage, dim=dim, position=pos)
                shift = RIGHT * 0.3 if kind == "i" else np.zeros(3)
                anims.append(later(0.25, FadeIn(tok, shift=shift, scale=0.95, run_time=0.45)))
                self.toks[key] = tok
        anims += [FadeOut(t, run_time=0.4) for t in old.values()]
        anims += [FadeOut(m, run_time=0.3) for m in self.marks]
        self.marks = VGroup()
        anims += self.notes_for(c)
        anims += self.window_for(c)
        return anims

    def window_for(self, c: int) -> list:
        """Contorno da janela: as até 4 primeiras da fila, que Decode/Issue decodifica."""
        n = len(self.player.state(c).window)
        box = self.window_box
        if not n:
            self.window_box = None
            return [FadeOut(box, run_time=0.3)] if box is not None else []
        target = self.view.queue.window_outline(n)
        if box is None:
            self.window_box = target
            return [later(0.3, FadeIn(target, run_time=0.4))]
        return [Transform(box, target, run_time=0.7)]

    def notes_for(self, c: int) -> list:
        """Rótulos sob os blocos: ocupação da fila, quantas emite, bolha em Execute."""
        st, r, v = self.player.state(c), self.row(c), self.view
        texts = {"queue": LABELS["queue"].format(n=len(st.queue), d=layout.QUEUE_DEPTH)}
        if st.window:
            texts["issue"] = LABELS["issue"].format(k=sum(r["issue"]["valid"]))
        if not any(st.exec) and any(self.row(p)["branch"]["mispredict"] for p in (c - 1, c - 2) if p in self.rows):
            texts["exec"] = LABELS["bubble"]
        new = VGroup(*[styled(t, "small", theme.TEXT_DIM).move_to(P(v.column_center_x(s), NOTE_Y))
                       for s, t in texts.items()])
        anims = [FadeOut(self.notes, run_time=0.3), later(0.3, FadeIn(new, run_time=0.3))]
        self.notes = new
        return anims

    def tick(self, c: int):
        """Borda de clock → ciclo ``c``: relógio, bordas, tokens, tira e total."""
        tl = self.tl
        tl.play(self.clock.tick(), *[b.border_flash() for b in self.view.parts.values()], *self.go_to(c),
                self.strip.show(c, self.retired[c]), self.total.set_value(int(self.counts[c])))

    def outline(self, key, color):
        o = token_outline(self.toks[key], color)
        self.marks.add(o)
        return Create(o, run_time=0.4)

    def kill(self, key):
        tok = self.toks[key]
        s = strike(tok.box, theme.SIG_KILL)
        self.marks.add(s)
        return AnimationGroup(tok.morph(run_time=0.4, dim=KILL_DIM), Create(s, run_time=0.4))

    def event(self, title, lines, color=theme.SIG_BRANCH):
        panel = EventPanel(title, lines, EVENT_LEFT, EVENT_TOP, EVENT_W, color)
        self.marks.add(panel)
        return FadeIn(panel, shift=LEFT * 0.15, run_time=0.4)

    def taken_word(self, t: bool) -> str:
        return LABELS["taken"] if t else LABELS["not_taken"]

    def mispredict(self, c: int):
        """Ciclo de erro: contorno no desvio, mais jovens de Execute riscadas, emitidas descartadas, cartão."""
        st, r = self.player.state(c), self.row(c)
        lane = self.branch_lane(c)
        br = st.exec[lane]
        ins = self.instr(br)
        anims = [self.outline(("e", br), theme.SIG_BRANCH)]
        for i, k in enumerate(r["branch"]["kill_mask"]):
            if k and st.exec[i]:
                anims.append(later(0.3, self.kill(("e", st.exec[i]))))
        for u in self.player.issued(c):
            anims.append(later(0.3, self.kill(("i", u))))
        lines = [(LABELS["predicted"].format(v=self.taken_word(r["x_exec"]["predicted_taken"][lane])), theme.TEXT_DIM),
                 (LABELS["real"].format(v=self.taken_word(r["ex"]["taken"][lane])), theme.TEXT),
                 (LABELS["redirect"].format(pc=r["x_recovery"]["correct_pc"]), theme.SIG_BRANCH)]
        anims.append(later(0.2, self.event(LABELS["wrong_title"].format(op=ins.mnemonic, pc=uid_pc(br)), lines)))
        self.tl.play(*anims)

    def correct(self, c: int):
        st, r = self.player.state(c), self.row(c)
        lane = next(i for i, u in enumerate(st.exec) if u and self.instr(u).mnemonic.startswith("b"))
        br = st.exec[lane]
        lines = [(LABELS["predicted"].format(v=self.taken_word(r["x_exec"]["predicted_taken"][lane])), theme.TEXT_DIM),
                 (LABELS["real"].format(v=self.taken_word(r["ex"]["taken"][lane])), theme.TEXT)]
        self.tl.play(self.outline(("e", br), theme.SIG_OK),
                     later(0.2, self.event(LABELS["right_title"].format(op=self.instr(br).mnemonic, pc=uid_pc(br)),
                                           lines, theme.SIG_OK)))

    def learned(self, c: int):
        """Primeira busca com o desvio do laço previsto tomado: contador e BTB do traço."""
        st, r, prev = self.player.state(c), self.row(c), self.row(c - 1)
        slot = r["fetch"]["predicted_taken"].index(True)
        u = st.fetch[slot]
        pc = uid_pc(u)
        idx = (pc >> 2) % len(r["x_predictor"]["counters"])
        b = (pc >> 2) % len(r["x_btb"]["valid"])
        lines = [(LABELS["counter"].format(pc=pc, a=bits2(prev["x_predictor"]["counters"][idx]),
                                           b=bits2(r["x_predictor"]["counters"][idx])), theme.TEXT),
                 (LABELS["btb"].format(pc=pc, t=r["x_btb"]["target"][b]), theme.TEXT),
                 (LABELS["fetch_follows"], theme.TEXT_DIM)]
        self.tl.play(self.outline(("f", u), theme.SIG_BRANCH),
                     later(0.2, self.event(LABELS["learn_title"], lines, theme.SIG_BRANCH)))

    def forwarding(self, c: int):
        """Setas de forwarding (cena 3): produtor em Execute ou Mem/WB → consumidora emitida na janela."""
        st, r = self.player.state(c), self.row(c)
        f = r["x_forward"]
        arrows = []
        for lane, u in enumerate(st.window):
            if not r["issue"]["valid"][lane]:
                continue
            ins = self.instr(u)
            regs = [reg for reg, hit in zip(ins.reads, (f["hit_rs1"][lane], f["hit_rs2"][lane])) if hit]
            for reg in regs:
                src = None
                for stage, key in (("exec", "e"), ("memwb", "m")):
                    for p in reversed(getattr(st, stage)):
                        if p and self.instr(p).writes == reg:
                            src = (key, p)
                            break
                    if src:
                        break
                if src is None:
                    raise ValueError(f"ciclo {c}: forwarding de x{reg} sem produtor no pipeline")
                a = self.toks[src].box.get_left() + LEFT * 0.03
                b = self.toks[("i", u)].box.get_right() + RIGHT * 0.03
                arrow = DataFlowArrow(a, b, kind="forward")
                self.marks.add(arrow)
                arrows.append(Create(arrow, run_time=0.6))
        if arrows:
            self.tl.play(*arrows)

    def program_tag(self, right: float):
        t = styled(LABELS["prog"], "small", theme.TEXT_DIM)
        return t.move_to(P(right - t.width / 2, layout.TOP_BAND_Y))

    def fade_all_except(self, *keep, run_time: float = 0.6):
        self.remove(*keep)
        self.add(*keep)
        return AnimationGroup(*[FadeOut(m, run_time=run_time) for m in self.mobjects if m not in keep])

    # ------------------------------------------------------------------ Cena 1
    def scene_01_abertura(self):
        # Roteiro: episodes/07-full-execution.md, Cena 1 (00:00–00:04)
        tl = self.tl
        logo = RainVLogo()
        title = SeriesTitle(CAPTIONS["01b"])
        falls, build = intro_animations(logo)
        self.minimap = PipelineMiniMap()
        tl.play(*[later(t, a) for t, a in falls], *[later(0.85, a) for a in build],
                later(0.3, FadeIn(title, run_time=0.4)))
        tl.at(3.7)
        tl.play(FadeOut(logo, title, run_time=0.3), FadeIn(self.minimap, run_time=0.3))

    # ------------------------------------------------------------------ Cena 2
    def scene_02_programa(self):
        # Roteiro: episodes/07-full-execution.md, Cena 2 (00:04–00:14)
        tl = self.tl
        pcs = sorted(p for p in self.trace.rom() if p <= max(uid_pc(u) for u in self.player.state(18).memwb if u))
        by = {pc: self.instr(pc) for pc in pcs}
        branch = next(pc for pc in pcs if by[pc].mnemonic == "beq")
        loop_br = next(pc for pc in pcs if by[pc].mnemonic == "blt")
        halt = next(pc for pc in pcs if by[pc].mnemonic == "jal")
        loop_target = loop_br - 4  # o blt volta uma instrução (alvo no próprio texto: conferido abaixo)
        assert by[loop_br].text().endswith(f"0x{loop_target:X}"), "o laço do T1 é 2C–30"
        laps = sum(1 for c in self.cycles for u in self.player.state(c).exec if u and uid_pc(u) == loop_br)
        groups = [
            (LABELS["independent"], [p for p in pcs if p < 0x10], theme.TEXT_DIM),
            (LABELS["raw"], [p for p in pcs if 0x10 <= p < branch], theme.TEXT_DIM),
            (LABELS["branch"], [branch], theme.SIG_BRANCH),
            (LABELS["wrong"], [branch + 4], theme.SIG_KILL),
            (LABELS["setup"], [p for p in pcs if branch + 4 < p < loop_target], theme.TEXT_DIM),
            (LABELS["loop"].format(n=laps), [loop_target, loop_br], theme.SIG_BRANCH),
            (LABELS["halt"], [halt], theme.TEXT_DIM),
        ]
        assert sorted(p for _, g, _ in groups for p in g) == pcs
        listing = ProgramListing(groups, lambda pc: by[pc].text())
        foot = styled(CAPTIONS["02f"], "small", theme.TEXT_DIM).move_to(P(0, -1.65))
        self.tag = self.program_tag(layout.X_MAX)
        self.captions = CaptionBand()
        tl.play(FadeIn(self.tag, run_time=0.4),
                *[later(0.2 * i, FadeIn(line, shift=RIGHT * 0.15, run_time=0.4)) for i, line in enumerate(listing.lines)])
        tl.at(7.6)
        tl.play(*[later(0.25 * i, Create(b, run_time=0.4)) for i, b in enumerate(listing.bands)],
                *[later(0.25 * i + 0.1, FadeIn(t, run_time=0.4)) for i, t in enumerate(listing.tags)])
        tl.at(9.95)
        tl.play(self.captions.add_line(CAPTIONS["02a"]), FadeIn(foot, run_time=0.4))
        tl.at(13.3)
        tl.play(self.captions.clear(0.5), FadeOut(listing, foot, run_time=0.5))

    # ------------------------------------------------------------------ Cena 3
    def scene_03_largura(self):
        # Roteiro: episodes/07-full-execution.md, Cena 3 (00:14–00:30)
        tl = self.tl
        self.view = PipelineView()
        self.clock = ClockIndicator(0)
        self.strip = RetireStrip(len(self.cycles), LABELS["strip"], STRIP_LEFT, STRIP_STEP, STRIP_BASE_Y)
        self.total = TotalCounter(LABELS["total"], 0, P(*COUNTER_CENTER))
        self.toks, self.marks, self.notes, self.window_box = {}, VGroup(), VGroup(), None
        tag_right = self.clock.get_left()[0] - 0.35
        tl.play(FadeIn(self.view, run_time=0.6), FadeIn(self.clock, run_time=0.6),
                self.tag.animate(run_time=0.6).move_to(P(tag_right - self.tag.width / 2, layout.TOP_BAND_Y)),
                later(0.2, FadeIn(self.strip, run_time=0.5)), later(0.2, FadeIn(self.total, run_time=0.5)))
        tl.at(14.8)
        tl.play(*self.go_to(0), self.strip.show(0, self.retired[0]))
        for c, t in ((1, 17.0), (2, 20.1)):
            tl.at(t)
            self.tick(c)
        tl.at(21.0)
        self.forwarding(2)
        tl.play(self.captions.add_line(CAPTIONS["03a"]))
        tl.at(23.0)
        self.tick(3)
        tl.at(23.9)
        self.forwarding(3)
        tl.at(25.15)
        tl.play(self.view.block("memwb").border_flash(run_time=0.6), self.captions.add_line(CAPTIONS["03b"]))
        tl.at(27.6)
        self.tick(4)
        tl.at(28.5)
        self.forwarding(4)
        tl.at(29.4)
        tl.play(self.captions.clear(0.5))

    # ------------------------------------------------------------------ Cena 4
    def scene_04_beq(self):
        # Roteiro: episodes/07-full-execution.md, Cena 4 (00:30–00:44)
        tl = self.tl
        tl.at(30.2)
        self.tick(5)
        tl.at(31.0)
        self.mispredict(5)
        tl.play(self.captions.add_line(CAPTIONS["04a"]))
        tl.at(33.3)
        tl.play(self.captions.add_line(CAPTIONS["04b"]))
        for c, t in ((6, 35.6), (7, 38.0), (8, 40.6)):
            tl.at(t)
            self.tick(c)
        tl.at(43.4)
        tl.play(self.captions.clear(0.5))

    # ------------------------------------------------------------------ Cena 5
    def scene_05_laco(self):
        # Roteiro: episodes/07-full-execution.md, Cena 5 (00:44–01:02)
        tl = self.tl
        tl.at(44.3)
        self.tick(9)
        tl.at(45.1)
        self.mispredict(9)
        tl.play(self.captions.add_line(CAPTIONS["05a"]))
        tl.at(50.6)
        self.tick(10)
        tl.at(51.3)
        self.learned(10)
        for c, t in ((11, 53.6), (12, 55.1), (13, 56.6)):
            tl.at(t)
            self.tick(c)
        tl.at(57.4)
        self.correct(13)
        tl.play(self.captions.add_line(CAPTIONS["05b"]))
        tl.at(61.4)
        tl.play(self.captions.clear(0.5))

    # ------------------------------------------------------------------ Cena 6
    def scene_06_saida(self):
        # Roteiro: episodes/07-full-execution.md, Cena 6 (01:02–01:12)
        tl = self.tl
        tl.at(62.1)
        self.tick(14)
        tl.at(62.9)
        self.mispredict(14)
        tl.play(self.captions.add_line(CAPTIONS["06a"]))
        for c, t in ((15, 65.0), (16, 66.1), (17, 67.1)):
            tl.at(t)
            self.tick(c)
        tl.at(67.9)
        self.mispredict(17)
        tl.at(69.4)
        self.tick(18)
        tl.at(70.1)
        halt = self.player.state(18).memwb[0]
        tl.play(self.outline(("m", halt), theme.ST_MEMWB), self.captions.add_line(CAPTIONS["06b"]))

    # ------------------------------------------------------------------ Cena 7
    def scene_07_placar(self):
        # Roteiro: episodes/07-full-execution.md, Cena 7 (01:12–01:25)
        tl = self.tl
        strip, total = self.strip, self.total
        n, r = len(self.cycles), int(self.counts[-1])
        keep = (self.minimap, self.clock, self.tag, strip, total, *strip.bars)
        tl.play(self.captions.clear(0.5), self.fade_all_except(*keep, run_time=0.5))
        tl.at(72.55)
        target = strip.copy().scale(STRIP_SCALE)
        target.move_to(P(layout.X_MIN + target.width / 2, STRIP7_CENTER_Y))
        tl.play(Transform(strip, target, run_time=0.8),
                total.animate(run_time=0.8).move_to(P(RIGHT_COL_X, 2.05)),
                self.captions.add_line(CAPTIONS["07a"]))
        y4 = strip.top_y() + 0.06
        x0, x1 = strip.slots[0].get_left()[0] - 0.1, strip.slots[-1].get_right()[0] + 0.1
        cap = DashedLine(P(x0, y4), P(x1, y4), color=theme.TEXT_DIM, stroke_width=theme.stroke(2), dash_length=0.1)
        width = styled(LABELS["width"].format(w=theme.LANES), "small", theme.TEXT_DIM)
        width.move_to(P(x1 - width.width / 2, y4 + 0.22))
        cycles = TotalCounter(LABELS["cycles"], n, P(RIGHT_COL_X, 0.85), theme.TEXT)
        retired_lbl = styled(LABELS["retired"], "small", theme.TEXT_DIM).move_to(total.label)
        tl.at(73.6)
        tl.play(Create(cap, run_time=0.6), FadeIn(width, run_time=0.6),
                Transform(total.label, retired_lbl, run_time=0.4))
        tl.at(75.2)
        tl.play(FadeIn(cycles, shift=LEFT * 0.15, run_time=0.5))
        ipc = styled(LABELS["ipc"].format(v=f"{r / n:.2f}".replace(".", ",")), "scene_title", theme.TEXT)
        ipc.move_to(P(RIGHT_COL_X, -0.25))
        ipc_note = styled(LABELS["ipc_note"].format(r=r, c=n), "small", theme.TEXT_DIM).next_to(ipc, np.array([0, -1, 0]),
                                                                                              buff=0.15)
        tl.at(78.4)
        tl.play(FadeIn(ipc, run_time=0.5), later(0.3, FadeIn(ipc_note, run_time=0.4)),
                self.captions.add_line(CAPTIONS["07b"]))
        panel = VerilogPanel("central_processing_unit.v", 323, 324, anchor="perf_cycles <= perf_cycles + 32'd1;",
                             left=layout.X_MIN, top=PANEL7_TOP, highlight_color=theme.ST_MEMWB, ligatures=False)
        tl.at(79.8)
        tl.play(FadeIn(panel, run_time=0.6), later(0.6, panel.highlight([324])))
        tl.at(84.4)
        tl.play(self.captions.clear(0.5), self.fade_all_except(self.minimap))

    # ------------------------------------------------------------------ Cena 8
    def scene_08_encerramento(self):
        # Roteiro: episodes/07-full-execution.md, Cena 8 (01:25–01:30)
        tl = self.tl
        center, size = LOGO_OUTRO
        logo = RainVLogo(chip_center=center, size=size)
        falls, build = intro_animations(logo)
        summary = styled(CAPTIONS["08a"], "body")
        if summary.width > layout.X_MAX - layout.X_MIN:
            summary.scale_to_fit_width(layout.X_MAX - layout.X_MIN)
        summary.move_to(P(0, 0.25))
        end = styled(CAPTIONS["08b"], "scene_title", theme.BRAND_CYAN).move_to(P(0, -2.0))
        tl.play(self.minimap.animate(run_time=0.6).scale(MINIMAP_OUTRO_SCALE).move_to(P(0, MINIMAP_OUTRO_Y)),
                *[later(t * 0.5, a) for t, a in falls], *[later(0.45, a) for a in build],
                later(0.5, FadeIn(summary, run_time=0.5)))
        tl.at(86.6)
        tl.play(FadeIn(end, shift=np.array([0, 0.1, 0]), run_time=0.5))
        tl.at(89.5)
        tl.play(FadeOut(*self.mobjects, run_time=0.4))
