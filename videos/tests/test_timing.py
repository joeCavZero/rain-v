"""Timeline: contagem de quadros, posicionamento absoluto e veredito por cena."""

import pytest
from manim import Mobject, Wait

from rainv.utils.storyboard import ScenePlan
from rainv.utils.timing import SceneRecord, Timeline, check_plan


class FakeRenderer:
    time = 0.0


class FakeScene:
    """Reproduz a contagem de quadros do Manim 0.22.1 (CairoRenderer)."""

    def __init__(self, fps=30):
        self.fps = fps
        self.renderer = FakeRenderer()
        self.frames = 0
        self.always_update_mobjects = False
        self.mobjects = []

    def get_mobject_family_members(self):
        return []

    def add(self, *m):
        self.mobjects += m

    def wait(self, duration, frozen_frame=None):
        import numpy as np

        n = int(duration * self.fps) if frozen_frame else len(np.arange(0, duration, 1 / self.fps))
        self.frames += n
        self.renderer.time += duration

    def play(self, anim):
        import numpy as np

        self.frames += len(np.arange(0, anim.run_time, 1 / self.fps))
        self.renderer.time += anim.run_time


PLAN = [ScenePlan(1, "a", 0.0, 2.0), ScenePlan(2, "b", 2.0, 5.0)]


def test_frames_exact_and_absolute_positioning():
    sc = FakeScene()
    tl = Timeline(sc, "99", PLAN, fps=30)
    with tl.scene_block(1):
        tl.play(Wait(run_time=0.7))
        tl.at(1.3)
        tl.play(Wait(run_time=0.4))
    with tl.scene_block(2):
        tl.at(4.1)
        tl.play(Wait(run_time=1 / 3))
    assert sc.frames == tl.frames == 150
    r1, r2 = tl.records
    assert (r1.effective_start, r1.effective_end) == (0.0, 2.0)
    assert (r2.effective_start, r2.effective_end) == (2.0, 5.0)
    assert r1.content_end == pytest.approx(1.7)
    assert r1.verdict() == r2.verdict() == "ok"
    assert abs(sc.renderer.time - 5.0) < 0.5 / 30


def test_late_event_and_overlong_scene_detected():
    sc = FakeScene()
    tl = Timeline(sc, "99", PLAN, fps=30)
    with tl.scene_block(1):
        tl.play(Wait(run_time=1.5))
        tl.at(1.0)  # já passou: evento atrasado
        tl.play(Wait(run_time=1.0))  # termina em 2,5 > 2,0
    rec = tl.records[0]
    assert rec.late_events and rec.late_events[0]["planned"] == 1.0
    assert rec.verdict() == "longa"


@pytest.mark.parametrize("dur", [0.1, 0.5, 0.7, 1.0, 1 / 3, 2.9, 0.0333])
def test_play_frame_rounding(dur):
    sc = FakeScene()
    tl = Timeline(sc, "99", PLAN, fps=30)
    tl.play(Wait(run_time=dur))
    assert sc.frames == max(1, round(dur * 30))


def test_wait_static_and_dynamic():
    sc = FakeScene()
    tl = Timeline(sc, "99", PLAN, fps=30)
    tl.wait(1.0)
    sc.always_update_mobjects = True
    tl.wait(1.0)
    assert sc.frames == 60


def test_check_plan_reports_gap_overlap_total_and_verdict():
    recs = [
        {"number": 1, "effective_start": 0.0, "effective_end": 4.0, "planned_start": 0, "planned_end": 4},
        {"number": 2, "effective_start": 4.5, "effective_end": 10.0, "planned_start": 4, "planned_end": 14, "verdict": "curta"},
        {"number": 3, "effective_start": 9.0, "effective_end": 20.0, "planned_start": 14, "planned_end": 26},
    ]
    problems = "\n".join(check_plan(recs, 90.0))
    assert "lacuna" in problems and "sobreposição" in problems and "curta" in problems and "total" in problems


def test_scene_record_verdicts():
    r = SceneRecord(1, "x", 0, 10, effective_start=0, effective_end=8, content_end=8)
    assert r.verdict() == "curta"
    r = SceneRecord(1, "x", 0, 10, effective_start=2, effective_end=12, content_end=12)
    assert r.verdict() in ("fora_de_posicao", "longa")
