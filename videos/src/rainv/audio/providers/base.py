"""Contrato comum dos motores de TTS (provedores).

Cada provedor recebe o texto JÁ PASSADO PELO LÉXICO e devolve áudio mono
em ponto flutuante. Léxico, cache, aparo de silêncio, sincronização,
mixagem, validação e relatórios ficam fora daqui, iguais para todos.

Regras de segurança aplicadas por todos os provedores de nuvem:

* credenciais só por variável de ambiente (nunca em arquivo do projeto);
* serviço pago só com autorização explícita (``--permitir-pago`` na CLI ou
  ``RAINV_TTS_ALLOW_PAID=1``); sem ela, :class:`PaidServiceNotAuthorized`;
* mensagens de erro nunca repetem a chave.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np

ALLOW_PAID_ENV = "RAINV_TTS_ALLOW_PAID"


class ProviderError(RuntimeError):
    """Falha do motor (modelo ausente, erro da API, resposta inválida)."""


class MissingCredentials(ProviderError):
    """A variável de ambiente com a credencial não está definida."""


class PaidServiceNotAuthorized(ProviderError):
    """Serviço pago sem autorização explícita do responsável."""


@dataclass
class VoiceSpec:
    """O que sintetizar: motor, voz, modelo e ajustes (só os suportados pelo motor)."""

    provider: str
    voice: str
    model: str = ""
    language: str = "pt-BR"
    speed: float = 1.0
    style: str = ""  # direção de voz em linguagem natural (só motores com suporte)
    options: dict = field(default_factory=dict)  # ajustes específicos do motor

    def key(self) -> dict:
        """Tudo o que muda o áudio (entra no hash do cache)."""
        return {"provider": self.provider, "voice": self.voice, "model": self.model, "language": self.language,
                "speed": self.speed, "style": self.style, "options": dict(sorted(self.options.items()))}


@dataclass
class Audio:
    samples: np.ndarray  # float32 mono em [-1, 1]
    sample_rate: int


def paid_allowed(explicit: bool | None = None) -> bool:
    if explicit is not None:
        return explicit
    return os.environ.get(ALLOW_PAID_ENV, "") == "1"


class TTSProvider:
    """Base dos adaptadores. Subclasses definem os atributos e :meth:`_synthesize`."""

    name: str = ""
    kind: str = "local"  # local | cloud
    paid: bool = False  # True: pode gerar cobrança (exige autorização)
    supports_style: bool = False
    credential_env: tuple[str, ...] = ()
    # chaves do léxico consultadas, em ordem (ver lexicon.ENGINE_KEYS)
    license_note: str = ""

    def __init__(self, allow_paid: bool | None = None):
        self.allow_paid = paid_allowed(allow_paid)

    # -------------------------------------------------- diagnóstico
    def problems(self, voice: VoiceSpec) -> list[str]:
        """O que impede a síntese agora (pacote, modelo, credencial, autorização)."""
        out = []
        missing = [k for k in self.credential_env if not os.environ.get(k)]
        if missing:
            out.append(f"credencial ausente: defina {', '.join(missing)} no ambiente (nunca em arquivo do projeto)")
        if self.paid and not self.allow_paid:
            out.append(f"serviço pago sem autorização: use --permitir-pago ou {ALLOW_PAID_ENV}=1")
        if voice.style and not self.supports_style:
            out.append(f"{self.name} não aceita direção de estilo; remova 'style'")
        return out

    def version(self) -> str:
        return ""

    def describe(self, voice: VoiceSpec) -> dict:
        """Origem registrada em cada arquivo gerado (sem segredos)."""
        return {"provider": self.name, "kind": self.kind, "paid": self.paid, "version": self.version(),
                **voice.key()}

    # -------------------------------------------------- síntese
    def synthesize(self, text: str, voice: VoiceSpec) -> Audio:
        if voice.provider != self.name:
            raise ProviderError(f"voz de '{voice.provider}' entregue ao provedor '{self.name}'")
        probs = self.problems(voice)
        if probs:
            exc = PaidServiceNotAuthorized if any("autorização" in p for p in probs) else (
                MissingCredentials if any("credencial" in p for p in probs) else ProviderError)
            raise exc(f"{self.name}: " + "; ".join(probs))
        audio = self._synthesize(text, voice)
        x = np.asarray(audio.samples, dtype=np.float32).reshape(-1)
        if x.size == 0 or not np.isfinite(x).all():
            raise ProviderError(f"{self.name}: áudio vazio ou inválido para {text!r}")
        return Audio(np.clip(x, -1.0, 1.0), int(audio.sample_rate))

    def _synthesize(self, text: str, voice: VoiceSpec) -> Audio:  # pragma: no cover - abstrato
        raise NotImplementedError

    def phonemes(self, text: str, voice: VoiceSpec) -> str | None:
        """Fonemas usados (motores baseados em eSpeak); None quando o motor não expõe."""
        return None
