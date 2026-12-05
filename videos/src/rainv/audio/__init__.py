"""Áudio dos episódios: narração (TTS local), trilha original e mixagem.

* :mod:`rainv.audio.narration` — ``audio/epNN/audio.toml``: falas, tempos,
  voz, léxico; geração e verificação de encaixe das falas.
* :mod:`rainv.audio.tts` — Piper (local, offline depois do download do modelo).
* :mod:`rainv.audio.music` — trilha original sintetizada por código.
* :mod:`rainv.audio.mixing` — loudness (EBU R128 via FFmpeg), ducking,
  fades, mixagem final e multiplexação com o vídeo.
"""
