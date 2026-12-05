#!/usr/bin/env python3
"""Transcrição automática de amostras de pronúncia (faster-whisper), para SINALIZAR suspeitas.

Roda num Python à parte que já tenha ``faster-whisper`` (não é dependência do
projeto e não é instalado por nenhum script). Chamado por
``rainv.audio.pronunciation.transcribe``:

    <python-com-faster-whisper> -I videos/tools/asr_transcribe.py entrada.json saida.json

``entrada.json``: ``[{"id": ..., "file": "<wav>", "en": true}]``. Cada amostra é
transcrita em português e, com ``en``, também em inglês; sem prompt inicial
(um prompt com os termos esperados enviesaria o resultado). O áudio é
decodificado pelo FFmpeg (16 kHz, mono). Transcrever não é ouvir: o resultado
só aponta suspeitas.
"""

import json
import shutil
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel, __version__

MODEL = "small"


def load(path: str) -> np.ndarray:
    ff = shutil.which("ffmpeg")
    if not ff:
        sys.exit("ffmpeg não encontrado")
    pcm = subprocess.run([ff, "-v", "error", "-i", path, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32)


def main(req_path: str, out_path: str) -> None:
    items = json.load(open(req_path, encoding="utf-8"))
    model = WhisperModel(MODEL, device="cpu", compute_type="int8")
    results = {}
    for it in items:
        audio = load(it["file"])
        rec = {}
        for lang in ("pt", "en") if it.get("en") else ("pt",):
            segs, _ = model.transcribe(audio, language=lang, beam_size=5, condition_on_previous_text=False)
            rec[lang] = " ".join(s.text.strip() for s in segs)
        results[it["id"]] = rec
        print(f"{it['id']}: {rec}", flush=True)
    json.dump({"version": __version__, "model": MODEL, "results": results},
              open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
