"""Traços versionados em videos/data/: válidos e fiéis às fontes independentes."""

import importlib.util
import json
import re

import pytest

from rainv.trace import Trace, mask_str, validate


@pytest.fixture(scope="module")
def t1(videos_dir):
    return Trace.load(videos_dir / "data/t1_canonical.json")


@pytest.fixture(scope="module")
def extractor(videos_dir):
    spec = importlib.util.spec_from_file_location("extract_trace", videos_dir / "tools/extract_trace.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_data_files_valid(videos_dir):
    files = sorted((videos_dir / "data").glob("*.json"))
    assert files
    kinds = set()
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        kinds.add(d["format"])
        if d["format"] == "rainv-trace":
            assert validate(d) == [], f.name
        else:
            assert d["format"] == "rainv-benchmark", f.name
        assert d["source"]["rtl_dirty"] is False, f.name
    assert kinds == {"rainv-trace", "rainv-benchmark"}


def test_t1_records_rom(t1):
    rom = t1.rom()
    assert sorted(rom) == list(range(0, 256, 4))  # 64 palavras (rom[0..63] do fetch)
    assert rom[0x00] == 0x00100093  # addi x1, x0, 1


def test_benchmark_t4(videos_dir):
    """Dados do gráfico de IPC (EP01 cena 7): extraídos do RTL, IPC = retired/cycles."""
    d = json.loads((videos_dir / "data/t4_benchmark.json").read_text(encoding="utf-8"))
    assert d["source"]["generator"] == "videos/tools/extract_benchmark.py"
    for name in ("independent", "raw_chain"):
        run = d["programs"][name]["predicao"]
        assert f"{run['retired'] / run['cycles']:.2f}" == run["ipc"]
    assert (d["programs"]["independent"]["predicao"]["retired"], d["programs"]["independent"]["predicao"]["cycles"]) == (194, 52)
    assert (d["programs"]["raw_chain"]["predicao"]["retired"], d["programs"]["raw_chain"]["predicao"]["cycles"]) == (131, 132)


def test_t1_matches_cpu_testbench(t1, extractor):
    """Conferência obrigatória do tracer (technical-validation.md §3)."""
    assert extractor.check_tb(t1.doc) == []


def _reference_t1_rows(repo_dir):
    text = (repo_dir / "docs/videos/reference-traces.md").read_text(encoding="utf-8")
    section = text.split("### 1.1", 1)[1].split("###", 1)[0]
    rows = {}
    for line in section.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 11 and cells[0].isdigit():
            rows[int(cells[0])] = cells
    return rows


def _pcs(cell):
    return [int(x, 16) for x in re.findall(r"\b[0-9A-F]{2}\b", cell.replace("**", ""))]


def _mask(cell):
    m = re.match(r"\**([01]{4})", cell)
    return m.group(1) if m else "0000"


def test_t1_matches_reference_traces_table(t1, repo_dir):
    rows = _reference_t1_rows(repo_dir)
    assert sorted(rows) == list(range(19))
    for c, cells in rows.items():
        r = t1.cycle(c)
        assert f"{r['fetch']['pc']:02X}" == cells[1], c
        assert r["queue"]["occupancy"] == int(cells[3]), c
        win = [pc for pc, v in zip(r["window"]["pc"], r["window"]["valid"]) if v]
        assert win == _pcs(cells[4]), c
        assert mask_str(r["issue"]["raw_group"]) == _mask(cells[5]), c
        assert mask_str(r["issue"]["valid"]) == _mask(cells[6]), c
        mem = [pc for pc, v in zip(r["mem"]["pc"], r["mem"]["valid"]) if v]
        assert mem == _pcs(cells[9].split("(")[0]), c


def test_t1_ep01_values(t1):
    """Valores que o EP01 mostra (episodes/01-overview.md, cenas 5 e 6)."""
    assert t1.get(1, "issue.valid") == [True] * 4
    assert t1.get(2, "ex.result") == [1, 2, 3, 4]
    assert mask_str(t1.get(2, "issue.valid")) == "0001"
    assert mask_str(t1.get(2, "issue.raw_group")) == "0110"
    assert mask_str(t1.get(3, "retire.valid")) == "1111"
    assert t1.get(3, "retire.pc") == [0x00, 0x04, 0x08, 0x0C]
    assert t1.get(3, "wb.rd") == [1, 2, 3, 4] and t1.get(3, "wb.data") == [1, 2, 3, 4]
