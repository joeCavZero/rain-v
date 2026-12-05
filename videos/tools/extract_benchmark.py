#!/usr/bin/env python3
"""Gera ``data/t4_benchmark.json`` (IPC por programa) simulando o RTL.

Mesmo procedimento de ``scripts/benchmark_cpu.sh`` (testbench
``tests/cpu_program_tb.v``, cada execução conferida contra o simulador ISA
— só entra o que imprime ``PASS``), mas compilado numa pasta temporária,
sem escrever em ``target/``. Só leitura de ``src/``, ``tests/`` e ``inputs/``.

  python videos/tools/extract_benchmark.py --out videos/data/t4_benchmark.json
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROGRAMS = ("independent", "raw_chain")


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout.strip()


def run(programs=PROGRAMS) -> dict:
    sources = sorted(str(p) for p in (ROOT / "src").glob("*.v"))
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "cpu_program.out"
        subprocess.run(["iverilog", "-g2012", "-Wno-timescale", "-s", "cpu_program_tb", "-o", str(out),
                        *sources, str(ROOT / "tests" / "cpu_program_tb.v")], check=True, cwd=ROOT,
                       capture_output=True, text=True)
        for name in programs:
            res = subprocess.run(["vvp", "-n", str(out), f"+program={name}"], cwd=ROOT,
                                 capture_output=True, text=True, check=True)
            if f"PASS cpu_program {name}" not in res.stdout.splitlines():
                raise RuntimeError(f"{name}: execução não conferiu com o simulador ISA")
            for line in res.stdout.splitlines():
                parts = line.split()
                if parts[:1] == ["RESULT"] and parts[1] == name:
                    kv = dict(p.split("=") for p in parts[3:])
                    results.setdefault(name, {})[parts[2]] = {k: int(v) if v.isdigit() else v for k, v in kv.items()}
    return results


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    version = subprocess.run(["iverilog", "-V"], capture_output=True, text=True).stdout.splitlines()[0]
    doc = {
        "format": "rainv-benchmark",
        "format_version": 1,
        "source": {
            "testbench": "tests/cpu_program_tb.v (+program=<nome>), como scripts/benchmark_cpu.sh",
            "rtl_commit": _git("log", "-1", "--format=%h", "--", "src"),
            "rtl_dirty": bool(_git("status", "--porcelain", "--", "src")),
            "simulator": version,
            "generator": "videos/tools/extract_benchmark.py",
            "note": "'predicao' = configuração padrão (BRANCH_PREDICTION=1); IPC = retired / cycles",
        },
        "programs": run(),
    }
    Path(args.out).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for name, cfg in doc["programs"].items():
        p = cfg["predicao"]
        print(f"{name}: {p['retired']} / {p['cycles']} = {p['retired'] / p['cycles']:.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
