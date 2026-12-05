"""Provedores locais: Piper (voz atual da série) e Kokoro-82M.

Os dois usam o fonemizador eSpeak NG ``pt-br``: as grafias fonéticas do
léxico escritas para o Piper (``Rêin Fáiv``) valem também para o Kokoro
(ver ``lexicon.ENGINE_KEYS``).
"""

from __future__ import annotations

from functools import lru_cache

import numpy as np

from rainv.audio.providers.base import Audio, ProviderError, TTSProvider, VoiceSpec
from rainv.production.manifest import VIDEOS

MODELS = VIDEOS / "audio" / "models"

# Kokoro v1.0 em ONNX (pesos hexgrad/Kokoro-82M, Apache-2.0), distribuídos pelo
# projeto kokoro-onnx (MIT): github.com/thewh1teagle/kokoro-onnx, release model-files-v1.0
KOKORO_FILES = {
    "kokoro-v1.0": ("kokoro-v1.0.onnx", "voices-v1.0.bin"),
}
KOKORO_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO_PT_VOICES = ("pm_alex", "pm_santa", "pf_dora")  # pm_* masculinas, pf_* feminina


class PiperProvider(TTSProvider):
    name = "piper"
    license_note = "piper-tts GPL-3.0-or-later (ferramenta); voz pt_BR-cadu-medium com dados CC0"

    def version(self) -> str:
        from rainv.audio import tts

        try:
            return tts.piper_version()
        except Exception:  # noqa: BLE001 - pacote opcional
            return ""

    def problems(self, voice: VoiceSpec) -> list[str]:
        from rainv.audio import tts

        out = super().problems(voice)
        onnx, cfg = tts.model_files(voice.voice)
        if not onnx.is_file() or not cfg.is_file():
            out.append(f"modelo {voice.voice} ausente em {MODELS} (produce.py narration NN --baixar-voz)")
        return out

    def _synthesize(self, text: str, voice: VoiceSpec) -> Audio:
        from piper_tts import SynthesisConfig

        from rainv.audio import tts

        o = voice.options
        cfg = SynthesisConfig(length_scale=o.get("length_scale", 1.0) / max(voice.speed, 1e-6),
                              noise_scale=o.get("noise_scale", 0.5), noise_w_scale=o.get("noise_w", 0.333),
                              sentence_silence=o.get("sentence_silence", 0.2), normalize_audio=True)
        chunks = list(tts._voice(voice.voice).synthesize(text, syn_config=cfg))
        if not chunks:
            raise ProviderError(f"o Piper não gerou áudio para {text!r}")
        pcm = np.concatenate([c.audio_int16_array for c in chunks]).astype(np.float32) / 32768
        return Audio(pcm, chunks[0].sample_rate)

    def phonemes(self, text: str, voice: VoiceSpec) -> str | None:
        from rainv.audio import tts

        return tts.phonemes(voice.voice, text)


@lru_cache(maxsize=2)
def _kokoro(model: str):
    from kokoro_onnx import Kokoro

    onnx, voices = (MODELS / f for f in KOKORO_FILES[model])
    return Kokoro(str(onnx), str(voices))


class KokoroProvider(TTSProvider):
    """Kokoro-82M (hexgrad, Apache-2.0) via ``kokoro-onnx``, em CPU.

    Ajustes suportados: ``speed`` (0,5–2,0). Não aceita direção de estilo.
    Vozes pt-BR: ``pm_alex`` e ``pm_santa`` (masculinas), ``pf_dora``.
    """

    name = "kokoro"
    license_note = ("pesos Kokoro-82M Apache-2.0; kokoro-onnx MIT; fonemização phonemizer-fork (GPL-3.0) + "
                    "eSpeak NG (GPL-3.0) — ferramentas, não distribuídas com os vídeos")

    def version(self) -> str:
        from importlib.metadata import PackageNotFoundError, version

        try:
            return version("kokoro-onnx")
        except PackageNotFoundError:
            return ""

    def problems(self, voice: VoiceSpec) -> list[str]:
        out = super().problems(voice)
        model = voice.model or "kokoro-v1.0"
        if model not in KOKORO_FILES:
            return out + [f"modelo Kokoro '{model}' desconhecido ({', '.join(KOKORO_FILES)})"]
        if not self.version():
            out.append("pacote kokoro-onnx não instalado (pip install -e \".[kokoro]\")")
        missing = [f for f in KOKORO_FILES[model] if not (MODELS / f).is_file()]
        if missing:
            out.append(f"arquivos ausentes em {MODELS}: {', '.join(missing)} (baixar de {KOKORO_URL})")
        if not 0.5 <= voice.speed <= 2.0:
            out.append(f"speed {voice.speed} fora de 0,5–2,0")
        return out

    def _synthesize(self, text: str, voice: VoiceSpec) -> Audio:
        k = _kokoro(voice.model or "kokoro-v1.0")
        if voice.voice not in k.get_voices():
            raise ProviderError(f"voz Kokoro '{voice.voice}' não existe")
        samples, sr = k.create(text, voice=voice.voice, speed=voice.speed, lang=voice.options.get("lang", "pt-br"))
        return Audio(samples, sr)

    def phonemes(self, text: str, voice: VoiceSpec) -> str | None:
        k = _kokoro(voice.model or "kokoro-v1.0")
        return k.tokenizer.phonemize(text, voice.options.get("lang", "pt-br"))
