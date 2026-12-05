"""Mixagem: narração + trilha, com loudness EBU R128, ducking, fades e limite de pico.

Etapas (:func:`mix`):

1. **Narração**: cada fala (WAV mono do Piper) é reamostrada para 48 kHz e
   posicionada no seu ``start``; a faixa de fala inteira é normalizada para
   ``speech_lufs`` (medido só sobre as falas, sem os silêncios).
2. **Trilha**: normalizada para o mesmo alvo e depois atenuada por uma curva
   de ganho em dB: ``music_open_db`` nas cenas 1 e 8, ``music_body_db`` nos
   respiros das cenas 2–7 e ``music_duck_db`` sob a fala (``music_open_duck_db``
   na abertura e no encerramento). Ducking com rampas de ``duck_attack`` antes
   e ``duck_release`` depois da fala; pausas menores que ``duck_hold`` não
   levantam a trilha; transições de seção em rampas de 1 s. Fades nas pontas.
3. **Soma e limites**: ganho final para ``final_lufs`` e limitador com
   antecipação 0,5 dB abaixo de ``true_peak_max`` (pico verdadeiro estimado
   com sobreamostragem 4×; só age em picos isolados da voz). Nunca há clipping.

As medições de loudness usam o filtro ``ebur128`` do FFmpeg (subprocess com
argumentos em lista).
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
from scipy import signal
from scipy.io import wavfile

from rainv.audio import music as music_mod
from rainv.audio.narration import Script
from rainv.audio.tts import read_wav
from rainv.production.media import MediaError, require
from rainv.utils.storyboard import ScenePlan

SR = music_mod.SR


@dataclass
class Loudness:
    integrated: float  # LUFS
    lra: float  # LU
    true_peak: float  # dBTP


def measure(x: np.ndarray, sr: int = SR) -> Loudness:
    """EBU R128 (FFmpeg ``ebur128=peak=true``) de um sinal float (mono ou estéreo)."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "m.wav"
        wavfile.write(p, sr, np.asarray(x, dtype=np.float32))
        return measure_file(p)


def measure_file(path: Path) -> Loudness:
    cmd = [require("ffmpeg"), "-hide_banner", "-nostdin", "-i", str(path), "-map", "0:a:0",
           "-af", "ebur128=peak=true", "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise MediaError(f"ebur128 falhou em {path}: {res.stderr.strip()[-300:]}")
    tail = res.stderr[res.stderr.rfind("Summary:"):]

    def grab(label):
        m = re.search(rf"{label}:\s+(-?[\d.]+|-inf)", tail)
        if not m:
            raise MediaError(f"ebur128: '{label}' ausente na saída para {path}")
        return float("-inf") if m.group(1) == "-inf" else float(m.group(1))

    return Loudness(grab("I"), grab("LRA"), grab("Peak"))


def db(g: float) -> float:
    return 10 ** (g / 20)


def speech_track(script: Script, takes: dict, n: int) -> tuple[np.ndarray, list[tuple[float, float]]]:
    """Faixa mono de fala (48 kHz) e os intervalos (início, fim) de cada fala."""
    out = np.zeros(n)
    spans = []
    for ln in script.lines:
        x, sr = read_wav(script.wav(ln))
        if sr != SR:
            from math import gcd

            g = gcd(SR, sr)
            x = signal.resample_poly(x, SR // g, sr // g)
        i = int(round(ln.start * SR))
        seg = x[: max(0, n - i)]
        out[i:i + len(seg)] += seg
        spans.append((ln.start, ln.start + len(x) / SR))
    return out, spans


def merge_spans(spans: list[tuple[float, float]], hold: float) -> list[tuple[float, float]]:
    """Une intervalos separados por menos de ``hold`` s."""
    out: list[list[float]] = []
    for a, b in sorted(spans):
        if out and a - out[-1][1] < hold:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return [(a, b) for a, b in out]


def music_gain_curve(script: Script, spans: list[tuple[float, float]], plan: list[ScenePlan], n: int) -> np.ndarray:
    """Curva de ganho (dB) da trilha por amostra — base por seção, ducking, fades."""
    m = script.mix
    t = np.arange(n) / SR
    first, last = plan[0], plan[-1]
    # base: aberto na 1ª e na última cena, discreto no corpo; transições de 1 s
    open_end, close_start = first.end, last.start

    def sections(open_db: float, body_db: float) -> np.ndarray:
        return np.interp(t, [open_end, open_end + 1.0, close_start - 1.0, close_start],
                         [open_db, body_db, body_db, open_db])

    base = sections(m.music_open_db, m.music_body_db)
    # ducking: sob a fala a trilha vai ao nível-alvo (mais leve na abertura e no
    # encerramento); falas separadas por menos de ``duck_hold`` s formam um só
    # bloco (a trilha não sobe e desce em pausas curtas).
    target = sections(m.music_open_duck_db, m.music_duck_db)
    shape = np.zeros(n)
    for a, b in merge_spans(spans, m.duck_hold):
        shape = np.maximum(shape, np.interp(t, [a - m.duck_attack, a, b, b + m.duck_release], [0, 1, 1, 0],
                                            left=0, right=0))
    gain = base + shape * (np.minimum(target, base) - base)
    # fades nas pontas (em dB, com piso de −80)
    fi = np.clip(t / m.fade_in, 1e-4, 1) if m.fade_in > 0 else np.ones(n)
    fo = np.clip((t[-1] + 1 / SR - t) / m.fade_out, 1e-4, 1) if m.fade_out > 0 else np.ones(n)
    gain += 20 * np.log10(fi * fo)
    return gain


def limit(x: np.ndarray, ceiling_db: float, lookahead: float = 0.003, release: float = 0.08,
          oversample: int = 4) -> tuple[np.ndarray, float]:
    """Limitador com antecipação (ligado nos dois canais), por pico verdadeiro estimado.

    O pico entre amostras é estimado com ``oversample``×; o ganho por bloco de
    1 ms é o mínimo exigido numa janela de ±``lookahead`` e volta em
    ``release`` s. Garante |x| ≤ teto (no sinal sobreamostrado). Devolve o
    sinal e a maior redução aplicada (dB).
    """
    ceiling = db(ceiling_db)
    mono_peak = np.max(np.abs(x), axis=1) if x.ndim == 2 else np.abs(x)
    over = signal.resample_poly(x, oversample, 1, axis=0)
    op = np.max(np.abs(over), axis=1) if over.ndim == 2 else np.abs(over)
    tp = np.maximum(mono_peak, op[: len(op) // oversample * oversample].reshape(-1, oversample).max(axis=1)[: len(x)])
    need = np.minimum(1.0, ceiling / np.maximum(tp, 1e-9))
    if need.min() >= 1.0:
        return x, 0.0
    blk = int(0.001 * SR)
    nb = int(np.ceil(len(x) / blk))
    padded = np.pad(need, (0, nb * blk - len(need)), constant_values=1.0)
    g = padded.reshape(nb, blk).min(axis=1)
    la = max(1, int(round(lookahead / 0.001)))
    g = np.array([g[max(0, i - la):i + la + 1].min() for i in range(nb)])
    a = np.exp(-0.001 / release)
    out = np.empty(nb)
    cur = 1.0
    for i in range(nb):
        cur = min(g[i], 1.0 - (1.0 - cur) * a)
        out[i] = cur
    gs = np.interp(np.arange(len(x)) / blk, np.arange(nb), out)
    gs = np.minimum(gs, np.repeat(out, blk)[: len(x)])
    y = x * (gs[:, None] if x.ndim == 2 else gs)
    return y, float(-20 * np.log10(out.min()))


@dataclass
class MixReport:
    duration: float
    sample_rate: int
    speech_raw: Loudness
    music_raw: Loudness
    speech_gain_db: float
    music_gain_db: float
    final: Loudness
    final_gain_db: float
    music_under_speech_lufs: float
    music_in_gaps_lufs: float
    speech_minus_music_db: float
    sample_peak_dbfs: float
    limiter_max_db: float
    params: dict
    music: dict

    def as_dict(self) -> dict:
        return asdict(self)


def load_music(script: Script, duration: float) -> tuple[np.ndarray, dict]:
    mu = script.music
    if mu.file:
        from rainv.production.manifest import VIDEOS

        sr, raw = wavfile.read(VIDEOS / mu.file)
        x = raw.astype(np.float64)
        if raw.dtype.kind in "iu":
            x /= float(np.iinfo(raw.dtype).max) + 1
        if x.ndim == 1:
            x = np.stack([x, x], 1)
        if sr != SR:
            from math import gcd

            g = gcd(SR, sr)
            x = signal.resample_poly(x, SR // g, sr // g, axis=0)
        n = int(round(duration * SR))
        if len(x) < n:
            raise MediaError(f"trilha {mu.file} tem {len(x) / SR:.2f} s; o vídeo precisa de {duration:.2f} s")
        info = {k: v for k, v in asdict(mu).items() if v}
        return x[:n], info
    track = mu.track or "rainv-estudo"
    return music_mod.render(duration, track), asdict(music_mod.INFO)


def mix(script: Script, takes: dict, plan: list[ScenePlan], duration: float, out: Path) -> MixReport:
    """Gera ``out`` (WAV estéreo float32, 48 kHz, exatamente ``duration`` s)."""
    m = script.mix
    n = int(round(duration * SR))
    speech, spans = speech_track(script, takes, n)
    voiced = np.concatenate([speech[int(a * SR):int(b * SR)] for a, b in spans])
    speech_raw = measure(voiced)
    g_speech = m.speech_lufs - speech_raw.integrated
    speech *= db(g_speech)

    mus, mus_info = load_music(script, duration)
    music_raw = measure(mus)
    g_music = m.speech_lufs - music_raw.integrated
    curve = music_gain_curve(script, spans, plan, n)
    mus = mus * db(g_music) * (10 ** (curve / 20))[:, None]

    under = np.zeros(n, bool)
    for a, b in spans:
        under[int(a * SR):int(b * SR)] = True
    body = np.zeros(n, bool)
    body[int(plan[0].end * SR):int(plan[-1].start * SR)] = True
    gaps = body & ~under
    for a, b in spans:  # exclui as rampas de ducking da medida dos respiros
        gaps[max(0, int((a - m.duck_attack) * SR)):int((b + m.duck_release) * SR)] = False
    mus_under = measure(mus[under]).integrated
    mus_gaps = measure(mus[gaps]).integrated if gaps.sum() > 3 * SR else float("nan")

    stereo = mus + speech[:, None]
    pre = measure(stereo)
    g_final = m.final_lufs - pre.integrated
    stereo *= db(g_final)
    # limitador 0,5 dB abaixo do teto: margem para a codificação AAC
    stereo, lim_db = limit(stereo, m.true_peak_max - 0.5)
    peak = float(np.max(np.abs(stereo)))
    if peak >= 1.0:
        raise MediaError(f"clipping na mixagem (pico {peak:.3f})")
    out.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(out, SR, stereo.astype(np.float32))
    final = measure_file(out)
    return MixReport(duration=n / SR, sample_rate=SR, speech_raw=speech_raw, music_raw=music_raw,
                     speech_gain_db=round(g_speech, 2), music_gain_db=round(g_music, 2), final=final,
                     final_gain_db=round(g_final, 2), music_under_speech_lufs=round(mus_under + g_final, 2),
                     music_in_gaps_lufs=round(mus_gaps + g_final, 2),
                     speech_minus_music_db=round((m.speech_lufs + g_final) - (mus_under + g_final), 2),
                     sample_peak_dbfs=round(20 * np.log10(peak), 2), limiter_max_db=round(lim_db, 2),
                     params=asdict(m), music=mus_info)


def write_report(rep: MixReport, path: Path) -> None:
    path.write_text(json.dumps(rep.as_dict(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def mux(video: Path, audio: Path, out: Path, bitrate: str = "192k") -> Path:
    """Copia o vídeo (sem recodificar) e codifica o áudio em AAC 48 kHz."""
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.mp4")
    cmd = [require("ffmpeg"), "-v", "error", "-nostdin", "-y", "-i", str(video), "-i", str(audio),
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", bitrate, "-ar", str(SR),
           "-ac", "2", "-movflags", "+faststart", str(tmp)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not tmp.is_file():
        tmp.unlink(missing_ok=True)
        raise MediaError(f"falha ao juntar vídeo e áudio: {res.stderr.strip()[-400:]}")
    tmp.replace(out)
    return out
