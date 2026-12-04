"""Formato rainv-trace v1: validação, ausente ≠ null ≠ zero, ordem das lanes.

Os documentos abaixo são fixtures mínimas do ESQUEMA (não representam
nenhuma execução da CPU); dados reais ficam só em videos/data/.
"""

import copy

import pytest

from rainv.trace import MISSING, Trace, TraceError, mask_str, validate

SOURCE = {k: "fixture" for k in ("program", "program_source", "rtl_commit", "simulator", "generator", "sampling")}
SOURCE["rtl_dirty"] = False


def doc(*records):
    return {"format": "rainv-trace", "format_version": 1, "source": dict(SOURCE), "cycles": list(records)}


def test_minimal_document_is_valid():
    assert validate(doc({"cycle": 0})) == []


def test_missing_null_and_zero_are_distinct():
    t = Trace(doc({"cycle": 0, "queue": {"occupancy": 0}, "fetch": {"pc": None}}))
    assert t.get(0, "queue.occupancy") == 0
    assert t.get(0, "fetch.pc") is None  # X/Z
    assert t.get(0, "fetch.enable") is MISSING  # não extraído
    assert t.get(0, "ex.valid") is MISSING


@pytest.mark.parametrize("bad, fragment", [
    ({"cycle": 0, "issue": {"valid": [True, False, False]}}, "4 lanes"),
    ({"cycle": 0, "queue": {"occupancy": 9}}, "int:0..8"),
    ({"cycle": 0, "wb": {"rd": [0, 1, 2, 32]}}, "lanes [3]"),
    ({"cycle": 0, "fetch": {"pc": -4}}, "u32"),
    ({"cycle": 0, "issue": {"valid": [1, 0, 0, 0]}}, "bool"),
    ({"cycle": 0, "pipeline": {}}, "grupo desconhecido"),
    ({"cycle": 0, "ex": {"reslt": [0, 0, 0, 0]}}, "campo desconhecido"),
])
def test_invalid_records(bad, fragment):
    errors = validate(doc(bad))
    assert any(fragment in e for e in errors), errors


def test_cycles_must_be_contiguous():
    errors = validate(doc({"cycle": 0}, {"cycle": 2}))
    assert any("contíguos" in e for e in errors)


def test_source_is_required():
    d = doc({"cycle": 0})
    del d["source"]["rtl_commit"]
    assert any("rtl_commit" in e for e in validate(d))


def test_extension_groups_allowed():
    assert validate(doc({"cycle": 0, "x_ep05": {"anything": 1}})) == []


def test_trace_rejects_invalid():
    with pytest.raises(TraceError):
        Trace(doc({"cycle": -1}))


def test_lane_order_and_mask_text():
    # índice = lane; texto com a lane 3 à esquerda
    assert mask_str([True, False, False, False]) == "0001"
    assert mask_str([False, True, True, True]) == "1110"
    assert mask_str([True, None, False, False]) == "00x1"


def test_schema_fixture_not_mutated():
    d = doc({"cycle": 0})
    snapshot = copy.deepcopy(d)
    Trace(d)
    assert d == snapshot
