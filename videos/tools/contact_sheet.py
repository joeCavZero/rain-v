#!/usr/bin/env python3
"""Folha de contato (PNG) com quadros nos instantes da especificação visual.

    python videos/tools/contact_sheet.py 01 [--preview] [--video V.mp4] [--out F.png] [--list]

``--list`` só imprime os instantes escolhidos (não precisa do MP4).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rainv.production import contact, manifest  # noqa: E402
from rainv.production.media import MediaError  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("episode", metavar="NN")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--video", type=Path)
    p.add_argument("--out", type=Path)
    p.add_argument("--list", action="store_true", help="só lista os instantes")
    args = p.parse_args(argv)
    try:
        ep = manifest.load().get(args.episode)
    except manifest.ManifestError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    preset = manifest.PRESETS["preview" if args.preview else "final"]
    spec = manifest.REPO / ep.visual_spec if ep.visual_spec else None
    shots = contact.shots_for(ep.number, spec, ep.storyboard_path, preset.fps)
    if args.list:
        for s in shots:
            print(f"{s.t:7.3f} s  cena {s.scene}  {s.note}")
        return 0
    video = args.video or ep.output(preset)
    out = args.out or ep.output(preset, "_contact.png")
    try:
        contact.build_sheet(video, shots, out, f"RAIN-V EP{ep.number} — {ep.title} · {len(shots)} quadros", fps=preset.fps)
    except MediaError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1
    print(f"Folha de contato: {out} ({len(shots)} quadros)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
