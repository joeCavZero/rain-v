"""EP07 — execução temporal do T1, com estados amostrados do RTL."""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np
from manim import (Create, FadeIn, FadeOut, Line, MoveAlongPath, Scene,
                   Succession, Transform, VGroup, Wait)
from rainv import theme
from rainv.components.brand import RainVLogo, SeriesTitle, intro_animations
from rainv.components.full_program import CycleTimeline, FullPipelineView, IPCPanel, ProgramProgress
from rainv.components.instruction import InstrToken
from rainv.utils.storyboard import scene_plan
from rainv.utils.text import styled
from rainv.utils.timing import Timeline

EPISODE = "07"
DATA = Path(__file__).resolve().parents[3] / "data" / "t1_full_program.json"
EVENT = {
    0: "Busca inicial · quatro instruções entram na fila",
    1: "Quatro instruções independentes são emitidas",
    2: "RAW: a emissão cai para uma instrução",
    3: "Quatro aposentam juntas · forwarding da soma",
    4: "O prefixo pronto volta a ocupar as quatro lanes",
    5: "beq: previsão errada · mais jovens anuladas",
    6: "Execute vazio · recuperação, primeira bolha",
    7: "Execute vazio · recuperação, segunda bolha",
    8: "Caminho correto chega a Execute",
    9: "blt tomado: o preditor aprende o laço",
    10: "Execute vazio · Fetch segue o alvo previsto",
    11: "Execute vazio · emissão reinicia",
    12: "Corpo do laço volta a Execute",
    13: "blt tomado e previsto tomado: acerto",
    14: "Saída do laço: previsão errada",
    15: "Execute vazio · caminho correto em busca",
    16: "Execute vazio · parada do teste emitida",
    17: "jal x0, 0: correção na parada do teste",
    18: "A parada aposenta sem escrever registrador",
}

def later(delay, animation):
    return Succession(Wait(run_time=delay), animation) if delay else animation

class Ep07FullProgram(Scene):
    def construct(self):
        doc = json.loads(DATA.read_text(encoding="utf-8"))
        self.rows = doc["cycles"]
        if len(self.rows) != 19 or [r["cycle"] for r in self.rows] != list(range(19)):
            raise ValueError("T1 deve ter exatamente os ciclos 0–18")
        self.program = {p["pc"]: p["word"] for p in doc["program"] if p["pc"] <= 0x34}
        self.counts = []
        total = 0
        for row in self.rows:
            total += sum(row["retire"]["valid"])
            self.counts.append(total)
        if total != 17 or [r["cycle"] for r in self.rows if r["branch"]["mispredict"]] != [5, 9, 14, 17]:
            raise ValueError("T1 diverge do testbench")
        self.tl = Timeline(self, EPISODE, scene_plan(EPISODE))
        self.view = self.hud = None
        self._intro()
        self._program()
        self._cycles(3, 14, 30, range(0, 5))
        self._cycles(4, 30, 44, range(5, 9))
        self._cycles(5, 44, 62, range(9, 14))
        self._cycles(6, 62, 72, range(14, 19))
        self._metrics()
        self._outro()
        self.tl.save()

    def _intro(self):
        with self.tl.scene_block(1):
            logo = RainVLogo()
            title = SeriesTitle("EP 07 · Programa completo")
            falls, build = intro_animations(logo)
            self.tl.play(*[later(t, a) for t, a in falls],
                         *[later(.85, a) for a in build],
                         later(1, FadeIn(title, run_time=.4)), duration=1.75)
            self.tl.at(3.35)
            self.tl.play(FadeOut(VGroup(logo, title), run_time=.5), duration=.5)

    def _program(self):
        with self.tl.scene_block(2):
            title = styled("O programa T1", "scene_title").move_to([0, 2.95, 0])
            listing = ProgramProgress(self.program)
            note = styled("14 palavras · laço, dependências e desvios", "small", theme.TEXT_DIM)
            note.move_to([0, -2.8, 0])
            self.tl.play(FadeIn(title, run_time=.4), duration=.4)
            for i, lines in enumerate((listing[:4], listing[4:8], listing[8:])):
                self.tl.at(5 + i * 1.6)
                self.tl.play(*[later(j*.12, FadeIn(line, shift=np.array([0,-.12,0]), run_time=.32))
                               for j, line in enumerate(lines)], duration=.7)
            self.tl.at(10.3)
            self.tl.play(FadeIn(note, run_time=.3), duration=.3)
            self.tl.at(13.4)
            self.tl.play(FadeOut(VGroup(title, listing, note), run_time=.45), duration=.45)

    def _hud(self, c):
        track = CycleTimeline(c)
        event = styled(EVENT[c], "body", theme.TEXT)
        if event.width > 12.5:
            event.scale_to_fit_width(12.5)
        event.move_to([0, -3.08, 0])
        clock = styled(f"CICLO {c:02d} / 18", "code", theme.BRAND_CYAN).move_to([0, 3.35, 0])
        return VGroup(track, event, clock)

    def _event_motion(self, row, span):
        """All overlays belong to the cycle shown in the persistent pipeline."""
        if row["branch"]["mispredict"]:
            victims = [i for i, bit in enumerate(row["branch"]["kill_mask"]) if bit]
            comparison = styled("PREVISTO ≠ REAL", "mono_small", theme.SIG_BRANCH)
            comparison.move_to([0, 2.9, 0])
            redirect = styled(f"PC → 0x{row['branch']['target']:02X}", "code", theme.SIG_BRANCH)
            redirect.move_to([-3.3, -2, 0])
            self.tl.play(FadeIn(redirect, run_time=.18),
                         FadeIn(comparison, run_time=.18), duration=.2)
            self.tl.play(*[self.view.lanes[2][i].animate(run_time=.34)
                           .shift([0,-.2,0]).set_opacity(.1) for i in victims], duration=.34)
            self.tl.play(FadeOut(redirect, run_time=.12),
                         FadeOut(comparison, run_time=.12), duration=.12)
        elif row["cycle"] == 13:
            hit = styled("PREVISÃO CORRETA", "code", theme.SIG_FORWARD).move_to([0,-2,0])
            self.tl.play(FadeIn(hit, run_time=.2), duration=.2)
            self.tl.play(FadeOut(hit, run_time=.2), duration=.2)
        else:
            if any(row["issue"]["valid"]):
                lane = next(i for i, bit in enumerate(row["issue"]["valid"]) if bit)
                pc, start, finish, stage = row["window"]["pc"][lane], -1.7, 1.55, "issue"
            elif any(row["ex"]["valid"]):
                lane = next(i for i, bit in enumerate(row["ex"]["valid"]) if bit)
                pc, start, finish, stage = row["ex"]["pc"][lane], 1.55, 4.8, "exec"
            elif any(row["x_fetch"]["push"]):
                lane = next(i for i, bit in enumerate(row["x_fetch"]["push"]) if bit)
                pc, start, finish, stage = row["fetch"]["pc"]+4*lane, -4.95, -3.325, "fetch"
            else:
                pc = None
            if pc is not None:
                token = InstrToken(f"{pc:02X}", mode="cell", stage=stage,
                                   position=[start,-1.35,0])
                path = Line([start,-1.35,0], [finish,-1.35,0])
                self.tl.play(token.appear(run_time=.1), duration=.1)
                self.tl.play(MoveAlongPath(token,path,run_time=min(.4,span/5)),
                             duration=min(.4,span/5))
                self.tl.play(FadeOut(token,run_time=.1),duration=.1)
        f = row["x_forward"]
        if any(bit and row["issue"]["valid"][i]
               for key in ("hit_rs1", "hit_rs2") for i, bit in enumerate(f[key])):
            arrow = Line([1.55,2.38,0],[-1.7,2.38,0],color=theme.SIG_FORWARD,stroke_width=3)
            label = styled("FORWARD", "mono_small", theme.SIG_FORWARD).move_to([0,2.65,0])
            self.tl.play(Create(arrow, run_time=.22), FadeIn(label, run_time=.22), duration=.22)
            self.tl.play(FadeOut(arrow, run_time=.15), FadeOut(label, run_time=.15), duration=.15)

    def _cycles(self, number, start, end, cycles):
        cycles = list(cycles)
        span = (end-start)/len(cycles)
        with self.tl.scene_block(number):
            for i, c in enumerate(cycles):
                self.tl.at(start+i*span)
                row = self.rows[c]
                next_view = FullPipelineView(row,self.program,self.counts[c])
                next_hud = self._hud(c)
                if self.view is None:
                    for j, stage in enumerate(next_view.stages):
                        self.tl.play(FadeIn(stage, shift=np.array([0,-.15,0]), run_time=.2), duration=.2)
                        if j == 0:
                            self.tl.play(FadeIn(next_view.queue, run_time=.18), duration=.18)
                    self.tl.play(*[Create(a, run_time=.2) for a in next_view.connectors],
                                 FadeIn(next_view.lanes, run_time=.25),
                                 FadeIn(next_view.status, run_time=.25),
                                 FadeIn(next_hud, run_time=.25), duration=.25)
                    self.view, self.hud = next_view, next_hud
                else:
                    self.tl.play(Transform(self.view,next_view,run_time=.4),
                                 Transform(self.hud,next_hud,run_time=.4), duration=.4)
                self._event_motion(row,span)

    def _metrics(self):
        with self.tl.scene_block(7):
            self.tl.play(FadeOut(self.view,run_time=.5),FadeOut(self.hud,run_time=.5),duration=.5)
            title = styled("O resultado deste programa","scene_title").move_to([0,2.7,0])
            panel = IPCPanel(len(self.rows),self.counts[-1])
            self.tl.play(FadeIn(title,run_time=.35),duration=.35)
            for j,line in enumerate(panel):
                self.tl.at(74+j*1.7)
                self.tl.play(FadeIn(line,shift=np.array([0,-.18,0]),run_time=.45),duration=.45)
            self.metric_group = VGroup(title,panel)

    def _outro(self):
        with self.tl.scene_block(8):
            self.tl.play(FadeOut(self.metric_group,run_time=.45),duration=.45)
            logo=RainVLogo()
            summary=styled("Buscar · emitir · executar · aposentar","scene_title").move_to([0,-1,0])
            end=styled("Fim da série RAIN-V","body",theme.BRAND_CYAN).move_to([0,-1.8,0])
            falls,build=intro_animations(logo)
            self.tl.play(*[later(t*.45,a) for t,a in falls],
                         *[later(.35,a) for a in build],duration=1.15)
            self.tl.play(FadeIn(summary,run_time=.35),FadeIn(end,run_time=.35),duration=.35)
            self.tl.at(89.4)
            self.tl.play(FadeOut(VGroup(logo,summary,end),run_time=.5),duration=.5)
