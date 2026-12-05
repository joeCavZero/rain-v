"""Síntese com cache e registro de origem, comum a todos os motores.

A chave do cache é o SHA-256 de: motor, voz, modelo, idioma, velocidade,
estilo, ajustes do motor, versão do motor e texto ENVIADO ao TTS (após o
léxico). Mesmo pedido → o mesmo arquivo, sem nova chamada (nem crédito de
API). ``refresh=True`` ignora o cache e grava uma nova tomada.

Cache: ``videos/renders/tts_cache/<motor>/<hash>.wav`` + ``.json`` (ignorado
pelo Git; as falas APROVADAS continuam versionadas em ``audio/epNN/voice/``).
"""

from __future__ import annotations

import hashlib
import json
import shutil
import wave
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from rainv.audio.providers import TTSProvider, VoiceSpec
from rainv.production.manifest import VIDEOS

CACHE_ROOT = VIDEOS / "renders" / "tts_cache"


@dataclass
class Rendered:
    path: Path
    duration: float
    sample_rate: int
    cache_hit: bool
    origin: dict


def cache_key(provider: TTSProvider, voice: VoiceSpec, text: str) -> str:
    blob = {"text": text, "engine_version": provider.version(), **voice.key()}
    return hashlib.sha256(json.dumps(blob, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def write_wav(path: Path, x: np.ndarray, sr: int) -> None:
    pcm = np.clip(np.round(np.asarray(x, dtype=np.float64) * 32768), -32768, 32767).astype(np.int16)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def to_int16(x: np.ndarray) -> np.ndarray:
    return np.clip(np.round(np.asarray(x, dtype=np.float64) * 32768), -32768, 32767).astype(np.int16)


def render(provider: TTSProvider, voice: VoiceSpec, text: str, out: Path | None = None, *, trim: bool = True,
           refresh: bool = False, cache_root: Path | None = None) -> Rendered:
    """Sintetiza ``text`` (já com léxico) e devolve o WAV (16 bits mono), usando o cache.

    Com ``out``, copia o resultado para lá. ``trim`` apara o silêncio das
    pontas com a mesma regra da narração (:func:`rainv.audio.tts.trim`).
    """
    from rainv.audio.tts import trim as trim_pcm

    key = cache_key(provider, voice, text)
    cdir = (cache_root or CACHE_ROOT) / provider.name
    wav, meta_path = cdir / f"{key}{'' if trim else '-raw'}.wav", cdir / f"{key}{'' if trim else '-raw'}.json"
    hit = wav.is_file() and meta_path.is_file() and not refresh
    if hit:
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
    else:
        audio = provider.synthesize(text, voice)
        pcm = to_int16(audio.samples)
        if trim:
            pcm = trim_pcm(pcm, audio.sample_rate)
        write_wav(wav, pcm.astype(np.float64) / 32768, audio.sample_rate)
        meta = {"origin": provider.describe(voice), "text": text, "cache_key": key,
                "sample_rate": audio.sample_rate, "duration": round(len(pcm) / audio.sample_rate, 4),
                "trimmed": trim, "generated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        meta_path.write_text(json.dumps(meta, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    dest = wav
    if out is not None:
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(wav, out)
        dest = out
    return Rendered(dest, meta["duration"], meta["sample_rate"], hit, meta["origin"])
