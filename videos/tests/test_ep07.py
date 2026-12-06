"""Regressão do programa completo exibido no EP07."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from rainv.utils.rv32 import decode

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "videos/data/t1_full_program.json"


@pytest.fixture(scope="module")
def doc():
    return json.loads(DATA.read_text(encoding="utf-8"))


def test_19_cycles_17_retired_and_ipc(doc):
    rows = doc["cycles"]
    assert [r["cycle"] for r in rows] == list(range(19))
    retired = sum(sum(r["retire"]["valid"]) for r in rows)
    assert retired == 17
    assert retired / len(rows) == pytest.approx(0.89, abs=0.01)


def test_all_four_stages_and_in_order_retirement(doc):
    rows = doc["cycles"]
    assert all(0 <= r["queue"]["occupancy"] <= 8 for r in rows)
    assert all(len(r[k]["valid"]) == 4 for r in rows for k in ("window", "issue", "ex", "mem", "retire"))
    assert rows[1]["issue"]["valid"] == [True] * 4
    assert rows[2]["issue"]["valid"] == [True, False, False, False]
    assert rows[3]["retire"]["pc"] == [0, 4, 8, 12]
    assert rows[18]["retire"]["pc"][0] == 0x34
    for r in rows:
        emitted = [pc for pc, v in zip(r["window"]["pc"], r["issue"]["valid"]) if v]
        window = [pc for pc, v in zip(r["window"]["pc"], r["window"]["valid"]) if v]
        assert emitted == window[:len(emitted)]
        assert r["retire"]["valid"] == r["mem"]["valid"]


def test_branch_forwarding_and_kills(doc):
    rows = doc["cycles"]
    assert [r["cycle"] for r in rows if r["branch"]["mispredict"]] == [5, 9, 14, 17]
    assert [i for i, r in enumerate(rows) if not any(r["ex"]["valid"])] == [0, 1, 6, 7, 10, 11, 15, 16, 18]
    assert rows[5]["branch"]["kill_mask"] == [False, False, True, True]
    for c in (9, 14, 17):
        assert rows[c]["branch"]["kill_mask"] == [False, True, True, True]
    assert any(any(rows[c]["x_forward"]["hit_rs1"]) for c in (2, 3, 4))
    for c in (5, 9, 14, 17):
        assert all(not (k and v) for k, v in zip(rows[c]["branch"]["kill_mask"], rows[c + 1]["retire"]["valid"]))


def test_program_order_and_fresh_rtl_simulation(doc, tmp_path):
    program = {p["pc"]: p["word"] for p in doc["program"] if p["pc"] <= 0x34}
    assert len(program) == 14
    assert decode(program[0x1c], 0x1c).mnemonic == "beq"
    assert decode(program[0x30], 0x30).mnemonic == "blt"
    out = tmp_path / "fresh.json"
    subprocess.run([sys.executable, str(ROOT / "videos/tools/extract_trace.py"), "--program", "t1_canonical",
                    "--cycles", "19", "--check-tb", "--frontend", "--decode", "--execute", "--forward",
                    "--memory", "--out", str(out)], cwd=ROOT, check=True, capture_output=True, text=True)
    fresh = json.loads(out.read_text(encoding="utf-8"))
    assert fresh["program"] == doc["program"]
    assert fresh["cycles"] == doc["cycles"]
