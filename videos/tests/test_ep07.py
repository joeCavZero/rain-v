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


# ------------------------------------------------------------------ cena (refinamento visual)
from rainv import layout, theme  # noqa: E402
from rainv.scenes import ep07_full_program as ep  # noqa: E402
from rainv.trace import Trace  # noqa: E402
from rainv.utils.storyboard import quoted_texts  # noqa: E402
from rainv.utils.traces import TracePlayer  # noqa: E402


def test_captions_are_verbatim_from_storyboard():
    quoted = quoted_texts("07")
    missing = [k for k, t in ep.CAPTIONS.items() if t not in quoted]
    assert not missing, missing


def test_captions_respect_reading_limits():
    from rainv.utils.text import styled
    for key, text in ep.CAPTIONS.items():
        if key in ("01b", "02f", "08a", "08b"):
            continue  # título, rodapé e encerramento não passam pela faixa de legendas
        assert theme.count_words(text) <= theme.MAX_WORDS_PER_LINE, key
        assert styled(text, "body").width <= layout.CAPTION_MAX_WIDTH, key


def test_trace_player_matches_whole_program():
    """O modelo de tokens (identidade estável) confere com o traço nos 19 ciclos."""
    player = TracePlayer(Trace.load(DATA))
    assert player.state(3).memwb == ["00@0", "04@0", "08@0", "0C@0"]
    assert player.state(18).memwb[0] == "34@15"
    assert player.issued(2) == ["10@1"] and player.issued(3) == ["14@1"]


def test_scene_checks_pass_on_trace():
    """``_check_captions`` (números das legendas) roda contra o traço sem renderizar."""
    import json as _json
    import numpy as _np
    s = ep.Ep07FullProgram.__new__(ep.Ep07FullProgram)
    s.trace = Trace.load(DATA)
    s.player = TracePlayer(s.trace)
    s.rows = {r["cycle"]: r for r in _json.loads(DATA.read_text(encoding="utf-8"))["cycles"]}
    s.cycles = sorted(s.rows)
    s.retired = [sum(s.rows[c]["retire"]["valid"]) for c in s.cycles]
    s.counts = [int(x) for x in _np.cumsum(s.retired)]
    s.mispredicts = [c for c in s.cycles if s.rows[c]["branch"]["mispredict"]]
    s._check_captions()
    assert s.resolved_correct() == [13]


def test_scene_geometry_inside_safe_area():
    xs = [ep.STRIP_LEFT, ep.EVENT_LEFT, ep.EVENT_LEFT + ep.EVENT_W, ep.COUNTER_CENTER[0]]
    assert all(layout.X_MIN <= x <= layout.X_MAX for x in xs)
    assert ep.EVENT_TOP < layout.BLOCK_Y[0] and ep.STRIP_BASE_Y > layout.R_CAP[1]
