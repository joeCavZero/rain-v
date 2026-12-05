"""Etapas de produção usadas por ``tools/produce.py`` e pelos scripts auxiliares."""

from __future__ import annotations

import importlib
import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import contact, durations, media, report
from .manifest import MEDIA, REPO, VIDEOS, Episode, Manifest, Preset, PRESETS

PINNED_MANIM = "0.22.1"
PYTHON_SERIES = (3, 12)


class ProductionError(RuntimeError):
    pass


@dataclass
class Check:
    name: str
    ok: bool
    detail: str
    blocking: bool = True


@dataclass
class StepResult:
    ok: bool
    messages: list[str] = field(default_factory=list)
    outputs: dict[str, Path] = field(default_factory=dict)


# ---------------------------------------------------------------- ambiente
def subprocess_env() -> dict:
    env = dict(os.environ)
    src = str(VIDEOS / "src")
    env["PYTHONPATH"] = src + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
    return env


def fonts_check() -> Check:
    from rainv.fonts import resolve_fonts

    choices = resolve_fonts()
    bad = [f"{c.preferred} → {c.used or 'nenhuma'}" for c in choices.values() if c.is_fallback]
    if bad:
        return Check("fontes oficiais", False, "substituição: " + ", ".join(bad) + " (render final proibido)")
    return Check("fontes oficiais", True, ", ".join(c.used for c in choices.values()))


def doctor(manifest: Manifest) -> list[Check]:
    checks: list[Check] = []
    v = sys.version_info
    checks.append(Check("Python", (v.major, v.minor) == PYTHON_SERIES,
                        f"{v.major}.{v.minor}.{v.micro} ({sys.executable})"))
    try:
        import manim

        checks.append(Check("Manim Community", manim.__version__ == PINNED_MANIM,
                            f"{manim.__version__} (fixado: {PINNED_MANIM})"))
    except ImportError as exc:
        checks.append(Check("Manim Community", False, f"não importável ({exc}); use videos/.venv/bin/python"))
    for tool in ("ffmpeg", "ffprobe"):
        path = shutil.which(tool)
        checks.append(Check(tool, bool(path), path or "não encontrado no PATH"))
    try:
        import PIL

        checks.append(Check("Pillow", True, PIL.__version__))
    except ImportError:
        checks.append(Check("Pillow", False, "não importável (vem com o Manim)"))
    try:
        checks.append(fonts_check())
    except Exception as exc:  # manimpango ausente etc.
        checks.append(Check("fontes oficiais", False, f"não foi possível consultar: {exc}"))
    checks.append(Check("manim.cfg", (VIDEOS / "manim.cfg").is_file(), str(VIDEOS / "manim.cfg")))
    try:
        import scipy

        checks.append(Check("SciPy (áudio)", True, scipy.__version__))
    except ImportError:
        checks.append(Check("SciPy (áudio)", False, "não importável (vem com o Manim)"))
    checks.append(Check("manifesto", True, f"{len(manifest.episodes)} episódios em {manifest.path.name}"))
    for ep in manifest.episodes.values():
        ok, why = ep.renderable()
        if not ok:
            checks.append(Check(f"{ep.label}", True, f"não renderizável: {why}", blocking=False))
            continue
        try:
            mod = importlib.import_module(ep.module)
            getattr(mod, ep.scene_class)
            checks.append(Check(f"{ep.label} cena", True, f"{ep.module}.{ep.scene_class}"))
        except Exception as exc:
            checks.append(Check(f"{ep.label} cena", False, f"{ep.module}.{ep.scene_class}: {exc}"))
        if ep.audio:
            checks += audio_checks(ep)
        for d in ep.data:
            p = REPO / d
            if p.suffix == ".json" and p.is_file():
                try:
                    doc = json.loads(p.read_text(encoding="utf-8"))
                    if doc.get("format") == "rainv-trace":
                        from rainv.trace import Trace

                        Trace(doc)
                    checks.append(Check(f"{ep.label} dado", True, d))
                except Exception as exc:
                    checks.append(Check(f"{ep.label} dado", False, f"{d}: {exc}"))
            else:
                checks.append(Check(f"{ep.label} dado", p.is_file(), d))
    try:
        (VIDEOS / "renders").mkdir(exist_ok=True)
        probe = VIDEOS / "renders" / ".doctor"
        probe.write_text("ok")
        probe.unlink()
        checks.append(Check("renders/ gravável", True, str(VIDEOS / "renders")))
    except OSError as exc:
        checks.append(Check("renders/ gravável", False, str(exc)))
    return checks


# ---------------------------------------------------------------- áudio
def audio_checks(ep: Episode) -> list[Check]:
    """Piper, modelo de voz, falas atualizadas e encaixadas (para o ``doctor``)."""
    from rainv.audio import narration, tts
    from rainv.utils.storyboard import scene_plan

    out = []
    try:
        out.append(Check("piper-tts", True, tts.piper_version()))
    except Exception as exc:
        out.append(Check("piper-tts", False, f"não instalado ({exc}); só é preciso para regerar falas", blocking=False))
    try:
        script = narration.load(ep.audio_path)
    except narration.NarrationError as exc:
        return out + [Check(f"{ep.label} áudio", False, str(exc))]
    from rainv.audio import providers

    v = script.voice
    probs = providers.get(v.engine).problems(script.spec(script.lines[0]))
    out.append(Check(f"{ep.label} voz", not probs,
                     f"{v.engine} · {v.voice or v.model} ("
                     + ("presente" if not probs else "; ".join(probs)) + "; só para regerar falas)", blocking=False))
    takes = narration.load_takes(script)
    old = narration.stale(script, takes)
    out.append(Check(f"{ep.label} falas", not old, "todas atualizadas" if not old else
                     "desatualizadas/ausentes: " + ", ".join(ln.id for ln in old) + f" (produce.py narration {ep.number})"))
    probs = narration.fit_problems(script, narration.durations(script, takes), scene_plan(ep.number, ep.storyboard_path))
    out.append(Check(f"{ep.label} encaixe das falas", not probs, "ok" if not probs else "; ".join(probs[:3])))
    return out


def narration_step(ep: Episode, only: list[str] | None = None, force: bool = False, download: bool = False,
                   log=print, allow_paid: bool | None = None) -> StepResult:
    """Gera/atualiza as falas, confere o encaixe e reescreve a tabela do documento."""
    from rainv.audio import narration, tts
    from rainv.utils.storyboard import scene_plan

    if not ep.audio:
        raise ProductionError(f"{ep.label} não tem áudio configurado no manifesto (campo 'audio')")
    script = narration.load(ep.audio_path)
    takes = narration.load_takes(script)
    todo = only or ([ln.id for ln in script.lines] if force else [ln.id for ln in narration.stale(script, takes)])
    from rainv.audio import providers

    provider = providers.get(script.voice.engine, allow_paid=allow_paid)
    if script.voice.engine == "piper":
        onnx, _ = tts.model_files(script.voice.model)
        if todo and not onnx.is_file():  # o modelo só é preciso para gerar falas
            if not download:
                raise ProductionError(f"modelo de voz {script.voice.model} ausente em {tts.MODELS}; para baixá-lo "
                                      f"(~63 MB, rhasspy/piper-voices): produce.py narration {ep.number} --baixar-voz")
            log(f"Baixando o modelo de voz {script.voice.model} para {tts.MODELS}…")
            tts.download_model(script.voice.model)
    if todo:
        probs = provider.problems(script.spec(script.lines[0]))
        if probs:
            raise ProductionError(f"{script.voice.engine} indisponível: " + "; ".join(probs))
    v = script.voice
    log(f"Narração {ep.label}: {len(todo)} fala(s) a gerar ({v.engine}, {v.voice or v.model})"
        if todo else f"Narração {ep.label}: todas as {len(script.lines)} falas já estão atualizadas (nada regerado)")
    if todo:
        try:
            takes = narration.generate(script, only=only, force=force and not only, log=log, provider=provider)
        except (narration.NarrationError, providers.ProviderError) as err:
            raise ProductionError(str(err)) from err
    durs = narration.durations(script, takes)
    probs = narration.fit_problems(script, durs, scene_plan(ep.number, ep.storyboard_path))
    if narration.update_doc(script, durs):
        log(f"Tabela atualizada em {script.doc}")
    total = sum(durs.values())
    msgs = [f"{len(script.lines)} falas, {total:.1f} s de fala"] + probs
    return StepResult(not probs, msgs, {"takes": script.takes_path})


def build_mix(ep: Episode, log=print) -> tuple[Path, dict]:
    """Mixagem narração + trilha → ``renders/audio/rainv_epNN_mix.wav`` (+ ``_mix.json``)."""
    from rainv.audio import mixing, narration
    from rainv.utils.storyboard import scene_plan

    script = narration.load(ep.audio_path)
    takes = narration.load_takes(script)
    old = narration.stale(script, takes)
    if old:
        raise ProductionError(f"falas desatualizadas ou ausentes ({', '.join(ln.id for ln in old)}); "
                              f"rode primeiro: produce.py narration {ep.number}")
    plan = scene_plan(ep.number, ep.storyboard_path)
    probs = narration.fit_problems(script, narration.durations(script, takes), plan)
    if probs:
        raise ProductionError("falas não cabem nas janelas: " + "; ".join(probs))
    out = ep.mix_output()
    log(f"Mixando {ep.label} (narração + trilha)…")
    rep = mixing.mix(script, takes, plan, float(ep.duration_s), out)
    info = rep.as_dict()
    info["takes"] = {i: {"sha256": r["sha256"], "duration": r["duration"], "text": r["text"]}
                     for i, r in takes["lines"].items()}
    info["voice"] = {"engine": takes.get("engine"), "piper_tts": takes.get("piper_tts"), "model": takes.get("model"),
                     "model_sha256": takes.get("model_sha256"), **narration.summary(script, takes)["voice"]}
    info["lexicon"] = script.lexicon.as_dict(script.voice.engine)
    info["mix_sha256"] = media.sha256(out)
    json_out = ep.mix_output(".json")
    json_out.write_text(json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    f = rep.final
    log(f"Mix: {out} · {f.integrated:.1f} LUFS · pico {f.true_peak:.1f} dBTP · "
        f"fala {rep.speech_minus_music_db:.1f} dB acima da trilha")
    return out, info


def attach_audio(ep: Episode, preset: Preset, log=print) -> Path:
    """Junta o vídeo mudo do último render com a mixagem (sem renderizar de novo)."""
    from rainv.audio import mixing

    silent = ep.silent_output(preset)
    if not silent.is_file():
        raise ProductionError(f"vídeo mudo não encontrado ({silent}); rode 'produce.py "
                              f"{'preview' if preset.name == 'preview' else 'render'} {ep.number}'")
    mix, _ = build_mix(ep, log)
    out = mixing.mux(silent, mix, ep.output(preset))
    log(f"MP4 com áudio: {out}")
    return out


# ---------------------------------------------------------------- render
def require_renderable(ep: Episode) -> None:
    ok, why = ep.renderable()
    if not ok:
        raise ProductionError(f"{why} — nada foi renderizado")


def render(ep: Episode, preset: Preset, log=print) -> StepResult:
    require_renderable(ep)
    if ep.audio:  # falha cedo, antes de gastar o render do Manim
        bad = [c for c in audio_checks(ep) if not c.ok and c.blocking]
        if bad:
            raise ProductionError("áudio não está pronto: " + "; ".join(f"{c.name}: {c.detail}" for c in bad))
    if preset.name == "final":
        fc = fonts_check()
        if not fc.ok:
            raise ProductionError(f"render final recusado: {fc.detail}")
    out = ep.output(preset)
    name = out.stem
    cmd = [sys.executable, "-m", "manim", "render", "--disable_caching", "--progress_bar", "none",
           "-r", f"{preset.width},{preset.height}", "--fps", str(preset.fps), "--media_dir", str(MEDIA),
           "-o", name, str(ep.module_file()), ep.scene_class]
    timing = ep.timing_file(preset)
    if timing.exists():
        timing.unlink()
    log(f"Renderizando {ep.label} ({preset.name}, {preset.resolution} @ {preset.fps} fps)…")
    t0 = time.monotonic()
    res = subprocess.run(cmd, cwd=VIDEOS, env=subprocess_env(), capture_output=True, text=True, check=False)
    elapsed = time.monotonic() - t0
    if res.returncode != 0:
        tail = "\n".join((res.stdout + res.stderr).splitlines()[-25:])
        raise ProductionError(f"Manim falhou (código {res.returncode}) após {elapsed:.0f} s:\n{tail}")
    module_stem = ep.module.rsplit(".", 1)[-1]
    produced = MEDIA / "videos" / module_stem / f"{preset.height}p{preset.fps}" / f"{name}.mp4"
    if not produced.is_file():
        raise ProductionError(f"Manim terminou mas o arquivo esperado não existe: {produced}")
    out.parent.mkdir(parents=True, exist_ok=True)
    if ep.audio:
        silent = ep.silent_output(preset)
        silent.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(produced), silent)
        attach_audio(ep, preset, log)
    else:
        shutil.move(str(produced), out)
    if not timing.is_file():
        raise ProductionError(f"render sem JSON de tempos ({timing}); a cena usa rainv.utils.timing.Timeline?")
    timing_out = ep.output(preset, ".timing.json")
    shutil.copyfile(timing, timing_out)
    log(f"MP4: {out} ({elapsed:.0f} s de render)")
    return StepResult(True, [f"render em {elapsed:.0f} s"], {"video": out, "timing": timing_out})


# ---------------------------------------------------------------- validação
def validate(ep: Episode, preset: Preset, decode: bool = True) -> tuple[durations.DurationReport, list[str]]:
    video = ep.output(preset)
    timing = ep.output(preset, ".timing.json")
    rep = durations.build(ep.number, float(ep.duration_s), timing_json=timing,
                          video=video if video.is_file() else None, fps=preset.fps,
                          width=preset.width, height=preset.height, storyboard=ep.storyboard_path)
    if not video.is_file():
        rep.problems.append(f"MP4: não encontrado ({video}); rode 'produce.py {'preview' if preset.name == 'preview' else 'render'} {ep.number}'")
    errors = media.decode_errors(video) if (decode and video.is_file()) else []
    if errors:
        rep.problems.append(f"MP4: {len(errors)} erro(s) de decodificação")
    if ep.audio and video.is_file():
        rep.problems += [f"áudio: {p}" for p in audio_problems(ep, video)]
    return rep, errors


AUDIO_CODEC, AUDIO_RATE, AUDIO_CHANNELS = "aac", 48_000, 2
LOUDNESS_TOLERANCE = 1.0  # LU em torno de final_lufs


def audio_problems(ep: Episode, video: Path) -> list[str]:
    """Trilha presente, AAC 48 kHz estéreo, duração do vídeo, loudness e pico verdadeiro."""
    from rainv.audio import mixing, narration

    info = media.probe_audio(video)
    if info is None:
        return ["MP4 sem faixa de áudio (o episódio tem narração configurada)"]
    probs = []
    if info.codec != AUDIO_CODEC:
        probs.append(f"codec {info.codec}, esperado {AUDIO_CODEC}")
    if info.sample_rate != AUDIO_RATE:
        probs.append(f"{info.sample_rate} Hz, esperado {AUDIO_RATE}")
    if info.channels != AUDIO_CHANNELS:
        probs.append(f"{info.channels} canais, esperado {AUDIO_CHANNELS}")
    if abs(info.duration - float(ep.duration_s)) > 0.05:
        probs.append(f"duração {info.duration:.3f} s, esperada {float(ep.duration_s):.3f} s (±0,05)")
    mix = narration.load(ep.audio_path).mix
    loud = mixing.measure_file(video)
    if abs(loud.integrated - mix.final_lufs) > LOUDNESS_TOLERANCE:
        probs.append(f"loudness {loud.integrated:.1f} LUFS, alvo {mix.final_lufs:.1f} (±{LOUDNESS_TOLERANCE:.0f})")
    if loud.true_peak > mix.true_peak_max:
        probs.append(f"pico verdadeiro {loud.true_peak:.1f} dBTP > {mix.true_peak_max:.1f}")
    return probs


def contact_sheet(ep: Episode, preset: Preset) -> Path:
    video = ep.output(preset)
    if not video.is_file():
        raise ProductionError(f"MP4 não encontrado: {video}")
    spec = REPO / ep.visual_spec if ep.visual_spec else None
    shots = contact.shots_for(ep.number, spec, ep.storyboard_path, preset.fps)
    out = ep.output(preset, "_contact.png")
    title = f"RAIN-V EP{ep.number} — {ep.title} · {preset.name} {preset.resolution} · {len(shots)} quadros nos instantes da especificação"
    return contact.build_sheet(video, shots, out, title, fps=preset.fps)


def sync_sheets(ep: Episode, preset: Preset) -> list[Path]:
    """Evidências de sincronização: linha do tempo do áudio e quadros no início de cada fala."""
    from scipy.io import wavfile

    from rainv.audio import mixing, narration, sync
    from rainv.utils.storyboard import scene_plan

    video, mix_wav = ep.output(preset), ep.mix_output()
    if not video.is_file() or not mix_wav.is_file():
        raise ProductionError(f"faltam o MP4 ({video.name}) ou a mixagem ({mix_wav.name}); rode render/audio antes")
    script = narration.load(ep.audio_path)
    takes = narration.load_takes(script)
    plan = scene_plan(ep.number, ep.storyboard_path)
    spec = REPO / ep.visual_spec if ep.visual_spec else None
    events = [s.t for s in contact.spec_shots(spec, plan, preset.fps)] if spec else []
    sr, mix = wavfile.read(mix_wav)
    _, spans = mixing.speech_track(script, takes, len(mix))
    gain = mixing.music_gain_curve(script, spans, plan, len(mix))
    durs = narration.durations(script, takes)
    timeline = sync.timeline_png(script, durs, plan, events, gain, mix, sr, ep.output(preset, "_sync.png"),
                                 f"RAIN-V EP{ep.number} — sincronização da narração e da trilha ({preset.name})")
    shots = sync.narration_shots(script)
    frames = contact.build_sheet(video, shots, ep.output(preset, "_narration.png"),
                                 f"RAIN-V EP{ep.number} — um quadro 0,4 s após o início de cada fala ({preset.name})",
                                 cols=4, fps=preset.fps)
    return [timeline, frames]


def production_report(ep: Episode, preset: Preset) -> tuple[dict, Path, Path]:
    video = ep.output(preset)
    if not video.is_file():
        raise ProductionError(f"MP4 não encontrado: {video}")
    rep, errors = validate(ep, preset)
    sheet = ep.output(preset, "_contact.png")
    mix_json = ep.mix_output(".json")
    audio = json.loads(mix_json.read_text(encoding="utf-8")) if (ep.audio and mix_json.is_file()) else None
    r = report.build(ep, preset, video, rep, errors, sheet if sheet.is_file() else None, audio)
    jp, mp = ep.output(preset, "_report.json"), ep.output(preset, "_report.md")
    report.write(r, jp, mp)
    return r, jp, mp


def preset(name: str) -> Preset:
    return PRESETS[name]
