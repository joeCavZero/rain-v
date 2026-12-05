#!/usr/bin/env python3
"""Relatório de produção (JSON + Markdown) de um episódio renderizado.

    python videos/tools/production_report.py 01 [--preview]

Nunca aprova o G4: o estado vem do manifesto (revisão humana).
Código de saída 0 = validações OK; 1 = alguma falhou ou MP4 ausente.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rainv.production import manifest, pipeline  # noqa: E402
from rainv.production.media import MediaError  # noqa: E402


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("episode", metavar="NN")
    p.add_argument("--preview", action="store_true")
    args = p.parse_args(argv)
    try:
        ep = manifest.load().get(args.episode)
        r, jp, mp = pipeline.production_report(ep, manifest.PRESETS["preview" if args.preview else "final"])
    except manifest.ManifestError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2
    except (pipeline.ProductionError, MediaError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 1
    print(f"Relatório: {mp}\n           {jp}")
    print(f"Validações: {'OK' if r['validacoes_ok'] else 'FALHARAM'} · {r['estado_g4']}")
    return 0 if r["validacoes_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
