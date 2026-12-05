"""Síntese de fala com Piper (TTS neural local, ``piper-tts``).

Os modelos (``.onnx`` + ``.onnx.json``, ~63 MB cada) ficam em
``videos/audio/models/`` (ignorado pelo Git). Nada é baixado sem pedido
explícito: :func:`download_model` só roda via ``produce.py narration NN
--baixar-voz``.

O Piper **não** gera bytes idênticos entre execuções (o modelo injeta ruído
na inferência). Por isso as falas aprovadas são preservadas como WAV
versionado em ``audio/epNN/voice/``, com hash em ``takes.json``.
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import wave
from functools import lru_cache
from pathlib import Path

import numpy as np

from rainv.production.manifest import VIDEOS

MODELS = VIDEOS / "audio" / "models"
SILENCE_DB = -50.0  # limiar (dBFS, RMS em 10 ms) para aparar silêncio nas pontas
EDGE_PAD = 0.04  # s mantidos antes/depois da fala ao aparar


class TTSError(RuntimeError):
    pass


def model_files(model: str) -> tuple[Path, Path]:
    return MODELS / f"{model}.onnx", MODELS / f"{model}.onnx.json"


def piper_version() -> str:
    from importlib.metadata import version

    return version("piper-tts")


def download_model(model: str) -> Path:
    """Baixa o modelo (repositório oficial rhasspy/piper-voices no Hugging Face)."""
    MODELS.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "piper_tts.download_voices", "--data-dir", str(MODELS), model]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    onnx, cfg = model_files(model)
    if res.returncode != 0 or not onnx.is_file() or not cfg.is_file():
        raise TTSError(f"falha ao baixar a voz {model}: {res.stderr.strip()[-400:]}")
    return onnx


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


@lru_cache(maxsize=4)
def _voice(model: str):
    onnx, cfg = model_files(model)
    if not onnx.is_file() or not cfg.is_file():
        raise TTSError(f"modelo de voz {model} não encontrado em {MODELS} — "
                       f"baixe com: produce.py narration NN --baixar-voz")
    from piper_tts import PiperVoice

    return PiperVoice.load(onnx, config_path=cfg)


def phonemes(model: str, text: str) -> str:
    """Fonemas (eSpeak) que o Piper usará, frase a frase — para conferir a pronúncia."""
    return " | ".join("".join(sentence) for sentence in _voice(model).phonemize(text))


def synthesize(model: str, text: str, out: Path, *, length_scale: float, noise_scale: float, noise_w: float,
               sentence_silence: float) -> tuple[float, int]:
    """Gera ``out`` (WAV mono 16 bits) aparando o silêncio das pontas.

    Devolve (duração em s, taxa de amostragem).
    """
    from piper_tts import SynthesisConfig

    voice = _voice(model)
    cfg = SynthesisConfig(length_scale=length_scale, noise_scale=noise_scale, noise_w_scale=noise_w,
                          sentence_silence=sentence_silence, normalize_audio=True)
    chunks = list(voice.synthesize(text, syn_config=cfg))
    if not chunks:
        raise TTSError(f"o Piper não gerou áudio para: {text!r}")
    sr = chunks[0].sample_rate
    pcm = np.concatenate([c.audio_int16_array for c in chunks]).astype(np.int16)
    pcm = trim(pcm, sr)
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())
    return len(pcm) / sr, sr


def trim(pcm: np.ndarray, sr: int) -> np.ndarray:
    """Apara o silêncio das pontas, mantendo ``EDGE_PAD`` e um fade de 5 ms.

    O limiar é baixo (−50 dBFS) e a margem preserva consoantes finais fracas:
    nenhuma palavra é cortada (ver ``tests/test_audio.py``).
    """
    x = pcm.astype(np.float64) / 32768
    hop = int(0.01 * sr)
    n = len(x) // hop
    if n == 0:
        return pcm
    rms = np.sqrt(np.mean(x[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    voiced = np.nonzero(20 * np.log10(rms) > SILENCE_DB)[0]
    if len(voiced) == 0:
        return pcm
    pad = int(EDGE_PAD * sr)
    a = max(0, voiced[0] * hop - pad)
    b = min(len(x), (voiced[-1] + 1) * hop + pad)
    y = x[a:b].copy()
    f = min(int(0.005 * sr), len(y) // 2)
    if f:
        y[:f] *= np.linspace(0, 1, f)
        y[-f:] *= np.linspace(1, 0, f)
    return np.clip(np.round(y * 32768), -32768, 32767).astype(np.int16)


def read_wav(path: Path) -> tuple[np.ndarray, int]:
    """WAV mono 16 bits → (float64 em [−1, 1], taxa)."""
    with wave.open(str(path), "rb") as w:
        if w.getsampwidth() != 2 or w.getnchannels() != 1:
            raise TTSError(f"{path}: esperado WAV mono 16 bits")
        sr = w.getframerate()
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16)
    return data.astype(np.float64) / 32768, sr
