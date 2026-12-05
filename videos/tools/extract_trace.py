#!/usr/bin/env python3
"""Gera um traço JSON (formato rainv-trace v1) simulando o RTL com Icarus.

Roda ``videos/tools/trace_tb.v`` sobre ``src/*.v`` (sem alterar nada),
converte as linhas "T" em JSON, valida com ``rainv.trace.validate`` e grava.

Exemplos (de qualquer pasta):
  python videos/tools/extract_trace.py --program t1_canonical --cycles 19 \
      --check-tb --out videos/data/t1_canonical.json
  python videos/tools/extract_trace.py --program t2_hazards \
      --hex inputs/cpu/hazards.hex --cycles 40 --out videos/data/t2_hazards.json

``--check-tb`` (só T1): compara ``retire.valid``/``retire.pc`` de cada ciclo
com o cronograma de ``tests/central_processing_unit_tb.v`` — conferência
obrigatória do tracer (technical-validation.md §3). Falha = tracer errado.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "videos" / "src"))

from rainv.trace import FORMAT_NAME, FORMAT_VERSION, LANES, validate  # noqa: E402

TB = ROOT / "videos" / "tools" / "trace_tb.v"
CPU_TB = ROOT / "tests" / "central_processing_unit_tb.v"
T1_SOURCE = "tests/central_processing_unit_tb.v:43-56 (ROM carregada por videos/tools/trace_tb.v)"


def _unknown(s: str) -> bool:
    return any(ch in "xXzZ" for ch in s)


def scalar_bin(s: str):
    return None if _unknown(s) else int(s, 2)


def scalar_hex(s: str):
    return None if _unknown(s) else int(s, 16)


def lanes_bits(s: str) -> list:
    """'1110' (lane 3 à esquerda) -> [L0, L1, L2, L3] booleanos/None."""
    assert len(s) == LANES, s
    return [None if _unknown(ch) else ch == "1" for ch in reversed(s)]


def lanes_words(s: str, digits: int, base: int) -> list:
    """Vetor empacotado (lane 3 nos bits altos) -> [L0..L3]."""
    assert len(s) == digits * LANES, (s, digits)
    out = []
    for lane in range(LANES):
        chunk = s[len(s) - digits * (lane + 1): len(s) - digits * lane]
        out.append(None if _unknown(chunk) else int(chunk, base))
    return out


def parse_line(line: str) -> dict:
    kv = dict(item.split("=", 1) for item in line.split()[1:])
    return {
        "cycle": int(kv["c"]),
        "fetch": {"pc": scalar_hex(kv["fpc"]), "enable": _bool(kv["fen"]),
                  "predicted_taken": lanes_bits(kv["fpt"])},
        "queue": {"occupancy": None if _unknown(kv["occ"]) else int(kv["occ"])},
        "window": {"valid": lanes_bits(kv["dv"]), "pc": lanes_words(kv["dpc"], 8, 16)},
        "issue": {"raw_group": lanes_bits(kv["raw"]), "valid": lanes_bits(kv["iv"]),
                  "stall": _bool(kv["stall"])},
        "forward": {"source": scalar_bin(kv["fsrc"])},
        "ex": {"valid": lanes_bits(kv["exv"]), "pc": lanes_words(kv["expc"], 8, 16),
               "result": lanes_words(kv["exres"], 8, 16), "taken": lanes_bits(kv["extk"])},
        "branch": {"mispredict": _bool(kv["mp"]), "target": scalar_hex(kv["mpt"]),
                   "kill_mask": lanes_bits(kv["kill"])},
        "mem": {"valid": lanes_bits(kv["memv"]), "pc": lanes_words(kv["mempc"], 8, 16)},
        "wb": {"write_enable": lanes_bits(kv["wbe"]), "rd": lanes_words(kv["wba"], 5, 2),
               "data": lanes_words(kv["wbd"], 8, 16)},
        "retire": {"valid": lanes_bits(kv["rv"]), "pc": lanes_words(kv["rpc"], 8, 16)},
    }


def _bool(s: str):
    return None if _unknown(s) else s == "1"


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def simulate(hex_path: str | None, cycles: int) -> tuple[list[str], str]:
    sources = sorted(str(p) for p in (ROOT / "src").glob("*.v"))
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "trace.out"
        subprocess.run(["iverilog", "-g2012", "-s", "trace_tb", "-o", str(out), *sources, str(TB)],
                       check=True, cwd=ROOT)
        cmd = ["vvp", "-n", str(out), f"+cycles={cycles}"]
        if hex_path:
            cmd.append(f"+hex={hex_path}")
        res = subprocess.run(cmd, check=True, cwd=ROOT, capture_output=True, text=True)
    version = subprocess.run(["iverilog", "-V"], capture_output=True, text=True).stdout.splitlines()[0]
    return res.stdout.splitlines(), version


def tb_schedule() -> dict[int, tuple[list, list]]:
    """Lê os at(ciclo, máscara, {PCs}) de tests/central_processing_unit_tb.v."""
    sched = {}
    pat = re.compile(r"at\((\d+),\s*4'b([01]{4}),\s*(\{[^}]*\}|128'b0)\)")
    for m in pat.finditer(CPU_TB.read_text()):
        cyc, mask, pcs = int(m.group(1)), m.group(2), m.group(3)
        lanes_pc: list[int] = []
        if pcs != "128'b0":
            for item in reversed([x.strip() for x in pcs.strip("{}").split(",")]):
                width, val = item.split("'")
                n = int(width) // 32
                lanes_pc += [int(val[1:], 16 if val[0] == "h" else 2)] * n
        else:
            lanes_pc = [0] * LANES
        sched[cyc] = (lanes_bits(mask), lanes_pc)
    return sched


def check_tb(doc: dict) -> list[str]:
    """Ciclos sem at(...) explícito valem 0000 (laço inicial do testbench)."""
    problems = []
    sched = tb_schedule()
    last = max(r["cycle"] for r in doc["cycles"])
    if last < max(sched):
        problems.append(f"traço termina no ciclo {last}; o testbench vai até {max(sched)}")
    zero = ([False] * LANES, [0] * LANES)
    for cyc in range(0, max(sched) + 1):
        mask, pcs = sched.get(cyc, zero)
        rec = next((r for r in doc["cycles"] if r["cycle"] == cyc), None)
        if rec is None:
            problems.append(f"ciclo {cyc} ausente do traço")
            continue
        if rec["retire"]["valid"] != mask:
            problems.append(f"ciclo {cyc}: retire.valid {rec['retire']['valid']} != TB {mask}")
            continue
        for lane in range(LANES):
            if mask[lane] and rec["retire"]["pc"][lane] != pcs[lane]:
                problems.append(f"ciclo {cyc} lane {lane}: pc {rec['retire']['pc'][lane]:#x} != TB {pcs[lane]:#x}")
    return problems


def dump(doc: dict) -> str:
    """JSON legível em diff: cabeçalho indentado, um ciclo por linha."""
    head = {k: v for k, v in doc.items() if k not in ("cycles", "program")}
    body = json.dumps(head, ensure_ascii=False, indent=1)[:-2]
    rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in doc["cycles"])
    prog = ""
    if "program" in doc:
        words = ",\n".join("  " + json.dumps(w, separators=(",", ":")) for w in doc["program"])
        prog = f',\n "program": [\n{words}\n ]'
    return f'{body}{prog},\n "cycles": [\n{rows}\n ]\n}}\n'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--program", required=True, help="nome do programa (ex.: t1_canonical)")
    ap.add_argument("--hex", help="ROM em $readmemh, relativa à raiz (sem: T1 embutido)")
    ap.add_argument("--cycles", type=int, required=True)
    ap.add_argument("--out", help="arquivo JSON de saída (sem: imprime)")
    ap.add_argument("--check-tb", action="store_true", help="conferir T1 contra o testbench da CPU")
    args = ap.parse_args()

    lines, sim_version = simulate(args.hex, args.cycles)
    cycles = [parse_line(l) for l in lines if l.startswith("T ")]
    program = []
    for l in lines:
        if l.startswith("R "):
            kv = dict(item.split("=", 1) for item in l.split()[1:])
            program.append({"pc": int(kv["pc"], 16), "word": scalar_hex(kv["word"])})
    doc = {
        "format": FORMAT_NAME,
        "format_version": FORMAT_VERSION,
        "source": {
            "program": args.program,
            "program_source": args.hex or T1_SOURCE,
            "rtl_commit": _git("log", "-1", "--format=%h", "--", "src"),
            "rtl_dirty": bool(_git("status", "--porcelain", "--", "src")),
            "simulator": sim_version,
            "generator": "videos/tools/extract_trace.py + videos/tools/trace_tb.v",
            "sampling": "borda de descida; ciclo 0 = primeiro ciclo após o reset",
            "parameters": "padrão do RTL (central_processing_unit #(.IMEM_WORDS(256)))",
        },
        "program": program,
        "cycles": cycles,
    }

    errors = validate(doc)
    if errors:
        print("traço inválido:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 1
    if doc["source"]["rtl_dirty"]:
        print("AVISO: src/ tem alterações não commitadas; o traço não corresponde ao commit.", file=sys.stderr)
    if args.check_tb:
        if args.hex:
            print("--check-tb só vale para T1 (sem --hex)", file=sys.stderr)
            return 2
        problems = check_tb(doc)
        if problems:
            print("tracer DIVERGE do testbench:\n  " + "\n  ".join(problems), file=sys.stderr)
            return 1
        print(f"check-tb: retire.valid/retire.pc idênticos ao testbench nos ciclos 0–{max(tb_schedule())}")

    text = dump(doc)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"gravado {args.out}: {len(cycles)} ciclos, RTL {doc['source']['rtl_commit']}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
