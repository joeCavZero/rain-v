"""Áudio: roteiro de narração, falas preservadas, trilha original, mixagem e MP4 final."""

import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

from rainv.audio import mixing, music, narration
from rainv.audio.tts import read_wav, trim
from rainv.production import manifest, media
from rainv.utils.storyboard import ScenePlan, scene_plan

TOOLS = Path(__file__).resolve().parents[1] / "tools"


@pytest.fixture(scope="module")
def script():
    return narration.load(narration.script_path("01"))


@pytest.fixture(scope="module")
def takes(script):
    return narration.load_takes(script)


# ---- roteiro de narração ---------------------------------------------------------
def test_script_loads_and_matches_manifest(script):
    ep = manifest.load().get(1)
    assert ep.audio_path == script.path
    assert script.voice.engine == "piper" and script.voice.model == "pt_BR-cadu-medium"
    assert script.language == "pt-BR" and len(script.lines) >= 15
    assert {ln.scene for ln in script.lines} == set(range(1, 9))  # toda cena tem narração
    for ep_ in manifest.load().episodes.values():  # 07 continua sem áudio
        if ep_.number not in ("01", "02", "03", "04", "05", "06"):
            assert ep_.audio is None


def test_lexicon_applies_whole_words(script):
    spoken = {ln.id: script.spoken(ln) for ln in script.lines}
    assert "RAIN-V" not in " ".join(spoken.values())
    assert spoken["01a"].startswith("Rêin Fáiv,")  # marca: "Rain Five" (léxico da série)
    assert "Rêin vê" not in " ".join(spoken.values())  # grafia recusada na revisão humana
    assert all("lêin" not in ln.text for ln in script.lines)  # o texto narrado guarda a grafia normal


def test_content_rules(script):
    """Restrições técnicas do pedido: nada de out-of-order, 5 estágios ou registrador antes do tique."""
    text = " ".join(ln.text.lower() for ln in script.lines)
    for forbidden in ("fora de ordem", "out-of-order", "out of order", "cinco estágios", "5 estágios"):
        assert forbidden not in text
    tick_c3 = 57.9  # tique que encerra o ciclo 3 (01-overview-visual.md, cena 5)
    for ln in script.lines:
        if ln.scene == 5 and re.search(r"registrador|estado da cpu|x1|x2|x3|x4", ln.text.lower()):
            assert ln.start >= tick_c3, ln.id
    ipc = [ln for ln in script.lines if ln.scene == 7]
    assert any("máximo" in ln.text for ln in ipc)  # capacidade máxima separada dos IPCs medidos


def test_starts_follow_anchored_events(script):
    for ln in script.lines:
        m = re.match(r"(\d+),(\d+)", ln.anchor)
        assert m, f"{ln.id}: âncora sem tempo"
        assert ln.start >= float(f"{m.group(1)}.{m.group(2)}"), f"{ln.id} começa antes do evento"


def test_validation_catches_errors():
    doc = {"narration": {"episode": "99", "doc": "x.md"}, "voice": {"engine": "edge", "model": "m", "tempo": 1},
           "lines": [{"id": "a", "scene": 1, "start": 2.0, "end_by": 1.0, "text": "x"},
                     {"id": "a", "scene": 1, "start": 1.0, "end_by": 3.0},
                     ], "music": {"file": "x.wav", "title": "t"}}
    errs = "\n".join(narration.validate(doc))
    for frag in ("não suportado", "desconhecido 'tempo'", "start 2.0 ≥ end_by", "id repetido", "'text' ausente",
                 "fora de ordem", "faixa externa sem author"):
        assert frag in errs, frag


def test_fit_problems_detects_overruns(script):
    plan = [ScenePlan(1, "A", 0.0, 4.0), ScenePlan(2, "B", 4.0, 10.0)]
    s = narration.Script(script.path, "99", "pt-BR", "x.md", 0.35, script.voice, {}, [
        narration.Line("a", 1, 1.0, 3.5, "x"), narration.Line("b", 1, 3.6, 3.9, "y"),
        narration.Line("c", 2, 5.0, 9.0, "z")])
    probs = "\n".join(narration.fit_problems(s, {"a": 2.7, "b": 0.5, "c": 1.0}, plan))
    assert "a: termina em 3.70 s, depois do limite 3.50" in probs
    assert "a→b: intervalo de -0.10 s" in probs
    assert "b: invade a cena 2" in probs
    assert "c:" not in probs
    assert "sem áudio" in "\n".join(narration.fit_problems(s, {}, plan))


# ---- falas preservadas -------------------------------------------------------------
def test_takes_are_current_and_fit(script, takes):
    assert narration.stale(script, takes) == []  # WAV, hash, texto e parâmetros batem
    durs = narration.durations(script, takes)
    assert narration.fit_problems(script, durs, scene_plan("01")) == []
    assert takes["engine"] == "piper" and takes["model"] == script.voice.model and takes["model_sha256"]


def test_takes_have_clean_edges(script, takes):
    """Nenhuma palavra cortada: cada WAV começa e termina em silêncio e tem fala no meio."""
    for ln in script.lines:
        x, sr = read_wav(script.wav(ln))
        assert abs(len(x) / sr - takes["lines"][ln.id]["duration"]) < 1e-3
        edge = int(0.015 * sr)
        for part in (x[:edge], x[-edge:]):
            assert np.sqrt(np.mean(part ** 2)) < 10 ** (-30 / 20), ln.id
        assert np.sqrt(np.mean(x ** 2)) > 10 ** (-30 / 20), ln.id
        assert np.max(np.abs(x)) < 1.0  # sem clipping


def test_trim_keeps_margin():
    sr = 22050
    t = np.arange(sr) / sr
    tone = (0.5 * np.sin(2 * np.pi * 200 * t) * 32767).astype(np.int16)
    pcm = np.concatenate([np.zeros(sr // 2, np.int16), tone, np.zeros(sr // 2, np.int16)])
    out = trim(pcm, sr)
    assert 1.0 < len(out) / sr < 1.12  # 1 s de tom + margens de 40 ms


def test_doc_table_in_sync(script, takes):
    text = script.doc_path.read_text(encoding="utf-8")
    a = text.index(narration.DOC_START) + len(narration.DOC_START)
    b = text.index(narration.DOC_END)
    assert text[a:b].strip() == narration.markdown_table(script, narration.durations(script, takes)).strip()


# ---- trilha --------------------------------------------------------------------------
def test_music_is_deterministic_and_clean():
    a = music.render(6.0)
    b = music.render(6.0)
    assert a.shape == (6 * music.SR, 2) and np.array_equal(a, b)
    assert np.max(np.abs(a)) <= 0.5 + 1e-9
    spec = np.abs(np.fft.rfft(a.mean(axis=1)))
    f = np.fft.rfftfreq(len(a), 1 / music.SR)
    assert spec[f < 30].sum() / spec.sum() < 0.01  # sem subgrave
    with pytest.raises(ValueError):
        music.render(1.0, "faixa-inexistente")


def test_music_info_is_documented():
    assert music.INFO.license and "terceiros" in music.INFO.source


# ---- mixagem -------------------------------------------------------------------------
def test_merge_spans():
    assert mixing.merge_spans([(0, 1), (1.5, 2), (5, 6)], 1.0) == [(0, 2), (5, 6)]


def test_gain_curve_ducks_and_fades(script, takes):
    plan = scene_plan("01")
    n = 90 * mixing.SR
    _, spans = mixing.speech_track(script, takes, n)
    g = mixing.music_gain_curve(script, spans, plan, n)
    m = script.mix
    at = lambda t: g[int(t * mixing.SR)]  # noqa: E731
    mid = [(a + b) / 2 for a, b in spans if 5 < a < 84]
    assert all(abs(at(t) - m.music_duck_db) < 1e-6 for t in mid)  # sob a fala, nível de ducking
    assert at(0.0) < -60 and g[-1] < -60  # fade-in / fade-out
    assert abs(at(2.0) - m.music_open_duck_db) < 1e-6  # abertura: ducking mais leve
    rate = np.abs(np.diff(g[2 * mixing.SR:87 * mixing.SR])) * mixing.SR
    assert rate.max() < 40  # sem degraus (dB/s)


def test_limiter_respects_ceiling():
    rng = np.random.default_rng(0)
    x = rng.standard_normal((mixing.SR, 2)) * 0.3
    x[1000:1010] = 1.5  # picos isolados
    y, red = mixing.limit(x, -3.0)
    assert red > 0 and np.max(np.abs(y)) <= 10 ** (-3 / 20) + 1e-9


def test_measure_loudness_of_sine():
    t = np.arange(3 * mixing.SR) / mixing.SR
    sine = 0.1 * np.sin(2 * np.pi * 1000 * t)  # −20 dBFS de pico, mono
    lo = mixing.measure(sine)
    assert lo.integrated == pytest.approx(-23.0, abs=0.6)
    assert lo.true_peak == pytest.approx(-20.0, abs=0.3)


def test_probe_audio_and_mux(tmp_path):
    ff = media.require("ffmpeg")
    video = tmp_path / "v.mp4"
    subprocess.run([ff, "-v", "error", "-f", "lavfi", "-i", "testsrc=size=64x36:rate=30:duration=2", "-pix_fmt",
                    "yuv420p", "-c:v", "libx264", str(video)], check=True)
    assert media.probe_audio(video) is None
    from scipy.io import wavfile

    t = np.arange(2 * mixing.SR) / mixing.SR
    wav = tmp_path / "a.wav"
    wavfile.write(wav, mixing.SR, np.stack([0.1 * np.sin(2 * np.pi * 440 * t)] * 2, 1).astype(np.float32))
    out = mixing.mux(video, wav, tmp_path / "o.mp4")
    a = media.probe_audio(out)
    assert (a.codec, a.sample_rate, a.channels) == ("aac", 48000, 2) and abs(a.duration - 2.0) < 0.05
    assert media.probe(out).frames == 60  # vídeo copiado sem recodificar


# ---- CLI e MP4 ---------------------------------------------------------------------------
def run_tool(*args):
    return subprocess.run([sys.executable, str(TOOLS / "produce.py"), *args], capture_output=True, text=True,
                          cwd="/", check=False)


def test_cli_narration_checks_without_regenerating(script, takes):
    before = {i: r["sha256"] for i, r in takes["lines"].items()}
    r = run_tool("narration", "01")
    assert r.returncode == 0, r.stderr
    assert "nada regerado" in r.stdout and "encaixadas" in r.stdout
    after = {i: r["sha256"] for i, r in narration.load_takes(script)["lines"].items()}
    assert after == before


def test_cli_narration_refuses_episode_without_audio():
    r = run_tool("narration", "07")
    assert r.returncode == 1 and "não tem áudio" in r.stderr


@pytest.mark.parametrize("preset_name", ["preview", "final"])
def test_ep01_mp4_has_conforming_audio(preset_name):
    from rainv.production import pipeline

    ep, preset = manifest.load().get(1), manifest.PRESETS[preset_name]
    video = ep.output(preset)
    if not video.is_file():
        pytest.skip(f"{video.name} ainda não renderizado")
    a = media.probe_audio(video)
    assert a is not None, "MP4 sem faixa de áudio"
    assert pipeline.audio_problems(ep, video) == []


# ---- EP02: mesma voz, mesmo léxico, mesma trilha ------------------------------------
@pytest.fixture(scope="module")
def script02():
    return narration.load(narration.script_path("02"))


def test_ep02_script_same_voice_music_and_mix(script, script02):
    assert manifest.load().get(2).audio_path == script02.path
    assert script02.voice == script.voice  # pt_BR-cadu-medium, mesmos parâmetros
    import tomllib

    raw01, raw02 = (tomllib.loads(s.path.read_text(encoding="utf-8")) for s in (script, script02))
    assert raw02["music"] == raw01["music"] and raw02["mix"] == raw01["mix"]
    assert {ln.scene for ln in script02.lines} == set(range(1, 9))


def test_ep02_brand_spoken_as_rain_five(script02):
    brand = [ln for ln in script02.lines if "RAIN-V" in ln.text]
    assert brand and all("Rêin Fáiv" in script02.spoken(ln) for ln in brand)


def test_ep02_takes_are_current_fit_and_clean(script02):
    takes = narration.load_takes(script02)
    assert narration.stale(script02, takes) == []
    durs = narration.durations(script02, takes)
    assert narration.fit_problems(script02, durs, scene_plan("02")) == []
    for ln in script02.lines:
        x, sr = read_wav(script02.wav(ln))
        edge = int(0.015 * sr)
        for part in (x[:edge], x[-edge:]):
            assert np.sqrt(np.mean(part ** 2)) < 10 ** (-30 / 20), ln.id
        assert np.max(np.abs(x)) < 1.0


def test_ep02_doc_table_in_sync(script02):
    text = script02.doc_path.read_text(encoding="utf-8")
    a = text.index(narration.DOC_START) + len(narration.DOC_START)
    b = text.index(narration.DOC_END)
    takes = narration.load_takes(script02)
    assert text[a:b].strip() == narration.markdown_table(script02, narration.durations(script02, takes)).strip()


@pytest.mark.parametrize("preset_name", ["preview", "final"])
def test_ep02_mp4_has_conforming_audio(preset_name):
    from rainv.production import pipeline

    ep, preset = manifest.load().get(2), manifest.PRESETS[preset_name]
    video = ep.output(preset)
    if not video.is_file():
        pytest.skip(f"{video.name} ainda não renderizado")
    assert media.probe_audio(video) is not None, "MP4 sem faixa de áudio"
    assert pipeline.audio_problems(ep, video) == []
