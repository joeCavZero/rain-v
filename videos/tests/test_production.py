"""Manifesto, CLI produce.py e scripts auxiliares (MP4s sintéticos gerados pelo FFmpeg)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from rainv.production import contact, durations, manifest, media, pipeline, report
from rainv.utils.storyboard import scene_plan

TOOLS = Path(__file__).resolve().parents[1] / "tools"


def run_tool(script, *args, cwd="/"):
    return subprocess.run([sys.executable, str(TOOLS / script), *args], capture_output=True, text=True, cwd=cwd,
                          check=False)


@pytest.fixture(scope="module")
def man():
    return manifest.load()


@pytest.fixture(scope="module")
def tiny_video(tmp_path_factory):
    """2 s, 30 fps, 64×36 (h264) — gerado pelo FFmpeg, sem Manim."""
    out = tmp_path_factory.mktemp("v") / "tiny.mp4"
    subprocess.run([media.require("ffmpeg"), "-v", "error", "-f", "lavfi", "-i", "testsrc=size=64x36:rate=30:duration=2",
                    "-pix_fmt", "yuv420p", "-c:v", "libx264", str(out)], check=True)
    return out


# ---- manifesto -------------------------------------------------------------------
def test_manifest_has_seven_real_episodes(man):
    assert list(man.episodes) == [f"{i:02d}" for i in range(1, 8)]
    for ep in man.episodes.values():
        assert manifest.storyboard_title(ep.storyboard_path) == ep.title
        assert ep.g4 == "pendente"  # nenhum G4 aprovado automaticamente


def test_only_ep01_to_ep05_renderable(man):
    ok = {k: e.renderable()[0] for k, e in man.episodes.items()}
    assert ok == {"01": True, "02": True, "03": True, "04": True, "05": True, **{f"{i:02d}": False for i in range(6, 8)}}
    assert "não implementado" in man.get("06").renderable()[1]


def test_manifest_validation_catches_errors():
    doc = {"episodes": {"01": {"title": "x", "storyboard": "nao/existe.md", "status": "implementado", "g3": "talvez",
                               "g4": "pendente", "duration_s": 90, "extra": 1}}}
    errs = "\n".join(manifest.validate(doc))
    assert "g3 deve ser" in errs and "module e scene_class" in errs and "desconhecido 'extra'" in errs
    assert "não existe" in errs
    assert manifest.validate({}) == ["seção [episodes] ausente ou vazia"]


def test_renderable_requires_g3():
    ep = manifest.Episode("09", "t", "s", "implementado", "pendente", "pendente", 90, module="m", scene_class="C")
    assert ep.renderable() == (False, "EP09 sem aprovação G3 (g3: pendente)")


def test_output_paths(man):
    ep = man.get(1)
    assert ep.output(manifest.PRESETS["preview"]).relative_to(manifest.VIDEOS).as_posix() == "renders/previews/rainv_ep01_preview.mp4"
    assert ep.output(manifest.PRESETS["final"]).relative_to(manifest.VIDEOS).as_posix() == "renders/final/rainv_ep01_final.mp4"
    assert manifest.PRESETS["preview"].resolution == "854x480" and manifest.PRESETS["final"].fps == 30


@pytest.mark.parametrize("raw,norm", [("1", "01"), ("01", "01"), ("EP07", "07"), (7, "07")])
def test_normalize_number(raw, norm):
    assert manifest.normalize_number(raw) == norm


# ---- CLI ---------------------------------------------------------------------------
def test_cli_list_from_any_directory(tmp_path):
    r = run_tool("produce.py", "list", cwd=tmp_path)
    assert r.returncode == 0
    assert "RAIN-V: quatro instruções por ciclo" in r.stdout and "Um programa completo, ciclo a ciclo" in r.stdout


def test_cli_refuses_unimplemented_episode(tmp_path):
    r = run_tool("produce.py", "preview", "06", cwd=tmp_path)
    assert r.returncode == 1 and "não implementado" in r.stderr and "nada foi renderizado" in r.stderr


def test_cli_unknown_episode_is_usage_error(tmp_path):
    r = run_tool("produce.py", "validate", "99", cwd=tmp_path)
    assert r.returncode == 2 and "não existe no manifesto" in r.stderr


def test_cli_status_and_help(tmp_path):
    assert run_tool("produce.py", "status", "02", cwd=tmp_path).returncode == 0
    r = run_tool("produce.py", "--help", cwd=tmp_path)
    assert r.returncode == 0 and "render-all" in r.stdout


def test_render_all_skips_planned_and_reports(monkeypatch, capsys):
    """Sem nenhum episódio renderizável: nada é renderizado e o motivo é listado."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("produce", TOOLS / "produce.py")
    produce = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(produce)
    real = manifest.load()
    for ep in real.episodes.values():
        ep.status, ep.module, ep.scene_class = "planejado", None, None
    monkeypatch.setattr(produce, "_load", lambda: real)
    monkeypatch.setattr(pipeline, "render", lambda *a, **k: pytest.fail("não deveria renderizar"))
    assert produce.main(["render-all"]) == 1
    out = capsys.readouterr().out
    assert out.count("ignorado") == 7 and "EP02 ignorado: EP02 não implementado" in out


def test_shell_true_never_used():
    for f in list(TOOLS.glob("*.py")) + list((TOOLS.parent / "src/rainv/production").glob("*.py")):
        code = [l for l in f.read_text(encoding="utf-8").splitlines() if "subprocess" in l or "run(" in l]
        assert not any("shell=True" in l for l in code), f.name


# ---- mídia -------------------------------------------------------------------------
def test_probe_and_check(tiny_video):
    info = media.probe(tiny_video)
    assert (info.width, info.height, info.fps, info.frames) == (64, 36, "30/1", 60)
    assert media.check(info, 64, 36, 30, 2.0) == []
    probs = "\n".join(media.check(info, 1920, 1080, 30, 90.0))
    assert "resolução" in probs and "quadros" in probs and "duração" in probs
    assert media.decode_errors(tiny_video) == []


def test_probe_missing_and_corrupt(tmp_path):
    with pytest.raises(media.MediaError):
        media.probe(tmp_path / "nada.mp4")
    bad = tmp_path / "bad.mp4"
    bad.write_bytes(b"\x00" * 1000)
    with pytest.raises(media.MediaError):
        media.probe(bad)


# ---- durações ----------------------------------------------------------------------
STORY = """# EP 99 — Teste
### Cena 1 — A (00:00–00:01, 1 s)
### Cena 2 — B (00:01–00:02, 1 s)
"""


def _timing(frames=60, shift=0.0, late=False):
    scenes = [
        {"number": 1, "title": "A", "planned_start": 0.0, "planned_end": 1.0, "effective_start": 0.0,
         "effective_end": 1.0 + shift, "manim_start": 0.0, "manim_end": 1.0 + shift, "content_end": 0.9,
         "late_events": [{"planned": 0.5, "late_by": 0.1}] if late else [], "verdict": "ok"},
        {"number": 2, "title": "B", "planned_start": 1.0, "planned_end": 2.0, "effective_start": 1.0 + shift,
         "effective_end": 2.0, "manim_start": 1.0 + shift, "manim_end": 2.0, "content_end": 2.0, "late_events": [],
         "verdict": "ok"},
    ]
    return {"frames": frames, "effective_total": frames / 30, "manim_total": frames / 30, "fps": 30.0,
            "resolution": [64, 36], "generated": "x", "scenes": scenes}


def test_durations_ok_with_matching_render(tmp_path, tiny_video):
    sb = tmp_path / "99-t.md"
    sb.write_text(STORY, encoding="utf-8")
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps(_timing()), encoding="utf-8")
    rep = durations.build("99", 2.0, tj, tiny_video, 30, 64, 36, storyboard=sb)
    assert rep.ok, rep.problems
    text = durations.render_text(rep)
    assert "OK — nenhuma divergência" in text and "MP4 medido: 2.000 s, 60 quadros" in text


def test_durations_detects_divergences(tmp_path, tiny_video):
    sb = tmp_path / "99-t.md"
    sb.write_text(STORY, encoding="utf-8")
    tj = tmp_path / "t.json"
    tj.write_text(json.dumps(_timing(frames=59, shift=0.2, late=True)), encoding="utf-8")
    rep = durations.build("99", 2.0, tj, tiny_video, 30, 1920, 1080, storyboard=sb)
    probs = "\n".join(rep.problems)
    assert "atrasado" in probs and "59 quadros contados" in probs and "MP4: resolução" in probs
    assert "FALHOU" in durations.render_text(rep)


def test_durations_missing_timing(tmp_path):
    sb = tmp_path / "99-t.md"
    sb.write_text(STORY, encoding="utf-8")
    rep = durations.build("99", 2.0, tmp_path / "nao.json", None, storyboard=sb)
    assert any("não encontrado" in p for p in rep.problems)


def test_check_durations_tool_plan_only(tmp_path):
    r = run_tool("check_durations.py", "01", "--plan-only", cwd=tmp_path)
    assert r.returncode == 0 and "Total planejado: 90.000 s" in r.stdout


# ---- folha de contato ---------------------------------------------------------------
def test_contact_shots_follow_spec_times(repo_dir):
    spec = repo_dir / "docs/videos/episodes/01-overview-visual.md"
    shots = contact.shots_for("01", spec)
    times = [s.t for s in shots]
    assert times == sorted(times) and len(shots) > 30
    gaps = {round(b - a, 2) for a, b in zip(times, times[1:])}
    assert len(gaps) > 5  # não é espaçamento uniforme
    plan = {p.number: p for p in scene_plan("01")}
    assert all(plan[s.scene].start <= s.t < plan[s.scene].end for s in shots)


def test_contact_sheet_png(tmp_path, tiny_video):
    from PIL import Image

    shots = [contact.Shot(0.2, 1, "a"), contact.Shot(1.5, 2, "b")]
    out = contact.build_sheet(tiny_video, shots, tmp_path / "s.png", "teste", thumb_w=64, cols=2)
    assert Image.open(out).size[0] == 10 + 2 * (64 + 10)


def test_contact_sheet_tool_list(tmp_path):
    r = run_tool("contact_sheet.py", "01", "--list", cwd=tmp_path)
    assert r.returncode == 0 and "cena 8" in r.stdout


# ---- relatório -----------------------------------------------------------------------
def test_report_never_approves_g4(tmp_path, tiny_video, man):
    ep = man.get(1)
    rep = durations.DurationReport("01", 90.0)
    r = report.build(ep, manifest.PRESETS["final"], tiny_video, rep, [], None)
    assert r["estado_g4"] == "G4 PENDENTE DE REVISÃO" and r["g4"] == "pendente"
    md = report.to_markdown(r)
    assert "G4 PENDENTE DE REVISÃO" in md and "APROVADO" not in md
    assert r["ambiente"]["manim"] == "0.22.1" and r["video"]["frames"] == 60
    report.write(r, tmp_path / "r.json", tmp_path / "r.md")
    assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))["episodio"] == "01"


def test_production_report_tool_without_mp4_fails(tmp_path, monkeypatch):
    r = run_tool("production_report.py", "06", cwd=tmp_path)
    assert r.returncode == 1 and "MP4 não encontrado" in r.stderr


# ---- MP4s do EP01 (só se já renderizados) --------------------------------------------
@pytest.mark.parametrize("preset_name", ["preview", "final"])
def test_ep01_rendered_mp4_conforms(man, preset_name):
    ep, preset = man.get(1), manifest.PRESETS[preset_name]
    if not ep.output(preset).is_file():
        pytest.skip(f"{ep.output(preset).name} ainda não renderizado")
    rep, errors = pipeline.validate(ep, preset, decode=False)
    assert rep.ok, rep.problems
    m = rep.measured
    assert (m["width"], m["height"], m["fps"], m["frames"]) == (preset.width, preset.height, "30/1", 2700)
    assert abs(m["duration"] - 90.0) < 1 / 60
