"""Motores de TTS: seleção, configurações, léxico por motor, cache, falhas de API, blocos e CLI.

Nenhum teste chama serviço externo: os provedores de nuvem recebem um
transporte simulado. Os testes não substituem a escuta humana.
"""

import base64
import io
import json
import sys
import wave
from pathlib import Path

import numpy as np
import pytest

from rainv.audio import blocks, cache, mixing, narration, providers, voice_samples
from rainv.audio.lexicon import ENGINE_KEYS, LexiconError, _term, build as build_lexicon
from rainv.audio.providers import cloud
from rainv.audio.providers.base import Audio, TTSProvider, VoiceSpec
from rainv.audio.tts import read_wav

TOOLS = Path(__file__).resolve().parents[1] / "tools"
SR = 24000


# ---------------------------------------------------------------- motor falso
def tone(seconds: float, f: float = 180.0, sr: int = SR) -> np.ndarray:
    t = np.arange(int(seconds * sr)) / sr
    return 0.4 * np.sin(2 * np.pi * f * t)


class FakeProvider(TTSProvider):
    """Uma "fala" de 0,06 s por caractere (tom), pausas de 0,35 s após '.' e de 0,12 s após ','."""

    name = "fake"

    def __init__(self, **kw):
        super().__init__(**kw)
        self.calls = []

    def _synthesize(self, text, voice):
        self.calls.append(text)
        parts = [np.zeros(int(0.1 * SR))]
        for chunk in text.replace(",", ",|").replace(". ", ".|").split("|"):
            chunk = chunk.strip()
            if not chunk:
                continue
            parts.append(tone(0.06 * len(chunk) / voice.speed))
            parts.append(np.zeros(int((0.35 if chunk.endswith(".") else 0.12) * SR)))
        return Audio(np.concatenate(parts).astype(np.float32), SR)


@pytest.fixture
def fake(monkeypatch, tmp_path):
    monkeypatch.setitem(providers.REGISTRY, "fake", FakeProvider)
    monkeypatch.setattr(cache, "CACHE_ROOT", tmp_path / "cache")
    return FakeProvider()


# ---------------------------------------------------------------- seleção e configuração
def test_registry_has_local_and_cloud_engines():
    assert {"piper", "kokoro", "openai", "elevenlabs", "google", "azure"} <= set(providers.REGISTRY)
    assert providers.get("kokoro").kind == "local" and not providers.get("kokoro").paid
    for name in ("openai", "elevenlabs", "google", "azure"):
        p = providers.get(name)
        assert p.kind == "cloud" and p.paid and p.credential_env


def test_unknown_engine_is_rejected():
    with pytest.raises(providers.ProviderError, match="desconhecido"):
        providers.get("edge")


def _doc(voice: dict, lines=None) -> dict:
    return {"narration": {"episode": "99", "doc": "x.md"}, "voice": voice,
            "lines": lines or [{"id": "a", "scene": 1, "start": 1.0, "end_by": 3.0, "text": "Olá."}]}


def test_voice_validation_per_engine():
    assert narration.validate(_doc({"engine": "kokoro", "voice": "pm_alex", "speed": 0.9})) == []
    assert narration.validate(_doc({"engine": "google", "voice": "pt-BR-Chirp3-HD-Charon"})) == []
    assert any("exige 'voice'" in e for e in narration.validate(_doc({"engine": "kokoro"})))
    assert any("exige 'model'" in e for e in narration.validate(_doc({"engine": "piper"})))
    assert any("não suportado" in e for e in narration.validate(_doc({"engine": "edge", "voice": "x"})))


def test_block_validation():
    ln = lambda i, s, b, **kw: {"id": i, "scene": 1, "start": s, "end_by": s + 1, "text": "x.", "block": b, **kw}  # noqa: E731
    ok = _doc({"engine": "kokoro", "voice": "v"}, [ln("a", 1, "B1"), ln("b", 2, "B1"), ln("c", 3, "B2")])
    assert narration.validate(ok) == []
    gap = _doc({"engine": "kokoro", "voice": "v"}, [ln("a", 1, "B1"), ln("b", 2, None), ln("c", 3, "B1")])
    assert any("não é contínuo" in e for e in narration.validate(gap))
    pace = _doc({"engine": "kokoro", "voice": "v"}, [ln("a", 1, "B1"), ln("b", 2, "B1", pace=0.8)])
    assert any("'pace' diferente" in e for e in narration.validate(pace))


def test_piper_fingerprints_unchanged_for_approved_takes():
    """A camada de motores não pode invalidar as falas aprovadas (EP01 e EP02 continuam atualizadas)."""
    for ep in ("01", "02"):
        script = narration.load(narration.script_path(ep))
        assert narration.stale(script, narration.load_takes(script)) == []
        st = script.settings(script.lines[0])
        assert set(st) == {"engine", "model", "length_scale", "noise_scale", "noise_w", "sentence_silence", "spoken"}


def test_series_voice_is_r_piper_cadu():
    """Voz escolhida pelo responsável (2026-12-05): R = Piper pt_BR-cadu-medium, sem blocos, nos dois episódios."""
    for ep in ("01", "02"):
        script = narration.load(narration.script_path(ep))
        v = script.voice
        assert (v.engine, v.model) == ("piper", "pt_BR-cadu-medium")
        assert (v.length_scale, v.noise_scale, v.noise_w, v.sentence_silence) == (1.08, 0.5, 0.333, 0.22)
        assert all(not line.block for line in script.lines)
        takes = narration.load_takes(script)["lines"]
        assert {t["engine"] for t in takes.values()} == {"piper"}
        assert {t["model"] for t in takes.values()} == {"pt_BR-cadu-medium"}


def test_spec_maps_voice_settings():
    script = narration.load(narration.script_path("01"))
    spec = script.spec(script.lines[0])
    assert spec.provider == "piper" and spec.voice == "pt_BR-cadu-medium"
    assert spec.options["length_scale"] == script.voice.length_scale
    script.voice = narration.Voice(engine="kokoro", model="kokoro-v1.0", voice="pm_santa", speed=0.9)
    spec = script.spec(script.lines[0])
    assert (spec.provider, spec.voice, spec.model, spec.speed) == ("kokoro", "pm_santa", "kokoro-v1.0", 0.9)
    assert script.settings(script.lines[0])["voice"] == "pm_santa"


# ---------------------------------------------------------------- léxico por motor
def test_lexicon_per_engine():
    lex = build_lexicon({}, "piper")
    text = "O RAIN-V é RISC-V e tem quatro lanes."
    assert lex.apply(text, "piper") == "O Rêin Fáiv é Rísc Fáiv e tem quatro lêins."
    assert lex.apply(text, "kokoro") == "O Rêin Fáiv é Rísc Fáiv e tem quatro lêins."  # mesmo eSpeak
    for cloud_engine in ("openai", "elevenlabs", "google", "azure"):
        assert lex.apply(text, cloud_engine) == "O Rain Five é Risc Five e tem quatro lêins."
    assert ENGINE_KEYS["kokoro"] == ("kokoro", "piper")


def test_lexicon_rejects_unknown_engine_key():
    with pytest.raises(LexiconError, match="desconhecido"):
        _term({"written": "X", "tts": {"edge": "x"}}, "série", "teste")


def test_brand_never_reads_as_rain_ve():
    lex = build_lexicon({}, "piper")
    for engine in ENGINE_KEYS:
        out = lex.apply("RAIN-V", engine).lower()
        assert "fáiv" in out or "five" in out, engine
        assert not out.endswith(("vê", " ve", "vê.")), engine


# ---------------------------------------------------------------- cache
def test_cache_reuses_and_refreshes(fake, tmp_path):
    spec = VoiceSpec("fake", "v1")
    a = cache.render(fake, spec, "Olá, mundo.")
    b = cache.render(fake, spec, "Olá, mundo.")
    assert not a.cache_hit and b.cache_hit and fake.calls == ["Olá, mundo."]
    assert a.path == b.path and a.origin["provider"] == "fake"
    c = cache.render(fake, spec, "Olá, mundo.", refresh=True)
    assert not c.cache_hit and len(fake.calls) == 2
    meta = json.loads(c.path.with_suffix(".json").read_text())
    assert meta["text"] == "Olá, mundo." and meta["origin"]["voice"] == "v1" and meta["generated"]


def test_cache_key_covers_every_setting(fake):
    base = VoiceSpec("fake", "v1")
    k = cache.cache_key(fake, base, "t")
    variants = [VoiceSpec("fake", "v2"), VoiceSpec("fake", "v1", speed=0.9), VoiceSpec("fake", "v1", style="calmo"),
                VoiceSpec("fake", "v1", model="m2"), VoiceSpec("fake", "v1", options={"x": 1})]
    keys = {cache.cache_key(fake, v, "t") for v in variants} | {cache.cache_key(fake, base, "u")}
    assert k not in keys and len(keys) == len(variants) + 1


def test_cache_copies_to_output(fake, tmp_path):
    out = tmp_path / "voice" / "a.wav"
    r = cache.render(fake, VoiceSpec("fake", "v"), "Teste.", out=out)
    assert r.path == out and out.is_file()
    x, sr = read_wav(out)
    assert sr == SR and abs(len(x) / sr - r.duration) < 1e-3


# ---------------------------------------------------------------- falhas de API
def _env(monkeypatch, **kv):
    for k in ("OPENAI_API_KEY", "ELEVENLABS_API_KEY", "GOOGLE_TTS_API_KEY", "AZURE_SPEECH_KEY",
              "AZURE_SPEECH_REGION", providers.ALLOW_PAID_ENV):
        monkeypatch.delenv(k, raising=False)
    for k, v in kv.items():
        monkeypatch.setenv(k, v)


def test_paid_service_needs_authorization(monkeypatch):
    _env(monkeypatch, OPENAI_API_KEY="sk-teste")
    calls = []
    p = providers.get("openai", transport=lambda *a: calls.append(a) or (200, b"\0\0"))
    with pytest.raises(providers.PaidServiceNotAuthorized):
        p.synthesize("oi", VoiceSpec("openai", "onyx"))
    assert calls == []  # nenhuma chamada sem autorização


def test_missing_credentials(monkeypatch):
    _env(monkeypatch)
    p = providers.get("google", allow_paid=True, transport=lambda *a: pytest.fail("chamou a rede"))
    with pytest.raises(providers.MissingCredentials, match="GOOGLE_TTS_API_KEY"):
        p.synthesize("oi", VoiceSpec("google", "pt-BR-Chirp3-HD-Charon"))


def test_env_authorization(monkeypatch):
    _env(monkeypatch, OPENAI_API_KEY="k", **{providers.ALLOW_PAID_ENV: "1"})
    assert providers.get("openai").problems(VoiceSpec("openai", "onyx")) == []


@pytest.mark.parametrize("status,hint", [(401, "credencial recusada"), (429, "cota"), (400, "pedido inválido"),
                                         (500, "erro do serviço")])
def test_http_errors_are_reported_without_secret(monkeypatch, status, hint):
    _env(monkeypatch, ELEVENLABS_API_KEY="segredo-123")
    body = json.dumps({"detail": {"message": "falhou"}}).encode()
    p = providers.get("elevenlabs", allow_paid=True, transport=lambda *a: (status, body))
    with pytest.raises(providers.ProviderError) as err:
        p.synthesize("oi", VoiceSpec("elevenlabs", "voz"))
    assert hint in str(err.value) and "segredo-123" not in str(err.value)


def test_network_failure(monkeypatch):
    _env(monkeypatch, OPENAI_API_KEY="k")
    import urllib.error

    def boom(*a, **k):
        raise urllib.error.URLError("sem rede")

    monkeypatch.setattr(cloud.urllib.request, "urlopen", boom)
    with pytest.raises(providers.ProviderError, match="falha de rede"):
        providers.get("openai", allow_paid=True).synthesize("oi", VoiceSpec("openai", "onyx"))


def test_empty_audio_is_an_error(monkeypatch):
    _env(monkeypatch, OPENAI_API_KEY="k")
    p = providers.get("openai", allow_paid=True, transport=lambda *a: (200, b""))
    with pytest.raises(providers.ProviderError):
        p.synthesize("oi", VoiceSpec("openai", "onyx"))


def _pcm(seconds=0.2):
    return (tone(seconds) * 32767).astype("<i2").tobytes()


def _wav(seconds=0.2, sr=SR):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(_pcm(seconds))
    return buf.getvalue()


def test_openai_request_and_style(monkeypatch):
    _env(monkeypatch, OPENAI_API_KEY="k")
    seen = {}

    def t(url, headers, body):
        seen.update(url=url, headers=headers, body=json.loads(body))
        return 200, _pcm()

    a = providers.get("openai", allow_paid=True, transport=t).synthesize(
        "Olá.", VoiceSpec("openai", "onyx", speed=0.95, style="didático"))
    assert seen["url"].endswith("/v1/audio/speech") and seen["headers"]["Authorization"] == "Bearer k"
    assert seen["body"] == {"model": "gpt-4o-mini-tts", "voice": "onyx", "input": "Olá.", "response_format": "pcm",
                            "speed": 0.95, "instructions": "didático"}
    assert a.sample_rate == 24000 and abs(len(a.samples) / 24000 - 0.2) < 1e-3


def test_google_request_and_base64_wav(monkeypatch):
    _env(monkeypatch, GOOGLE_TTS_API_KEY="g")
    seen = {}

    def t(url, headers, body):
        seen.update(headers=headers, body=json.loads(body))
        return 200, json.dumps({"audioContent": base64.b64encode(_wav()).decode()}).encode()

    a = providers.get("google", allow_paid=True, transport=t).synthesize(
        "Olá.", VoiceSpec("google", "pt-BR-Chirp3-HD-Charon"))
    assert seen["body"]["voice"] == {"languageCode": "pt-BR", "name": "pt-BR-Chirp3-HD-Charon"}
    assert seen["body"]["audioConfig"]["audioEncoding"] == "LINEAR16" and seen["headers"]["X-Goog-Api-Key"] == "g"
    assert a.sample_rate == SR and len(a.samples) == int(0.2 * SR)


def test_google_style_requires_gemini_model(monkeypatch):
    _env(monkeypatch, GOOGLE_TTS_API_KEY="g")
    p = providers.get("google", allow_paid=True)
    assert any("Gemini" in x for x in p.problems(VoiceSpec("google", "Charon", style="calmo")))
    assert p.problems(VoiceSpec("google", "Charon", model="gemini-2.5-flash-tts", style="calmo")) == []


def test_elevenlabs_and_azure_requests(monkeypatch):
    _env(monkeypatch, ELEVENLABS_API_KEY="e", AZURE_SPEECH_KEY="z", AZURE_SPEECH_REGION="brazilsouth")
    seen = []
    t = lambda url, headers, body: seen.append((url, headers, body)) or (200, _wav() if "microsoft" in url else _pcm())  # noqa: E731
    providers.get("elevenlabs", allow_paid=True, transport=t).synthesize("Olá.", VoiceSpec("elevenlabs", "abc"))
    providers.get("azure", allow_paid=True, transport=t).synthesize("A & B.", VoiceSpec("azure", "pt-BR-AntonioNeural"))
    url, headers, body = seen[0]
    assert "/text-to-speech/abc" in url and headers["xi-api-key"] == "e" and json.loads(body)["language_code"] == "pt"
    url, headers, body = seen[1]
    assert url.startswith("https://brazilsouth.tts.speech.microsoft.com") and b"A &amp; B." in body


def test_style_rejected_where_unsupported():
    assert any("estilo" in x for x in providers.get("kokoro").problems(VoiceSpec("kokoro", "pm_alex", style="x")))


# ---------------------------------------------------------------- blocos
def test_join_adds_final_punctuation():
    assert blocks.join(["Olá", "Tudo bem?", " Sim. "]) == "Olá. Tudo bem? Sim."


def _block(durs, pauses):
    parts = [np.zeros(int(0.05 * SR))]
    for d, p in zip(durs, pauses + [0.05]):
        parts += [tone(d), np.zeros(int(p * SR))]
    return np.concatenate(parts)


def test_split_uses_isolated_durations_not_pause_length():
    # fala 1 tem uma pausa interna longa (dois-pontos) maior que a pausa entre as falas
    x = np.concatenate([_block([0.6, 0.9], [0.4]), np.zeros(int(0.2 * SR)), _block([1.0], [])])
    texts = ["Um: dois três.", "Quatro cinco seis."]
    pieces = blocks.split(x, SR, texts, expected=[1.9, 1.0])
    assert abs(len(pieces[0]) / SR - 2.05) < 0.15


def test_split_rejects_suspicious_cut():
    x = _block([1.0, 1.0, 1.0], [0.3, 0.3])
    with pytest.raises(blocks.BlockError, match="suspeito"):
        blocks.split(x, SR, ["a.", "b.", "c."], expected=[0.3, 2.4, 0.3])


def test_split_needs_enough_pauses():
    with pytest.raises(blocks.BlockError, match="pausa"):
        blocks.split(tone(2.0), SR, ["a.", "b."], expected=[1.0, 1.0])


def test_split_loses_no_audio():
    """Sem cortes de palavra: os pedaços somam o bloco inteiro e cada corte cai num silêncio."""
    x = _block([0.8, 0.5, 1.2], [0.3, 0.25])
    pieces = blocks.split(x, SR, ["a.", "b.", "c."], expected=[0.8, 0.5, 1.2])
    assert sum(len(p) for p in pieces) == len(x)
    for p in pieces[:-1]:
        assert np.max(np.abs(p[-int(0.05 * SR):])) < 1e-6


# ---------------------------------------------------------------- narração com outro motor
def _write_script(tmp_path, block=True) -> Path:
    blk = 'block = "B1"\n' if block else ""
    p = tmp_path / "ep99" / "audio.toml"
    p.parent.mkdir(parents=True)
    p.write_text(f"""[narration]
episode = "99"
doc = "x.md"
min_gap = 0.3
[voice]
engine = "fake"
voice = "v1"
speed = 1.0
[[lines]]
id = "a"
scene = 1
start = 1.0
end_by = 5.0
text = "O RAIN-V busca quatro."
{blk}[[lines]]
id = "b"
scene = 1
start = 5.5
end_by = 9.0
text = "A fila guarda oito."
{blk}[[lines]]
id = "c"
scene = 1
start = 9.5
end_by = 12.0
text = "Fim."
""", encoding="utf-8")
    return p


def test_generate_block_with_fake_engine(fake, tmp_path):
    script = narration.load(_write_script(tmp_path))
    takes = narration.generate(script, log=lambda *a: None, provider=fake)
    assert set(takes["lines"]) == {"a", "b", "c"}
    assert takes["engine"] == "fake" and takes["voice"] == "v1"
    assert any(c.startswith("O RAIN-V busca quatro. A fila guarda oito.") for c in fake.calls)  # bloco numa chamada
    for i in ("a", "b", "c"):
        rec = takes["lines"][i]
        x, sr = read_wav(script.voice_dir / f"{i}.wav")
        assert sr == SR and abs(len(x) / sr - rec["duration"]) < 1e-3 and rec["origin"]["provider"] == "fake"
    assert takes["lines"]["a"]["block_spoken"] == "O RAIN-V busca quatro. A fila guarda oito."
    assert narration.stale(script, takes) == []
    # rodar de novo não chama o motor
    n = len(fake.calls)
    narration.generate(script, log=lambda *a: None, provider=fake)
    assert len(fake.calls) == n


def test_generate_reuses_cache_after_text_roundtrip(fake, tmp_path):
    script = narration.load(_write_script(tmp_path, block=False))
    narration.generate(script, log=lambda *a: None, provider=fake)
    n = len(fake.calls)
    narration.generate(script, only=["a"], log=lambda *a: None, provider=fake, refresh=False)
    assert len(fake.calls) == n  # mesmo pedido → cache, sem nova chamada (nem crédito de API)
    narration.generate(script, only=["a"], log=lambda *a: None, provider=fake)
    assert len(fake.calls) == n + 1  # --fala sem refresh=False é nova tomada


def test_other_engine_takes_mix_at_48k(fake, tmp_path):
    script = narration.load(_write_script(tmp_path))
    takes = narration.generate(script, log=lambda *a: None, provider=fake)
    track, spans = mixing.speech_track(script, takes, 13 * mixing.SR)
    assert len(spans) == 3 and np.max(np.abs(track)) > 0.1
    i = int(5.5 * mixing.SR)
    assert np.max(np.abs(track[i - int(0.2 * mixing.SR):i])) < 1e-3  # silêncio antes da fala b (sincronizada)


def test_fit_problems_apply_to_any_engine(fake, tmp_path):
    from rainv.utils.storyboard import ScenePlan

    script = narration.load(_write_script(tmp_path))
    takes = narration.generate(script, log=lambda *a: None, provider=fake)
    plan = [ScenePlan(1, "x", 0.0, 12.0)]
    assert narration.fit_problems(script, narration.durations(script, takes), plan) == []
    durs = dict(narration.durations(script, takes), c=5.0)
    assert any("depois do limite" in p for p in narration.fit_problems(script, durs, plan))


# ---------------------------------------------------------------- comparação de vozes
def test_voice_candidates_config():
    cfg = voice_samples.load_config()
    assert cfg.episode == "01" and 1 <= len(cfg.candidates) <= 3
    assert "Rain Five" in cfg.style and all(c.engine in providers.REGISTRY for c in cfg.candidates)


def test_voice_candidates_limits(tmp_path):
    p = tmp_path / "c.toml"
    cand = '[[candidate]]\nid = "{}"\nlabel = "x"\nengine = "kokoro"\nvoice = "pm_alex"\n'
    p.write_text('[passage]\nepisode = "01"\nlines = ["03a"]\n' + "".join(cand.format(i) for i in "ABCD"))
    with pytest.raises(voice_samples.VoiceSampleError, match="1 a 3"):
        voice_samples.load_config(p)
    p.write_text('[passage]\nepisode = "01"\nlines = ["03a"]\n' + cand.format("R"))
    with pytest.raises(voice_samples.VoiceSampleError, match="reservados"):
        voice_samples.load_config(p)


def test_voice_samples_run_with_fake_engine(fake, tmp_path):
    cfg = voice_samples.Config("01", ["03a", "03b"], "estilo",
                               [voice_samples.Candidate("A", "Falso", "fake", "v1"),
                                voice_samples.Candidate("B", "Nuvem sem chave", "openai", "onyx")])
    rep = voice_samples.run(cfg, outdir=tmp_path / "out", log=lambda *a: None, allow_paid=False)
    res = {r["id"]: r for r in rep["results"]}
    assert res["R"]["generated"] and res["A"]["generated"] and not res["B"]["generated"]
    assert "autorização" in res["B"]["reason"] or "credencial" in res["B"]["reason"]
    assert res["A"]["tts_text"].startswith("O RAIN-V")  # motor sem chaves no léxico recebe o texto escrito
    for f in ("comparacao.wav", "relatorio.md", "relatorio.json", res["A"]["file"], res["A"]["episode_file"]):
        assert (tmp_path / "out" / f).is_file(), f
    md = (tmp_path / "out" / "relatorio.md").read_text()
    assert "não avaliam naturalidade" in md and "Não gerada" in md


# ---------------------------------------------------------------- CLI
def test_cli_parser_keeps_commands_and_adds_voice_samples():
    sys.path.insert(0, str(TOOLS))
    import produce

    p = produce.build_parser()
    for argv in (["narration", "01"], ["narration", "02", "--permitir-pago"], ["audio", "01"], ["render", "02"],
                 ["validate", "01"], ["pronunciation", "01"], ["render-all"],
                 ["voice-samples", "01", "--candidata", "A", "--permitir-pago", "--nova-tomada"]):
        assert p.parse_args(argv).func


def test_cli_voice_samples_rejects_other_episode(capsys):
    sys.path.insert(0, str(TOOLS))
    import produce

    assert produce.main(["voice-samples", "02"]) == produce.EXIT_USAGE
