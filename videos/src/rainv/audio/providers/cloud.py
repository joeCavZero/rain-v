"""Provedores de nuvem (pagos ou com cota): OpenAI, ElevenLabs, Google Cloud e Azure.

Os adaptadores usam só a biblioteca padrão (``urllib``): nenhum SDK é
dependência do projeto. Nada aqui roda sem as DUAS condições:

1. a credencial na variável de ambiente indicada em ``credential_env``;
2. autorização explícita para serviço pago (``--permitir-pago`` /
   ``RAINV_TTS_ALLOW_PAID=1``).

Todos pedem PCM 16 bits mono a 24 kHz, para não depender de decodificador.

**Estado (Fase 7):** sem credenciais no ambiente, estes adaptadores NÃO foram
exercitados contra os serviços reais; os testes cobrem montagem do pedido,
leitura da resposta e tratamento de falhas com um transporte simulado. A
primeira chamada real deve ser conferida (formato, voz, idioma) antes de
gerar episódios.
"""

from __future__ import annotations

import base64
import io
import json
import os
import urllib.error
import urllib.request
import wave
from typing import Callable
from xml.sax.saxutils import escape

import numpy as np

from rainv.audio.providers.base import Audio, ProviderError, TTSProvider, VoiceSpec

TIMEOUT = 120  # s
PCM_RATE = 24000

# transporte: (url, headers, corpo) → (status, corpo da resposta). Substituível nos testes.
Transport = Callable[[str, dict, bytes], tuple[int, bytes]]


def http_post(url: str, headers: dict, body: bytes) -> tuple[int, bytes]:
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:  # noqa: S310 - URL fixa https
            return resp.status, resp.read()
    except urllib.error.HTTPError as err:
        return err.code, err.read()
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        raise ProviderError(f"falha de rede: {getattr(err, 'reason', err)}") from err


def pcm16(data: bytes, rate: int = PCM_RATE) -> Audio:
    if len(data) < 2:
        raise ProviderError("resposta sem áudio")
    x = np.frombuffer(data[: len(data) // 2 * 2], dtype="<i2").astype(np.float32) / 32768
    return Audio(x, rate)


def wav_bytes(data: bytes) -> Audio:
    try:
        with wave.open(io.BytesIO(data), "rb") as w:
            if w.getsampwidth() != 2:
                raise ProviderError("WAV da resposta não é 16 bits")
            ch, sr = w.getnchannels(), w.getframerate()
            x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768
    except wave.Error as err:
        raise ProviderError(f"WAV inválido na resposta: {err}") from err
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return Audio(x, sr)


def _api_error(name: str, status: int, body: bytes) -> ProviderError:
    try:
        detail = json.loads(body.decode("utf-8", "replace"))
        detail = detail.get("error", detail.get("detail", detail))
        if isinstance(detail, dict):
            detail = detail.get("message", detail.get("status", "")) or json.dumps(detail)[:200]
    except (ValueError, AttributeError):
        detail = body[:200].decode("utf-8", "replace")
    hint = {401: "credencial recusada", 403: "sem permissão para este recurso", 429: "cota ou limite de taxa",
            400: "pedido inválido (voz, idioma ou parâmetro)"}.get(status, "erro do serviço")
    return ProviderError(f"{name}: HTTP {status} — {hint}: {str(detail)[:200]}")


class CloudProvider(TTSProvider):
    kind = "cloud"
    paid = True

    def __init__(self, allow_paid: bool | None = None, transport: Transport | None = None):
        super().__init__(allow_paid)
        self.transport = transport or http_post

    def _key(self, env: str) -> str:
        return os.environ[env]

    def _post(self, url: str, headers: dict, body: bytes) -> bytes:
        status, data = self.transport(url, headers, body)
        if status != 200:
            raise _api_error(self.name, status, data)
        return data


class OpenAIProvider(CloudProvider):
    """``/v1/audio/speech``. Aceita ``style`` (campo ``instructions``) nos modelos gpt-4o-*-tts."""

    name = "openai"
    supports_style = True
    credential_env = ("OPENAI_API_KEY",)
    license_note = "API paga (cobrança por token); termos da OpenAI: informar ao público que a voz é sintética"
    URL = "https://api.openai.com/v1/audio/speech"

    def _synthesize(self, text: str, voice: VoiceSpec) -> Audio:
        body = {"model": voice.model or "gpt-4o-mini-tts", "voice": voice.voice, "input": text,
                "response_format": "pcm", "speed": voice.speed}
        if voice.style:
            body["instructions"] = voice.style
        headers = {"Authorization": f"Bearer {self._key('OPENAI_API_KEY')}", "Content-Type": "application/json"}
        return pcm16(self._post(self.URL, headers, json.dumps(body).encode()))


class ElevenLabsProvider(CloudProvider):
    """``/v1/text-to-speech/{voice_id}``. ``options``: stability, similarity_boost, style_exaggeration."""

    name = "elevenlabs"
    credential_env = ("ELEVENLABS_API_KEY",)
    license_note = "plano gratuito: sem uso comercial e com atribuição; uso comercial a partir do plano Starter"
    URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}?output_format=pcm_24000"

    def _synthesize(self, text: str, voice: VoiceSpec) -> Audio:
        o = voice.options
        body = {"text": text, "model_id": voice.model or "eleven_multilingual_v2", "language_code": "pt",
                "voice_settings": {"stability": o.get("stability", 0.5), "similarity_boost": o.get("similarity_boost", 0.75),
                                   "style": o.get("style_exaggeration", 0.0), "use_speaker_boost": True,
                                   "speed": voice.speed}}
        headers = {"xi-api-key": self._key("ELEVENLABS_API_KEY"), "Content-Type": "application/json"}
        return pcm16(self._post(self.URL.format(voice=voice.voice), headers, json.dumps(body).encode()))


class GoogleProvider(CloudProvider):
    """``texttospeech.googleapis.com/v1/text:synthesize`` (Chirp 3: HD, ex.: ``pt-BR-Chirp3-HD-Charon``).

    Com ``model`` (ex.: ``gemini-2.5-flash-tts``) usa o Gemini-TTS, que aceita
    ``style`` como prompt; sem ``model``, a voz Chirp 3: HD não aceita estilo.
    """

    name = "google"
    supports_style = True
    credential_env = ("GOOGLE_TTS_API_KEY",)
    license_note = "Google Cloud: cota gratuita mensal por tipo de voz, depois cobrança por caractere"
    URL = "https://texttospeech.googleapis.com/v1/text:synthesize"

    def problems(self, voice: VoiceSpec) -> list[str]:
        out = super().problems(voice)
        if voice.style and not voice.model:
            out.append("estilo só com modelo Gemini-TTS (defina 'model'); Chirp 3: HD não aceita prompt")
        return out

    def _synthesize(self, text: str, voice: VoiceSpec) -> Audio:
        v = {"languageCode": voice.language, "name": voice.voice}
        inp = {"text": text}
        if voice.model:
            v["modelName"] = voice.model
            if voice.style:
                inp["prompt"] = voice.style
        body = {"input": inp, "voice": v,
                "audioConfig": {"audioEncoding": "LINEAR16", "sampleRateHertz": PCM_RATE, "speakingRate": voice.speed}}
        headers = {"X-Goog-Api-Key": self._key("GOOGLE_TTS_API_KEY"), "Content-Type": "application/json"}
        data = self._post(self.URL, headers, json.dumps(body).encode())
        try:
            raw = base64.b64decode(json.loads(data)["audioContent"])
        except (ValueError, KeyError) as err:
            raise ProviderError(f"google: resposta sem audioContent ({err})") from err
        return wav_bytes(raw) if raw[:4] == b"RIFF" else pcm16(raw)


class AzureProvider(CloudProvider):
    """Azure AI Speech (SSML). Voz ex.: ``pt-BR-AntonioNeural``. Região em ``AZURE_SPEECH_REGION``."""

    name = "azure"
    credential_env = ("AZURE_SPEECH_KEY", "AZURE_SPEECH_REGION")
    license_note = "Azure: direitos de uso comercial da saída no nível pago (o F0 é para avaliação)"

    def _synthesize(self, text: str, voice: VoiceSpec) -> Audio:
        rate = f"{(voice.speed - 1) * 100:+.0f}%"
        ssml = (f'<speak version="1.0" xml:lang="{voice.language}"><voice name="{escape(voice.voice)}">'
                f'<prosody rate="{rate}">{escape(text)}</prosody></voice></speak>')
        url = f"https://{self._key('AZURE_SPEECH_REGION')}.tts.speech.microsoft.com/cognitiveservices/v1"
        headers = {"Ocp-Apim-Subscription-Key": self._key("AZURE_SPEECH_KEY"),
                   "Content-Type": "application/ssml+xml", "X-Microsoft-OutputFormat": "riff-24khz-16bit-mono-pcm",
                   "User-Agent": "rainv-videos"}
        return wav_bytes(self._post(url, headers, ssml.encode("utf-8")))
