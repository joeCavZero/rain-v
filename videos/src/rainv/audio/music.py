"""Trilha original da série RAIN-V, sintetizada por código (determinística).

"RAIN-V — Estudo" (``rainv-estudo``): música tecnológica leve, educativa e
otimista. Dó maior, 96 BPM (compasso de 2,5 s; 36 compassos = 90 s),
progressão I–V–vi–IV (C–G–Am–F) com acordes add9/7 suaves.

Camadas: pad (osciladores levemente desafinados, filtrados), arpejo dedilhado
em colcheias, baixo senoidal discreto, chimbal muito baixo nos contratempos
e um motivo de sino na abertura e no encerramento. Reverb por convolução com
resposta ao impulso sintética. Sem vocais, sem bateria agressiva, com o grave
cortado abaixo de 60 Hz e o baixo limitado.

Não há material de terceiros: notas, timbres e mixagem estão todos neste
arquivo. Mesmos parâmetros → mesmos bytes (gerador com semente fixa).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import signal

SR = 48_000
TRACKS = {"rainv-estudo"}


@dataclass(frozen=True)
class TrackInfo:
    id: str
    title: str
    author: str
    source: str
    license: str
    bpm: float
    key: str
    attribution: str


INFO = TrackInfo(
    id="rainv-estudo",
    title="RAIN-V — Estudo",
    author="Projeto RAIN-V (composição original gerada por código: videos/src/rainv/audio/music.py)",
    source="sintetizada localmente; nenhuma amostra ou faixa de terceiros",
    license="⚠ pendente — o repositório não tem LICENSE; a faixa segue a licença que o projeto adotar",
    bpm=96.0,
    key="Dó maior",
    attribution="não exigida (obra do próprio projeto)",
)


def midi(n: float) -> float:
    return 440.0 * 2 ** ((n - 69) / 12)


# Acordes (notas MIDI) e fundamentais do baixo, um por compasso, ciclo de 4.
C, G, AM, F = 0, 1, 2, 3
PAD = {C: [55, 60, 64, 67, 74], G: [55, 59, 62, 67, 69], AM: [57, 60, 64, 67, 71], F: [57, 60, 65, 67, 72]}
ARP = {C: [60, 64, 67, 72], G: [59, 62, 67, 71], AM: [60, 64, 69, 72], F: [60, 65, 69, 72]}
BASS = {C: 48, G: 43, AM: 45, F: 41}  # C3, G2, A2, F2
PROGRESSION = [C, G, AM, F]
ARP_PATTERN = [0, 1, 2, 3, 2, 1, 2, 3]
# motivo de sino (tempo em colcheias, nota MIDI): abertura e encerramento
BELL_OPEN = [(0, 76), (1, 79), (2, 84), (4, 83), (6, 79)]
BELL_CLOSE = [(0, 79), (1, 76), (2, 79), (3, 84), (6, 88)]


def _env(n: int, attack: float, release: float, sustain_n: int | None = None) -> np.ndarray:
    a = max(1, int(attack * SR))
    r = max(1, int(release * SR))
    s = n - a - r if sustain_n is None else sustain_n
    s = max(0, s)
    e = np.concatenate([np.linspace(0, 1, a, endpoint=False) ** 2, np.ones(s), np.linspace(1, 0, r) ** 2])
    return e[:n] if len(e) >= n else np.pad(e, (0, n - len(e)))


def _add(buf: np.ndarray, start: float, x: np.ndarray, gain: float = 1.0, pan: float = 0.0):
    """Soma ``x`` (mono) em ``buf`` (estéreo) a partir de ``start`` s, com pan de potência constante."""
    i = int(round(start * SR))
    if i >= buf.shape[0]:
        return
    x = x[: buf.shape[0] - i] * gain
    ang = (pan + 1) * np.pi / 4
    buf[i : i + len(x), 0] += x * np.cos(ang)
    buf[i : i + len(x), 1] += x * np.sin(ang)


def _pad_voice(f: float, dur: float, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    n = int(dur * SR)
    t = np.arange(n) / SR
    out = []
    for det in (-0.06, 0.06):  # desafinação em semitons (L/R)
        ff = f * 2 ** (det / 12)
        ph = rng.uniform(0, 2 * np.pi)
        x = sum(np.sin(2 * np.pi * k * ff * t + k * ph) / k ** 1.6 for k in range(1, 7))
        out.append(x)
    return out[0], out[1]


def _pluck(f: float, dur: float = 1.1) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.42)
         + 0.45 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t / 0.20)
         + 0.22 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t / 0.10)
         + 0.10 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t / 0.06))
    return x * _env(n, 0.006, 0.05)


def _bell(f: float, dur: float = 2.4) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.9)
         + 0.4 * np.sin(2 * np.pi * 2.76 * f * t) * np.exp(-t / 0.35)
         + 0.2 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t / 0.15))
    return x * _env(n, 0.004, 0.2)


def _bass(f: float, dur: float) -> np.ndarray:
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)
    return x * _env(n, 0.03, 0.25)


def _hat(rng: np.random.Generator) -> np.ndarray:
    n = int(0.09 * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    b, a = signal.butter(2, 7000 / (SR / 2), "highpass")
    return signal.lfilter(b, a, noise) * np.exp(-t / 0.025)


def _reverb(x: np.ndarray, rng: np.random.Generator, seconds: float = 1.8, wet: float = 0.22) -> np.ndarray:
    n = int(seconds * SR)
    t = np.arange(n) / SR
    decay = np.exp(-t * 6.9 / seconds)  # −60 dB em ``seconds``
    ir = rng.standard_normal((n, 2)) * decay[:, None]
    b, a = signal.butter(1, 5000 / (SR / 2), "lowpass")
    ir = signal.lfilter(b, a, ir, axis=0)
    ir /= np.sqrt((ir ** 2).sum(axis=0))
    out = np.stack([signal.fftconvolve(x[:, c], ir[:, c])[: len(x)] for c in range(2)], axis=1)
    return (1 - wet) * x + wet * out


def _ramp(n_total: int, points: list[tuple[float, float]]) -> np.ndarray:
    """Curva de ganho linear por trechos: [(tempo s, ganho)]."""
    ts = np.array([p[0] for p in points]) * SR
    gs = np.array([p[1] for p in points])
    return np.interp(np.arange(n_total), ts, gs)


def render(duration: float = 90.0, track: str = "rainv-estudo", seed: int = 2026) -> np.ndarray:
    """Trilha estéreo float64 em ``SR`` Hz com exatamente ``round(duration·SR)`` amostras."""
    if track not in TRACKS:
        raise ValueError(f"trilha desconhecida: {track!r} (disponíveis: {', '.join(sorted(TRACKS))})")
    rng = np.random.default_rng(seed)
    n_total = int(round(duration * SR))
    beat = 60.0 / INFO.bpm
    bar = 4 * beat
    n_bars = int(np.ceil(duration / bar))

    pad = np.zeros((n_total, 2))
    arp = np.zeros((n_total, 2))
    bass = np.zeros((n_total, 2))
    hats = np.zeros((n_total, 2))
    bells = np.zeros((n_total, 2))

    for b in range(n_bars):
        chord = PROGRESSION[b % 4] if b < n_bars - 2 else C  # resolve em Dó no fim
        t0 = b * bar
        for note in PAD[chord]:
            left, right = _pad_voice(midi(note), bar + 1.2, rng)
            env = _env(len(left), 0.7, 1.1)
            _add(pad, t0, left * env, 0.04, -0.6)
            _add(pad, t0, right * env, 0.04, 0.6)
        notes = ARP[chord]
        for k, idx in enumerate(ARP_PATTERN):
            accent = 1.0 if k % 2 == 0 else 0.75
            _add(arp, t0 + k * beat / 2, _pluck(midi(notes[idx] + 12)), 0.10 * accent, -0.35 if k % 2 else 0.35)
        for half in range(2):
            _add(bass, t0 + half * 2 * beat, _bass(midi(BASS[chord]), 2 * beat), 0.07)
        for k in range(4):
            _add(hats, t0 + k * beat + beat / 2, _hat(rng), 0.05, 0.25)

    for k, note in BELL_OPEN:
        _add(bells, 0.25 + k * beat / 2, _bell(midi(note)), 0.10, 0.2)
    close_t = (n_bars - 2) * bar
    for k, note in BELL_CLOSE:
        _add(bells, close_t + 0.2 + k * beat / 2, _bell(midi(note)), 0.10, -0.2)

    # pad: filtro passa-baixa suave
    b_lp, a_lp = signal.butter(2, 3800 / (SR / 2), "lowpass")
    pad = signal.lfilter(b_lp, a_lp, pad, axis=0)
    # arranjo: camadas entram/saem em rampas de 1 compasso (sem saltos de intensidade)
    end = duration
    arp_gain = _ramp(n_total, [(0, 0), (bar * 1.0, 0), (bar * 2.0, 1), (end - bar * 2.0, 1), (end - bar * 1.2, 0.35), (end, 0.35)])
    bass_gain = _ramp(n_total, [(0, 0), (bar * 1.5, 0), (bar * 2.5, 1), (end - bar * 2.0, 1), (end - bar * 1.0, 0.6), (end, 0.6)])
    hat_gain = _ramp(n_total, [(0, 0), (bar * 3.0, 0), (bar * 4.0, 1), (end - bar * 3.0, 1), (end - bar * 2.0, 0), (end, 0)])
    mix = pad + arp * arp_gain[:, None] + bass * bass_gain[:, None] + hats * hat_gain[:, None] + bells
    mix = _reverb(mix, rng)
    b_hp, a_hp = signal.butter(2, 60 / (SR / 2), "highpass")
    mix = signal.lfilter(b_hp, a_hp, mix, axis=0)
    peak = np.max(np.abs(mix))
    return mix / peak * 0.5  # o nível final é definido na mixagem (loudness)
