"""Comparação de vozes: o mesmo trecho do roteiro em cada motor candidato.

Lê ``audio/voice_candidates.toml``, gera cada candidata num só bloco
narrativo (léxico do motor aplicado, cache incluído), normaliza a loudness de
todas para o mesmo alvo (comparação justa: volume maior soa "melhor") e grava
em ``renders/voice_comparison/``:

* ``R_atual_piper_cadu.wav``: a narração ATUAL (falas aprovadas, com as pausas
  reais do episódio, limitadas a ``MAX_GAP``);
* ``<id>_<motor>_<voz>.wav``: cada candidata gerada;
* ``comparacao.wav``: tudo em sequência, com N bipes antes da amostra N
  (R = 1 bipe, A = 2, B = 3, C = 4);
* ``relatorio.md`` / ``relatorio.json``.

As medidas (duração, ritmo, pausas, variação de F0, transcrição automática)
DESCREVEM as amostras; nenhuma delas diz se uma voz é natural. A escolha é
humana: o agente que roda isto não ouve áudio.
"""

from __future__ import annotations

import json
import re
import subprocess
import tomllib
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from math import gcd
from pathlib import Path

import numpy as np

from rainv.audio import blocks, cache, narration, providers, tts
from rainv.audio.lexicon import Lexicon
from rainv.production.manifest import VIDEOS

CONFIG = VIDEOS / "audio" / "voice_candidates.toml"
OUT = VIDEOS / "renders" / "voice_comparison"
OUT_RATE = 48000
TARGET_LUFS = -18.0  # mesmo alvo para todas as amostras
MAX_GAP = 0.8  # s: pausa máxima entre falas na referência
LISTENING_NOTICE = ("As medidas acima descrevem as amostras; não avaliam naturalidade. O agente não ouve áudio: "
                    "a escolha da voz é do responsável, ouvindo comparacao.wav ou os arquivos separados.")


class VoiceSampleError(RuntimeError):
    pass


@dataclass
class Candidate:
    id: str
    label: str
    engine: str
    voice: str
    model: str = ""
    speed: float = 1.0
    style: bool = False  # usar [direction].style (só motores com suporte)
    options: dict = field(default_factory=dict)
    cost: str = ""
    terms: str = ""


@dataclass
class Result:
    id: str
    label: str
    engine: str
    voice: str
    generated: bool
    reason: str = ""
    file: str = ""
    tts_text: str = ""
    settings: dict = field(default_factory=dict)
    origin: dict = field(default_factory=dict)
    cache_hit: bool = False
    cost: str = ""
    terms: str = ""
    license_note: str = ""
    metrics: dict = field(default_factory=dict)
    transcript: str = ""
    episode_file: str = ""  # bloco cortado em falas, nos tempos do episódio
    line_durations: dict = field(default_factory=dict)
    overflow: list = field(default_factory=list)  # falas que não caberiam nas janelas


@dataclass
class Config:
    episode: str
    line_ids: list[str]
    style: str
    candidates: list[Candidate]


def load_config(path: Path = CONFIG) -> Config:
    doc = tomllib.loads(path.read_text(encoding="utf-8"))
    try:
        p = doc["passage"]
        cands = [Candidate(**c) for c in doc.get("candidate", [])]
    except (KeyError, TypeError) as err:
        raise VoiceSampleError(f"{path.name}: formato inválido ({err})") from err
    if not 1 <= len(cands) <= 3:
        raise VoiceSampleError(f"{path.name}: use de 1 a 3 candidatas (há {len(cands)})")
    ids = [c.id for c in cands]
    if len(set(ids)) != len(ids) or "R" in ids:
        raise VoiceSampleError(f"{path.name}: ids repetidos ou reservados ('R' é a referência)")
    for c in cands:
        if c.engine not in providers.REGISTRY:
            raise VoiceSampleError(f"candidata {c.id}: motor '{c.engine}' desconhecido")
    return Config(p["episode"], list(p["lines"]), doc.get("direction", {}).get("style", ""), cands)


# ---------------------------------------------------------------------- medidas
def f0_track(x: np.ndarray, sr: int, fmin: float = 60.0, fmax: float = 300.0) -> np.ndarray:
    """F0 por autocorrelação normalizada em janelas de 40 ms (passo 10 ms); só quadros sonoros."""
    win, hop = int(0.04 * sr), int(0.01 * sr)
    lo, hi = int(sr / fmax), int(sr / fmin)
    out = []
    peak = np.max(np.abs(x)) + 1e-9
    for a in range(0, len(x) - win, hop):
        f = x[a:a + win] * np.hanning(win)
        if np.sqrt(np.mean(f ** 2)) < 0.03 * peak:
            continue
        ac = np.correlate(f, f, "full")[win - 1:]
        if ac[0] <= 0:
            continue
        ac = ac / ac[0]
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.5:
            out.append(sr / lag)
    return np.array(out)


def metrics(x: np.ndarray, sr: int, text: str) -> dict:
    words = len(re.findall(r"\w+", text))
    dur = len(x) / sr
    pauses = blocks.silences(x, sr, min_gap=0.15)
    f0 = f0_track(x, sr)
    m = {"duration_s": round(dur, 2), "words": words, "words_per_s": round(words / dur, 2) if dur else 0,
         "pauses_ge_150ms": len(pauses), "pause_total_s": round(sum(b - a for a, b in pauses), 2)}
    if len(f0) >= 10:
        p10, p50, p90 = np.percentile(f0, [10, 50, 90])
        m.update({"f0_median_hz": round(float(p50), 1), "f0_p10_hz": round(float(p10), 1),
                  "f0_p90_hz": round(float(p90), 1), "f0_range_semitones": round(float(12 * np.log2(p90 / p10)), 1)})
    return m


# ---------------------------------------------------------------------- áudio
def resample(x: np.ndarray, sr: int, to: int = OUT_RATE) -> np.ndarray:
    if sr == to:
        return x
    from scipy import signal

    g = gcd(to, sr)
    return signal.resample_poly(x, to // g, sr // g)


def normalize(x: np.ndarray, sr: int, target: float = TARGET_LUFS) -> np.ndarray:
    from rainv.audio import mixing

    lufs = mixing.measure(x, sr).integrated
    y = x * 10 ** ((target - lufs) / 20)
    peak = np.max(np.abs(y))
    return y / peak * 0.89 if peak > 0.89 else y  # ≈ −1 dBFS de pico


def place(script: narration.Script, ids: list[str], pieces: list[np.ndarray]) -> np.ndarray:
    """Falas (já a ``OUT_RATE``) nos tempos do episódio; pausas além de ``MAX_GAP`` são encurtadas."""
    parts, prev_end = [], None
    for i, x in zip(ids, pieces):
        ln = script.get(i)
        if prev_end is not None:
            gap = min(MAX_GAP, max(script.min_gap, ln.start - prev_end))
            parts.append(np.zeros(int(gap * OUT_RATE)))
        parts.append(x)
        prev_end = ln.start + len(x) / OUT_RATE
    return np.concatenate(parts)


def fit(script: narration.Script, ids: list[str], durs: list[float]) -> list[str]:
    """Falas que não caberiam na janela do episódio (start + duração > end_by)."""
    return [f"{i} ({d:.2f} s > {script.get(i).end_by - script.get(i).start:.2f} s)"
            for i, d in zip(ids, durs) if script.get(i).start + d > script.get(i).end_by]


def reference(script: narration.Script, ids: list[str]) -> tuple[np.ndarray, int, str]:
    """Narração atual: as falas aprovadas, com as pausas reais (até ``MAX_GAP``)."""

    pieces = []
    for i in ids:
        x, sr = tts.read_wav(script.wav(script.get(i)))
        pieces.append(resample(x, sr))
    return place(script, ids, pieces), OUT_RATE, " ".join(script.get(i).text for i in ids)


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


def _write(path: Path, x: np.ndarray, sr: int) -> None:
    cache.write_wav(path, x, sr)


def beeps(n: int, sr: int = OUT_RATE) -> np.ndarray:
    t = np.arange(int(0.1 * sr)) / sr
    b = 0.12 * np.sin(2 * np.pi * 880 * t) * np.hanning(len(t))
    gap = np.zeros(int(0.12 * sr))
    return np.concatenate([np.concatenate([b, gap]) for _ in range(n)])


# ---------------------------------------------------------------------- execução
def run(cfg: Config | None = None, *, allow_paid: bool | None = None, asr_python: str | None = None,
        outdir: Path = OUT, only: list[str] | None = None, refresh: bool = False, log=print) -> dict:
    cfg = cfg or load_config()
    script = narration.load(narration.script_path(cfg.episode))
    for i in cfg.line_ids:
        script.get(i)
    texts = [script.get(i).text for i in cfg.line_ids]
    outdir.mkdir(parents=True, exist_ok=True)

    ref_x, ref_sr, ref_text = reference(script, cfg.line_ids)
    ref_x = normalize(ref_x, ref_sr)
    ref_file = "R_atual_piper_cadu.wav"
    _write(outdir / ref_file, ref_x, ref_sr)
    results = [Result("R", f"Narração atual (Piper · {script.voice.model}, falas isoladas)", "piper",
                      script.voice.model, True, file=ref_file, tts_text=" | ".join(script.spoken(script.get(i))
                                                                                  for i in cfg.line_ids),
                      settings={"length_scale": script.voice.length_scale, "noise_scale": script.voice.noise_scale,
                                "noise_w": script.voice.noise_w, "modo": "falas isoladas (aprovadas na Fase 6)"},
                      cost="0 (local)", terms="piper-tts GPL-3.0 (ferramenta); dados da voz CC0",
                      metrics=metrics(ref_x, ref_sr, ref_text), episode_file=ref_file,
                      line_durations={i: round(narration.load_takes(script)["lines"][i]["duration"], 2)
                                      for i in cfg.line_ids})]
    log(f"R  referência: {results[0].metrics['duration_s']} s")

    for c in cfg.candidates:
        if only and c.id not in only:
            continue
        prov = providers.get(c.engine, allow_paid=allow_paid)
        style = cfg.style if (c.style and prov.supports_style) else ""
        spec = providers.VoiceSpec(c.engine, c.voice, model=c.model, language=script.language, speed=c.speed,
                                   style=style, options=dict(c.options))
        lex = Lexicon(script.lexicon.terms)
        tts_text = blocks.join([lex.apply(t, c.engine) for t in texts])
        res = Result(c.id, c.label, c.engine, c.voice, False, tts_text=tts_text, cost=c.cost, terms=c.terms,
                     license_note=prov.license_note, settings={k: v for k, v in spec.key().items() if v not in ("", {})})
        probs = prov.problems(spec)
        if probs:
            res.reason = "; ".join(probs)
            log(f"{c.id}  {c.label}: NÃO GERADA — {res.reason}")
            results.append(res)
            continue
        try:
            r = cache.render(prov, spec, tts_text, refresh=refresh)
        except providers.ProviderError as err:
            res.reason = f"falha: {err}"
            log(f"{c.id}  {c.label}: FALHOU — {err}")
            results.append(res)
            continue

        x, sr = tts.read_wav(r.path)
        x = normalize(resample(x, sr), OUT_RATE)
        res.file = f"{c.id}_{c.engine}_{_slug(c.voice)}.wav"
        _write(outdir / res.file, x, OUT_RATE)
        res.generated, res.origin, res.cache_hit = True, r.origin, r.cache_hit
        res.metrics = metrics(x, OUT_RATE, " ".join(texts))
        # mesma tomada cortada em falas e posta nos tempos do episódio (como ficaria no vídeo)
        try:
            spoken = [lex.apply(t, c.engine) for t in texts]
            expected = [cache.render(prov, spec, t).duration for t in spoken]
            bx, bsr = tts.read_wav(r.path)
            segs = [tts.trim(cache.to_int16(g), bsr).astype(np.float64) / 32768
                    for g in blocks.split(bx, bsr, spoken, expected)]
            durs = [len(g) / bsr for g in segs]
            ep_x = normalize(place(script, cfg.line_ids, [resample(g, bsr) for g in segs]), OUT_RATE)
            res.episode_file = f"{c.id}_{c.engine}_{_slug(c.voice)}_no_episodio.wav"
            _write(outdir / res.episode_file, ep_x, OUT_RATE)
            res.line_durations = {i: round(d, 2) for i, d in zip(cfg.line_ids, durs)}
            res.overflow = fit(script, cfg.line_ids, durs)
        except (blocks.BlockError, providers.ProviderError) as err:
            res.overflow = [f"corte em falas falhou: {err}"]
        log(f"{c.id}  {c.label}: {res.metrics['duration_s']} s{' (cache)' if r.cache_hit else ''}")
        results.append(res)

    asr_state = transcribe(results, outdir, asr_python, log)
    comp = comparison(results, outdir)
    rep = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"), "episode": cfg.episode,
           "lines": cfg.line_ids, "text": " ".join(texts), "style_direction": cfg.style, "loudness_lufs": TARGET_LUFS,
           "comparison": comp, "asr": asr_state,
           "brand_asr": script.lexicon.get("RAIN-V").asr if script.lexicon.get("RAIN-V") else [], "results": [asdict(r) for r in results],
           "notice": LISTENING_NOTICE}
    (outdir / "relatorio.json").write_text(json.dumps(rep, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (outdir / "relatorio.md").write_text(report_md(rep, results), encoding="utf-8")
    return rep


def comparison(results: list[Result], outdir: Path) -> str:
    parts, order = [], []
    for n, r in enumerate(results, start=1):
        if not r.generated:
            continue

        x, sr = tts.read_wav(outdir / r.file)
        parts += [beeps(n), np.zeros(int(0.5 * OUT_RATE)), resample(x, sr), np.zeros(int(1.2 * OUT_RATE))]
        order.append(f"{n} bipe(s): {r.id} — {r.label}")
    if not parts:
        return ""
    _write(outdir / "comparacao.wav", np.concatenate(parts), OUT_RATE)
    (outdir / "comparacao.txt").write_text("Ordem em comparacao.wav:\n" + "\n".join(order) + "\n", encoding="utf-8")
    return "comparacao.wav"


def transcribe(results: list[Result], outdir: Path, asr_python: str | None, log=print) -> str:
    from rainv.audio.pronunciation import ASR_SCRIPT

    if not asr_python:
        return "não realizada (sem --asr-python)"
    if not Path(asr_python).is_file():
        return f"indisponível: {asr_python} não existe"
    req, res_path = outdir / "asr_entrada.json", outdir / "asr_saida.json"
    req.write_text(json.dumps([{"id": r.id, "file": str(outdir / r.file), "en": False}
                               for r in results if r.generated]), encoding="utf-8")
    log("Transcrevendo (faster-whisper)…")
    p = subprocess.run([asr_python, "-I", str(ASR_SCRIPT), str(req), str(res_path)], capture_output=True, text=True,
                       check=False)
    if p.returncode != 0 or not res_path.is_file():
        return f"falhou: {p.stderr.strip()[-300:]}"
    got = json.loads(res_path.read_text(encoding="utf-8"))
    for r in results:
        r.transcript = got["results"].get(r.id, {}).get("pt", "")
    return f"faster-whisper {got.get('version', '?')}, modelo {got.get('model', '?')} (sem prompt inicial)"


def _brand_heard(transcript: str, patterns: list[str]) -> str:
    """Pelos padrões ``asr`` do termo RAIN-V no léxico (só sinaliza; não aprova)."""
    from rainv.audio.pronunciation import norm

    if not transcript:
        return "—"
    return "sim" if any(re.search(rx, norm(transcript)) for rx in patterns) else "não (conferir)"


def report_md(rep: dict, results: list[Result]) -> str:
    gen = [r for r in results if r.generated]
    lines = [f"# Comparação de vozes — narração RAIN-V (EP{rep['episode']})", "",
             f"Gerado em {rep['generated']} por `produce.py voice-samples {rep['episode']}`.", "",
             f"**Trecho** (falas {', '.join(rep['lines'])} do EP{rep['episode']}, mesmo texto para todas):", "",
             f"> {rep['text']}", "",
             f"Todas as amostras foram normalizadas para {rep['loudness_lufs']:.0f} LUFS. As candidatas foram "
             "geradas num só bloco (prosódia contínua); a referência R é a narração atual, feita de falas "
             "isoladas.", "",
             f"Ouvir: `{rep['comparison'] or '—'}` (N bipes antes da amostra N; ordem em `comparacao.txt`) ou os "
             "arquivos separados. Cada candidata tem também `*_no_episodio.wav`: a mesma tomada cortada em falas "
             "e posta nos tempos do EP01 (pausas reais, até 0,8 s), comparável diretamente com R.", "",
             "## Amostras", "",
             "| Id | Motor e voz | Gerada? | Arquivo | Duração (s) | Palavras/s | Pausas ≥ 150 ms | F0 mediana (Hz) | "
             "Variação de F0, p10–p90 (semitons) | RAIN-V ouvido como \"Rain Five\" pela transcrição |",
             "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |"]
    for r in results:
        m = r.metrics
        lines.append(f"| {r.id} | {r.label} | {'sim' if r.generated else 'não'} | {r.file or '—'} | "
                     f"{m.get('duration_s', '—')} | {m.get('words_per_s', '—')} | {m.get('pauses_ge_150ms', '—')} | "
                     f"{m.get('f0_median_hz', '—')} | {m.get('f0_range_semitones', '—')} | "
                     f"{_brand_heard(r.transcript, rep['brand_asr'])} |")
    lines += ["", "## Detalhes por amostra", ""]
    for r in results:
        lines += [f"### {r.id} — {r.label}", ""]
        if not r.generated:
            lines += [f"- **Não gerada:** {r.reason}", ""]
        lines += [f"- Motor: `{r.engine}` · voz: `{r.voice}`",
                  f"- Configuração: `{json.dumps(r.settings, ensure_ascii=False)}`",
                  f"- Texto enviado ao TTS: «{r.tts_text}»",
                  f"- Custo: {r.cost or '—'}",
                  f"- Condições de uso: {r.terms or '—'}"]
        if r.license_note:
            lines.append(f"- Nota do adaptador: {r.license_note}")
        if r.origin:
            lines.append(f"- Origem: `{json.dumps(r.origin, ensure_ascii=False)}`"
                         f"{' (do cache, sem nova chamada)' if r.cache_hit else ''}")
        if r.episode_file and r.id != "R":
            lines.append(f"- No ritmo do episódio: `{r.episode_file}` (a mesma tomada cortada nas pausas e posta "
                         "nos tempos das falas do EP01)")
        if r.line_durations:
            lines.append("- Duração por fala (s): " + ", ".join(f"{k} {v}" for k, v in r.line_durations.items()))
            lines.append("- Cabe nas janelas do EP01: " + ("sim, todas" if not r.overflow else
                                                          "NÃO — " + "; ".join(r.overflow)))
        if r.transcript:
            lines.append(f"- Transcrição automática (pt): «{r.transcript}»")
        lines.append("")
    lines += ["## Transcrição automática", "", f"{rep['asr']}. Só sinaliza palavras trocadas; não mede naturalidade.",
              "", "## Aviso", "", LISTENING_NOTICE, ""]
    if len(gen) < len(results):
        lines += ["Amostras não geradas ficam pendentes até haver credencial e autorização para o serviço "
                  "(`--permitir-pago`); nenhuma voz foi simulada.", ""]
    return "\n".join(lines)
