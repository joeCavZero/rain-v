"""Comparação de tempos: planejado (roteiro) × produzido (Manim) × medido (MP4).

* **Planejado:** cenas do roteiro (``### Cena N — título (MM:SS–MM:SS, X s)``).
* **Produzido:** JSON gravado pela ``Timeline`` durante o render — quadros
  contados (efetivo) e ``renderer.time`` do Manim.
* **Medido:** ffprobe no MP4 (duração do contêiner, quadros decodificados).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from rainv.utils.storyboard import scene_plan
from rainv.utils.timing import DEFAULT_TOLERANCE, check_plan

from . import media


@dataclass
class DurationReport:
    episode: str
    planned_total: float
    rows: list[dict] = field(default_factory=list)
    produced: dict | None = None  # resumo do JSON de tempos
    measured: dict | None = None  # MediaInfo
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems

    def as_dict(self) -> dict:
        return {"episode": self.episode, "planned_total": self.planned_total, "rows": self.rows,
                "produced": self.produced, "measured": self.measured, "problems": self.problems,
                "ok": self.ok}


def plan_problems(plan, total_expected: float) -> list[str]:
    """Lacunas/sobreposições/total no próprio roteiro."""
    records = [{"number": p.number, "effective_start": p.start, "effective_end": p.end,
                "planned_start": p.start, "planned_end": p.end} for p in plan]
    return [f"roteiro: {m}" for m in check_plan(records, total_expected)]


def build(episode: str, total_expected: float, timing_json: Path | None = None, video: Path | None = None,
          fps: int = 30, width: int | None = None, height: int | None = None,
          tolerance: float = DEFAULT_TOLERANCE, storyboard: Path | None = None) -> DurationReport:
    plan = scene_plan(episode, storyboard)
    rep = DurationReport(episode, total_expected)
    rep.problems += plan_problems(plan, total_expected)
    timing = None
    if timing_json is not None:
        if not Path(timing_json).is_file():
            rep.problems.append(f"JSON de tempos não encontrado: {timing_json} (renderize antes)")
        else:
            timing = json.loads(Path(timing_json).read_text(encoding="utf-8"))
            rep.produced = {k: timing[k] for k in ("frames", "effective_total", "manim_total", "fps", "resolution", "generated")}
            if timing.get("fps") != fps:
                rep.problems.append(f"tempos gravados a {timing.get('fps')} fps, esperado {fps}")
    by_number = {s["number"]: s for s in (timing or {}).get("scenes", [])}
    for p in plan:
        row = {"scene": p.number, "title": p.title, "planned_start": p.start, "planned_end": p.end,
               "planned_duration": p.duration, "tolerance": tolerance}
        s = by_number.get(p.number)
        if timing is not None and s is None:
            rep.problems.append(f"Cena {p.number}: ausente no render")
        if s is not None:
            row.update(effective_start=s["effective_start"], effective_end=s["effective_end"],
                       effective_duration=round(s["effective_end"] - s["effective_start"], 4),
                       manim_start=round(s["manim_start"], 4), manim_end=round(s["manim_end"], 4),
                       content_end=s["content_end"], late_events=s.get("late_events", []))
            if (s["planned_start"], s["planned_end"]) != (p.start, p.end):
                rep.problems.append(f"Cena {p.number}: render usou plano {s['planned_start']}–{s['planned_end']}, "
                                    f"roteiro diz {p.start}–{p.end} (roteiro mudou? renderize de novo)")
            # Manim × quadros contados: divergência > meio quadro indica erro de contagem
            for a, b in (("start", "manim_start"), ("end", "manim_end")):
                if abs(s[f"effective_{a}"] - s[b]) > 0.5 / fps:
                    rep.problems.append(f"Cena {p.number}: tempo do Manim ({s[b]:.4f} s) diverge dos quadros contados "
                                        f"({s[f'effective_{a}']:.4f} s)")
            row["result"] = "ok"
        rows_problems = []
        if s is not None:
            eff_d = s["effective_end"] - s["effective_start"]
            if s["content_end"] > p.end + 1e-9:
                rows_problems.append("longa (conteúdo passa do fim)")
            if abs(s["effective_start"] - p.start) > tolerance:
                rows_problems.append("fora de posição")
            if eff_d < p.duration - tolerance:
                rows_problems.append("curta")
            if eff_d > p.duration + tolerance:
                rows_problems.append("longa")
            if s.get("late_events"):
                rows_problems.append(f"{len(s['late_events'])} evento(s) atrasado(s)")
            row["result"] = "; ".join(rows_problems) or "ok"
            rep.problems += [f"Cena {p.number}: {m}" for m in rows_problems]
        rep.rows.append(row)
    if timing is not None:
        records = [s for s in timing["scenes"]]
        for m in check_plan(records, total_expected, tolerance):
            if "lacuna" in m or "sobreposição" in m or m.startswith("total"):
                rep.problems.append(f"render: {m}")
        if timing["frames"] != round(total_expected * fps):
            rep.problems.append(f"render: {timing['frames']} quadros contados, esperados {round(total_expected * fps)}")
        if abs(timing["manim_total"] - total_expected) > 0.5 / fps:
            rep.problems.append(f"render: tempo total do Manim {timing['manim_total']:.4f} s, esperado {total_expected} s")
        if width and height and timing.get("resolution") != [width, height]:
            rep.problems.append(f"render: tempos gravados em {timing.get('resolution')}, esperado {[width, height]}")
    if video is not None:
        try:
            info = media.probe(Path(video))
            rep.measured = info.as_dict()
            rep.problems += [f"MP4: {m}" for m in media.check(info, width or info.width, height or info.height,
                                                               fps, total_expected)]
        except media.MediaError as exc:
            rep.problems.append(f"MP4: {exc}")
    return rep


def _fmt(v, digits=2):
    return "—" if v is None else f"{v:.{digits}f}"


def render_text(rep: DurationReport) -> str:
    lines = [f"Tempos do EP{rep.episode} — planejado (roteiro) × efetivo (quadros) × Manim × MP4", ""]
    head = f"{'cena':>4}  {'plan. início':>12} {'plan. fim':>9} {'plan. dur':>9}  {'efet. início':>12} {'efet. fim':>9} " \
           f"{'efet. dur':>9}  {'manim fim':>9}  {'tol':>4}  resultado"
    lines += [head, "-" * len(head)]
    for r in rep.rows:
        lines.append(f"{r['scene']:>4}  {_fmt(r['planned_start']):>12} {_fmt(r['planned_end']):>9} {_fmt(r['planned_duration']):>9}  "
                     f"{_fmt(r.get('effective_start')):>12} {_fmt(r.get('effective_end')):>9} {_fmt(r.get('effective_duration')):>9}  "
                     f"{_fmt(r.get('manim_end'), 4):>9}  {_fmt(r['tolerance'], 1):>4}  {r.get('result', 'sem render')}")
    lines.append("")
    lines.append(f"Total planejado: {rep.planned_total:.3f} s")
    if rep.produced:
        p = rep.produced
        lines.append(f"Total produzido: {p['effective_total']:.3f} s ({p['frames']} quadros contados a {p['fps']:g} fps); "
                     f"Manim: {p['manim_total']:.4f} s")
    else:
        lines.append("Total produzido: — (sem JSON de tempos)")
    if rep.measured:
        m = rep.measured
        lines.append(f"MP4 medido: {m['duration']:.3f} s, {m['frames']} quadros, {m['fps']} fps, {m['width']}×{m['height']}, "
                     f"{m['codec']}/{m['pix_fmt']}")
    else:
        lines.append("MP4 medido: — (sem arquivo)")
    lines.append("")
    if rep.problems:
        lines.append(f"FALHOU — {len(rep.problems)} divergência(s):")
        lines += [f"  • {p}" for p in rep.problems]
    else:
        lines.append("OK — nenhuma divergência.")
    return "\n".join(lines)
