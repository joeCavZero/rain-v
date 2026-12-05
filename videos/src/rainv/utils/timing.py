"""Linha do tempo em quadros para cenas Manim, com registro de tempos efetivos.

Problema que resolve: no Manim CE 0.22.1 uma animação de ``run_time`` *r*
gera ``len(np.arange(0, r, 1/fps))`` quadros e um ``wait`` estático gera
``int(d * fps)`` quadros — com ponto flutuante, ambos podem errar por um
quadro. A ``Timeline`` pede sempre durações a meio quadro de distância das
fronteiras (``(n-0,5)/fps`` em animações, ``(n+0,5)/fps`` em esperas
estáticas), conta os quadros que pediu e posiciona cada evento em tempo
**absoluto** (``at(t)``), corrigindo qualquer deriva.

Os tempos efetivos (quadros contados e ``renderer.time`` do Manim) de cada
cena vão para ``<media_dir>/timing/<episódio>_<largura>x<altura>.json``,
lido por ``tools/check_durations.py``.
"""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from rainv.utils.storyboard import ScenePlan

DEFAULT_TOLERANCE = 1.0  # s por cena (production-guide §6)


@dataclass
class SceneRecord:
    number: int
    title: str
    planned_start: float
    planned_end: float
    effective_start: float = 0.0
    effective_end: float = 0.0
    manim_start: float = 0.0
    manim_end: float = 0.0
    content_end: float = 0.0  # fim do último evento antes da espera final
    tolerance: float = DEFAULT_TOLERANCE
    late_events: list = field(default_factory=list)

    @property
    def planned_duration(self) -> float:
        return self.planned_end - self.planned_start

    @property
    def effective_duration(self) -> float:
        return self.effective_end - self.effective_start

    def verdict(self) -> str:
        if self.content_end > self.planned_end + 1e-9:
            return "longa"  # conteúdo passou do fim planejado
        if abs(self.effective_start - self.planned_start) > self.tolerance:
            return "fora_de_posicao"
        if self.effective_duration < self.planned_duration - self.tolerance:
            return "curta"
        if self.effective_duration > self.planned_duration + self.tolerance:
            return "longa"
        if self.late_events:
            return "eventos_atrasados"
        return "ok"


class Timeline:
    def __init__(self, scene, episode: str, plan: list[ScenePlan], fps: float | None = None):
        from manim import config

        self.scene = scene
        self.episode = episode
        self.plan = {p.number: p for p in plan}
        self.fps = float(fps or config.frame_rate)
        self.frames = 0
        self.records: list[SceneRecord] = []
        self._current: SceneRecord | None = None

    # ---- tempo ---------------------------------------------------------
    @property
    def now(self) -> float:
        return self.frames / self.fps

    def _n(self, seconds: float) -> int:
        return int(round(seconds * self.fps))

    def _wait_frames(self, n: int) -> None:
        if n <= 0:
            return
        sc = self.scene
        dynamic = sc.always_update_mobjects or any(m.has_time_based_updater() for m in sc.get_mobject_family_members())
        if dynamic:
            sc.wait((n - 0.5) / self.fps, frozen_frame=False)
        else:
            sc.wait((n + 0.5) / self.fps, frozen_frame=True)
        self.frames += n

    def at(self, t: float) -> None:
        """Avança (esperando) até o instante absoluto ``t``."""
        target = self._n(t)
        if target < self.frames:
            late = (self.frames - target) / self.fps
            if self._current is not None:
                self._current.late_events.append({"planned": t, "late_by": round(late, 4)})
            return
        self._wait_frames(target - self.frames)

    def wait(self, seconds: float) -> None:
        self._wait_frames(self._n(seconds))

    def play(self, *animations, duration: float | None = None) -> None:
        """Toca as animações juntas (cada uma com seu ``run_time``).

        A duração total é a maior delas (ou ``duration``), arredondada a
        quadros inteiros.
        """
        from manim import AnimationGroup

        animations = [a for a in animations if a is not None]
        group = AnimationGroup(*animations, lag_ratio=0)
        seconds = duration if duration is not None else group.run_time
        n = max(1, self._n(seconds))
        group.run_time = (n - 0.5) / self.fps
        # O Scene.play acrescentaria à cena o Group de TODOS os objetos
        # animados (desenhado por cima de tudo e nunca removido: blocos que
        # mudam de preenchimento passariam a cobrir os tokens). Em vez disso,
        # só o que realmente falta entra em cena, animação a animação.
        self._add_missing(group.animations)
        group.introducer = True
        self.scene.play(group)
        self.frames += n
        if self._current is not None:
            self._current.content_end = self.now

    def _add_missing(self, animations) -> None:
        from manim import AnimationGroup, Wait

        present = set(self.scene.get_mobject_family_members())

        def walk(anims):
            for a in anims:
                if isinstance(a, AnimationGroup):
                    yield from walk(a.animations)
                else:
                    yield a

        for leaf in walk(animations):
            if isinstance(leaf, Wait) or leaf.is_introducer() or leaf.mobject is None:
                continue
            if leaf.mobject in present:
                continue  # já em cena (direta ou indiretamente): mantém a ordem de desenho
            # Como o Scene.play faria com uma animação de topo: o grupo novo
            # absorve membros já em cena (para um FadeOut(a, b) removê-los).
            self.scene.add(leaf.mobject)
            present.update(leaf.mobject.get_family())

    # ---- cenas ---------------------------------------------------------
    @contextmanager
    def scene_block(self, number: int):
        plan = self.plan[number]
        self.at(plan.start)
        rec = SceneRecord(plan.number, plan.title, plan.start, plan.end)
        rec.effective_start = self.now
        rec.manim_start = float(self.scene.renderer.time)
        rec.content_end = self.now
        self._current = rec
        try:
            yield plan
        finally:
            self.at(plan.end)
            rec.effective_end = self.now
            rec.manim_end = float(self.scene.renderer.time)
            self.records.append(rec)
            self._current = None

    # ---- relatório -----------------------------------------------------
    def report(self) -> dict:
        from manim import config

        scenes = []
        for r in self.records:
            d = asdict(r)
            d.update(planned_duration=r.planned_duration, effective_duration=round(r.effective_duration, 4),
                     verdict=r.verdict())
            scenes.append(d)
        return {
            "episode": self.episode,
            "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "fps": self.fps,
            "resolution": [config.pixel_width, config.pixel_height],
            "frames": self.frames,
            "effective_total": self.frames / self.fps,
            "manim_total": float(self.scene.renderer.time),
            "scenes": scenes,
        }

    def save(self) -> Path | None:
        from manim import config

        if config.dry_run:
            return None
        out = Path(config.media_dir) / "timing" / f"ep{self.episode}_{config.pixel_width}x{config.pixel_height}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(self.report(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        return out


def check_plan(records: list[dict], total_expected: float, tolerance: float = DEFAULT_TOLERANCE) -> list[str]:
    """Problemas de uma lista de cenas (planejadas ou efetivas): lacunas,
    sobreposições, cenas fora da tolerância e total incorreto."""
    problems = []
    prev_end = 0.0
    for r in records:
        start, end = r["effective_start"], r["effective_end"]
        if start > prev_end + 1e-6:
            problems.append(f"Cena {r['number']}: lacuna de {start - prev_end:.3f} s antes do início")
        if start < prev_end - 1e-6:
            problems.append(f"Cena {r['number']}: sobreposição de {prev_end - start:.3f} s com a anterior")
        verdict = r.get("verdict", "ok")
        if verdict != "ok":
            problems.append(f"Cena {r['number']}: {verdict}")
        if abs((end - start) - (r["planned_end"] - r["planned_start"])) > tolerance:
            problems.append(f"Cena {r['number']}: duração {end - start:.3f} s, planejada {r['planned_end'] - r['planned_start']:.0f} s")
        prev_end = end
    if abs(prev_end - total_expected) > 1e-6:
        problems.append(f"total {prev_end:.3f} s, esperado {total_expected:.0f} s")
    return problems
