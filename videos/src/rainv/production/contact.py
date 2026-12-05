"""Folha de contato: quadros nos instantes documentados (não em intervalos iguais).

Os instantes vêm da tabela de eventos da especificação visual
(``| t (s) | Evento | Duração |``): para cada evento, o quadro logo após o
fim da sua animação (estado estabilizado). Sem especificação visual, usa
início + 1 s e meio de cada cena do roteiro.
"""

from __future__ import annotations

import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from rainv.utils.storyboard import scene_plan

from . import media

_SCENE_HEAD = re.compile(r"^### Cena (\d+) — ", re.M)
_ROW = re.compile(r"^\| (\d+,\d+)(?:–(\d+,\d+))? \| (.+?) \| (.+?) \|\s*$", re.M)
_NUM = re.compile(r"\d+(?:,\d+)?")


@dataclass(frozen=True)
class Shot:
    t: float
    scene: int
    note: str


def _f(s: str) -> float:
    return float(s.replace(",", "."))


def spec_shots(spec: Path, plan, fps: int = 30) -> list[Shot]:
    text = spec.read_text(encoding="utf-8")
    heads = list(_SCENE_HEAD.finditer(text))
    ends = {p.number: p.end for p in plan}
    shots = []
    for i, h in enumerate(heads):
        n = int(h.group(1))
        body = text[h.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        body = body.split("\n## ", 1)[0]
        for m in _ROW.finditer(body):
            start, range_end, event, dur = m.groups()
            if range_end:  # pausa: o meio dela
                t = (_f(start) + _f(range_end)) / 2
            elif "FadeOut" in event:  # o último quadro antes de sair
                t = _f(start)
            else:
                nums = _NUM.findall(dur)
                d = sum(_f(x) for x in nums[:2]) if "+" in dur else (_f(nums[0]) if nums else 0.0)
                t = _f(start) + d + 1 / fps
            t = min(t, ends.get(n, t) - 2 / fps)
            note = re.sub(r"[*`]", "", event)
            shots.append(Shot(round(t, 3), n, note[:60]))
    return sorted({(s.t, s.scene): s for s in shots}.values(), key=lambda s: s.t)


def plan_shots(plan) -> list[Shot]:
    out = []
    for p in plan:
        out.append(Shot(p.start + 1.0, p.number, "início"))
        out.append(Shot((p.start + p.end) / 2, p.number, "meio"))
    return out


def shots_for(episode: str, spec: Path | None, storyboard: Path | None = None, fps: int = 30) -> list[Shot]:
    plan = scene_plan(episode, storyboard)
    if spec is not None and spec.is_file():
        shots = spec_shots(spec, plan, fps)
        if shots:
            return shots
    return plan_shots(plan)


def _font(size: int):
    """Inter (a fonte da série, com acentos) via fontconfig; senão a padrão do Pillow."""
    import shutil
    import subprocess

    from PIL import ImageFont

    fc = shutil.which("fc-match")
    if fc:
        res = subprocess.run([fc, "-f", "%{file}", "Inter:style=Regular"], capture_output=True, text=True, check=False)
        path = res.stdout.strip()
        if res.returncode == 0 and path and Path(path).is_file() and "inter" in Path(path).name.lower():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def build_sheet(video: Path, shots: list[Shot], out: Path, title: str, thumb_w: int = 384, cols: int = 5,
                fps: int = 30) -> Path:
    from PIL import Image, ImageDraw, ImageFont

    thumb_h = round(thumb_w * 9 / 16)
    label_h, pad, head_h = 40, 10, 56
    rows = (len(shots) + cols - 1) // cols
    sheet = Image.new("RGB", (pad + cols * (thumb_w + pad), head_h + rows * (thumb_h + label_h + pad) + pad), "#05070D")
    draw = ImageDraw.Draw(sheet)
    font, big = _font(15), _font(22)
    draw.text((pad, 16), title, fill="#E6EAF2", font=big)
    with tempfile.TemporaryDirectory() as tmp:
        for i, s in enumerate(shots):
            frame = media.extract_frame(video, s.t, Path(tmp) / f"{i:03d}.png", width=thumb_w)
            img = Image.open(frame).convert("RGB")
            x = pad + (i % cols) * (thumb_w + pad)
            y = head_h + (i // cols) * (thumb_h + label_h + pad)
            sheet.paste(img, (x, y))
            mm, ss = divmod(s.t, 60)
            frame_no = int(s.t * fps)
            draw.text((x, y + thumb_h + 3), f"Cena {s.scene} · {int(mm):02d}:{ss:05.2f} · q{frame_no}", fill="#E6EAF2", font=font)
            draw.text((x, y + thumb_h + 21), s.note[:48], fill="#8A93A6", font=font)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out
