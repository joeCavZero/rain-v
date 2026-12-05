#!/usr/bin/env python3
"""Folha de inspeção do logotipo RAIN-V (imagens estáticas, sem vídeo).

Gera, em ``renders/logo/`` (ou ``--out``):

* ``logo_grande.png``  — logotipo isolado em 1920×1080, ocupando a altura;
* ``logo_video.png``   — quadro de 1920×1080 com a composição da cena 1 do EP01
  (logotipo + título, no tamanho real do vídeo);
* ``logo_pequeno.png`` — logotipo com 120 px de altura (uso em miniatura);
* ``gotas_zoom.png``   — as três gotas ampliadas (contorno conferido de perto);
* ``logo_folha.png``   — tudo acima lado a lado com a referência
  ``docs/assets/rain-v-logo.png``.

Sempre sobre ``BG`` (fundo escuro da série). Uso::

    videos/.venv/bin/python videos/tools/logo_sheet.py [--out PASTA] [--antes PNG]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

VIDEOS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(VIDEOS / "src"))

from manim import Camera, VGroup, tempconfig  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from rainv import theme  # noqa: E402
from rainv.components.brand import RainVLogo, SeriesTitle  # noqa: E402
from rainv.production.contact import _font  # noqa: E402

REFERENCE = VIDEOS.parent / "docs/assets/rain-v-logo.png"


def snapshot(mobjects, width_px: int, height_px: int, frame_height: float, center=(0.0, 0.0)) -> Image.Image:
    """Renderiza ``mobjects`` com a câmera Cairo do Manim, sem cena nem vídeo."""
    frame_width = frame_height * width_px / height_px
    with tempconfig({"pixel_width": width_px, "pixel_height": height_px, "frame_height": frame_height,
                     "frame_width": frame_width, "background_color": theme.BG}):
        cam = Camera(frame_center=[center[0], center[1], 0.0])
        cam.capture_mobjects(list(mobjects))
        return cam.get_image().convert("RGB")


def logo_images(out: Path) -> dict[str, Path]:
    out.mkdir(parents=True, exist_ok=True)
    logo = RainVLogo()
    c = logo.get_center()
    paths = {}

    def save(name, img):
        paths[name] = out / f"{name}.png"
        img.save(paths[name])
        return img

    save("logo_grande", snapshot([logo], 1920, 1080, logo.height * 1.12, (c[0], c[1])))
    save("logo_video", snapshot([RainVLogo(), SeriesTitle("EP 01 · Quatro instruções por ciclo")], 1920, 1080, 8.0))
    small = RainVLogo()
    save("logo_pequeno", snapshot([small], int(120 * small.width / small.height * 1.3), 156, small.height * 1.3,
                                  tuple(small.get_center()[:2])))
    drops = VGroup(*logo.drops)
    dc = drops.get_center()
    save("gotas_zoom", snapshot([drops], 1600, 900, drops.height * 1.25, (dc[0], dc[1])))
    return paths


def sheet(paths: dict[str, Path], out: Path, before: Path | None = None) -> Path:
    """Folha 2×3: referência, [antes], grande, vídeo, pequeno (1:1) e zoom das gotas."""
    tw, th, pad = 640, 360, 16
    font = _font(22)
    ref = Image.open(REFERENCE).convert("RGBA")
    white = Image.new("RGBA", ref.size, (255, 255, 255, 255))
    white.alpha_composite(ref)  # a referência é um PNG transparente feito para fundo claro
    items = [("referência (docs/assets/rain-v-logo.png)", white.convert("RGB"))]
    if before and before.is_file():
        items.append(("antes (proposta anterior)", Image.open(before).convert("RGB")))
    items += [("grande", Image.open(paths["logo_grande"])),
             ("no vídeo (cena 1, 1920×1080)", Image.open(paths["logo_video"])),
             ("pequeno (120 px de altura, 1:1)", Image.open(paths["logo_pequeno"])),
             ("gotas ampliadas", Image.open(paths["gotas_zoom"]))]
    cols, rows = 3, (len(items) + 2) // 3
    W, H = cols * (tw + pad) + pad, rows * (th + 40 + pad) + pad
    canvas = Image.new("RGB", (W, H), theme.BG)
    draw = ImageDraw.Draw(canvas)
    for i, (label, img) in enumerate(items):
        x, y = pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + 40 + pad)
        if "1:1" in label:
            fit = img  # tamanho real, sem reamostrar
        else:
            fit = img.copy()
            fit.thumbnail((tw, th), Image.LANCZOS)
        canvas.paste(fit, (x + (tw - fit.width) // 2, y + 40 + (th - fit.height) // 2))
        draw.text((x, y + 8), label, fill=theme.TEXT, font=font)
    target = out / "logo_folha.png"
    canvas.save(target)
    return target


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Imagens de inspeção do logotipo RAIN-V (fundo escuro).")
    ap.add_argument("--out", type=Path, default=VIDEOS / "renders/logo", help="pasta de saída (padrão: renders/logo)")
    ap.add_argument("--antes", type=Path, help="PNG do logotipo anterior, para o painel de comparação")
    args = ap.parse_args(argv)
    paths = logo_images(args.out)
    paths["logo_folha"] = sheet(paths, args.out, args.antes)
    for p in paths.values():
        print(p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
