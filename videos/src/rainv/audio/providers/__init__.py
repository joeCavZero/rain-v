"""Motores de TTS da série (adaptadores com contrato comum em :mod:`.base`).

Uso::

    from rainv.audio import providers
    p = providers.get("kokoro")
    audio = p.synthesize("texto já passado pelo léxico", providers.VoiceSpec("kokoro", "pm_alex"))

A geração com cache, aparo e registro de origem fica em
:func:`rainv.audio.cache.render`.
"""

from __future__ import annotations

from rainv.audio.providers.base import (ALLOW_PAID_ENV, Audio, MissingCredentials, PaidServiceNotAuthorized,
                                        ProviderError, TTSProvider, VoiceSpec)
from rainv.audio.providers.cloud import AzureProvider, ElevenLabsProvider, GoogleProvider, OpenAIProvider
from rainv.audio.providers.local import KokoroProvider, PiperProvider

REGISTRY: dict[str, type[TTSProvider]] = {
    p.name: p for p in (PiperProvider, KokoroProvider, OpenAIProvider, ElevenLabsProvider, GoogleProvider,
                        AzureProvider)
}


def get(name: str, **kwargs) -> TTSProvider:
    try:
        cls = REGISTRY[name]
    except KeyError:
        raise ProviderError(f"motor de TTS '{name}' desconhecido (use {', '.join(REGISTRY)})") from None
    return cls(**kwargs)


__all__ = ["ALLOW_PAID_ENV", "Audio", "MissingCredentials", "PaidServiceNotAuthorized", "ProviderError",
           "REGISTRY", "TTSProvider", "VoiceSpec", "get"]
