"""Inspeção de MP4 com ffprobe/ffmpeg (subprocess com argumentos em lista, nunca via shell)."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import asdict, dataclass
from fractions import Fraction
from pathlib import Path


class MediaError(RuntimeError):
    pass


def require(tool: str) -> str:
    path = shutil.which(tool)
    if not path:
        raise MediaError(f"'{tool}' não encontrado no PATH (instale o FFmpeg; ver videos/README.md)")
    return path


@dataclass
class MediaInfo:
    path: str
    width: int
    height: int
    fps: str  # fração exata, ex. "30/1"
    duration: float  # s (contêiner)
    frames: int  # contados por decodificação (-count_frames)
    codec: str
    pix_fmt: str
    size_bytes: int

    @property
    def fps_value(self) -> float:
        return float(Fraction(self.fps))

    def as_dict(self) -> dict:
        d = asdict(self)
        d["fps_value"] = self.fps_value
        return d


def probe(path: Path) -> MediaInfo:
    path = Path(path)
    if not path.is_file():
        raise MediaError(f"arquivo não encontrado: {path}")
    cmd = [require("ffprobe"), "-v", "error", "-count_frames", "-select_streams", "v:0",
           "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames,codec_name,pix_fmt:format=duration",
           "-of", "json", str(path)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise MediaError(f"ffprobe falhou em {path}: {res.stderr.strip()}")
    doc = json.loads(res.stdout)
    if not doc.get("streams"):
        raise MediaError(f"{path} não tem trilha de vídeo")
    s = doc["streams"][0]
    return MediaInfo(str(path), int(s["width"]), int(s["height"]), s["r_frame_rate"],
                     float(doc["format"]["duration"]), int(s["nb_read_frames"]), s["codec_name"],
                     s.get("pix_fmt", "?"), path.stat().st_size)


@dataclass
class AudioInfo:
    codec: str
    sample_rate: int
    channels: int
    duration: float  # s (trilha)

    def as_dict(self) -> dict:
        return asdict(self)


def probe_audio(path: Path) -> AudioInfo | None:
    """Primeira trilha de áudio do arquivo (``None`` se não houver)."""
    cmd = [require("ffprobe"), "-v", "error", "-select_streams", "a:0",
           "-show_entries", "stream=codec_name,sample_rate,channels,duration", "-of", "json", str(path)]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0:
        raise MediaError(f"ffprobe falhou em {path}: {res.stderr.strip()}")
    streams = json.loads(res.stdout).get("streams") or []
    if not streams:
        return None
    s = streams[0]
    return AudioInfo(s["codec_name"], int(s["sample_rate"]), int(s["channels"]), float(s.get("duration", "nan")))


def decode_errors(path: Path) -> list[str]:
    """Decodifica o arquivo inteiro; devolve as mensagens de erro do ffmpeg."""
    cmd = [require("ffmpeg"), "-v", "error", "-nostdin", "-i", str(path), "-f", "null", "-"]
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    msgs = [line for line in res.stderr.splitlines() if line.strip()]
    if res.returncode != 0 and not msgs:
        msgs = [f"ffmpeg saiu com código {res.returncode}"]
    return msgs


def check(info: MediaInfo, width: int, height: int, fps: int, duration: float) -> list[str]:
    """Divergências entre o MP4 e o esperado (lista vazia = conforme)."""
    problems = []
    if (info.width, info.height) != (width, height):
        problems.append(f"resolução {info.width}×{info.height}, esperada {width}×{height}")
    if Fraction(info.fps) != fps:
        problems.append(f"taxa de quadros {info.fps}, esperada {fps}/1")
    expected_frames = round(duration * fps)
    if info.frames != expected_frames:
        problems.append(f"{info.frames} quadros, esperados {expected_frames}")
    if abs(info.duration - duration) > 0.5 / fps:
        problems.append(f"duração {info.duration:.3f} s, esperada {duration:.3f} s")
    return problems


def extract_frame(video: Path, t: float, out: Path, width: int | None = None) -> Path:
    """Um quadro no instante ``t`` (busca precisa, após o -i)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [require("ffmpeg"), "-v", "error", "-nostdin", "-y", "-i", str(video), "-ss", f"{t:.4f}", "-frames:v", "1"]
    if width:
        cmd += ["-vf", f"scale={width}:-2"]
    cmd.append(str(out))
    res = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if res.returncode != 0 or not out.is_file():
        raise MediaError(f"falha ao extrair quadro em {t:.2f} s: {res.stderr.strip()}")
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()
