#!/usr/bin/env python3
"""Tempos planejados (roteiro) × efetivos (quadros contados) × Manim × MP4 (ffprobe).

    python videos/tools/check_durations.py 01                 # render final
    python videos/tools/check_durations.py 01 --preview       # prévia 854×480
    python videos/tools/check_durations.py 01 --timing T.json --video V.mp4 [--fps 30 --width 1920 --height 1080]
    python videos/tools/check_durations.py 01 --plan-only     # só confere o roteiro
    ... --json                                                # saída em JSON

Código de saída 0 = sem divergências; 1 = divergências; 2 = uso incorreto.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rainv.production import durations, manifest  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("episode", metavar="NN")
    p.add_argument("--preview", action="store_true")
    p.add_argument("--timing", type=Path, help="JSON de tempos gravado pela Timeline")
    p.add_argument("--video", type=Path, help="MP4 a medir")
    p.add_argument("--fps", type=int)
    p.add_argument("--width", type=int)
    p.add_argument("--height", type=int)
    p.add_argument("--plan-only", action="store_true", help="só o roteiro (lacunas, sobreposições, total)")
    p.add_argument("--json", action="store_true")
    args = p.parse_args(argv)
    try:
        ep = manifest.load().get(args.episode)
    except manifest.ManifestError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    preset = manifest.PRESETS["preview" if args.preview else "final"]
    if args.plan_only:
        timing = video = None
    else:
        timing = args.timing or ep.output(preset, ".timing.json")
        video = args.video or ep.output(preset)
        if not video.is_file():
            video = None
    rep = durations.build(ep.number, float(ep.duration_s), timing_json=timing, video=video,
                          fps=args.fps or preset.fps, width=args.width or preset.width,
                          height=args.height or preset.height, storyboard=ep.storyboard_path)
    if not args.plan_only and video is None:
        rep.problems.append(f"MP4: não encontrado ({args.video or ep.output(preset)})")
    print(json.dumps(rep.as_dict(), ensure_ascii=False, indent=1) if args.json else durations.render_text(rep))
    return 0 if rep.ok else 1


if __name__ == "__main__":
    sys.exit(main())
