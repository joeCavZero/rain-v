"""EP03: textos idênticos ao roteiro, máscaras de decode/issue fiéis ao traço e ao RTL, estrutura da cena."""

import inspect
import json
import shutil
import subprocess
import sys

import pytest

from rainv.components import decode
from rainv.production import manifest
from rainv.scenes import ep03_decode_issue as ep
from rainv.utils import decode_issue as dmod
from rainv.utils.decode_issue import DecodeIssueTrace, bits, prefix
from rainv.utils.storyboard import quoted_texts, scene_plan

CYCLES = range(0, 19)


@pytest.fixture(scope="module")
def quoted():
    return quoted_texts("03")


@pytest.fixture(scope="module")
def di():
    return DecodeIssueTrace()


@pytest.fixture(scope="module")
def derived(di):
    """Os valores que a cena calcula do traço (sem renderizar)."""
    obj = ep.Ep03DecodeIssue.__new__(ep.Ep03DecodeIssue)
    obj.di = di
    obj._derive()
    return obj


# ---- textos -----------------------------------------------------------------------
def test_captions_are_verbatim_from_storyboard(quoted):
    for key, text in ep.CAPTIONS.items():
        assert text in quoted, f"CAPTIONS[{key!r}] não está no roteiro: {text!r}"


def test_labels_are_from_storyboard(repo_dir, derived):
    story = (repo_dir / "docs/videos/episodes/03-decode-issue.md").read_text(encoding="utf-8")
    for key, text in ep.LABELS.items():
        probe = text.split("{")[0].strip()
        assert probe in story, f"LABELS[{key!r}] não está no roteiro: {text!r}"
    (a, b), c = derived.discard
    assert ep.LABELS["discarded"].format(a=a, b=b, c=c) in story


def test_captions_respect_reading_limits():
    from rainv import theme

    for key, text in ep.CAPTIONS.items():
        assert theme.count_words(text) <= theme.MAX_WORDS_PER_LINE, key


def test_narration_does_not_say_rtl_signal_names(repo_dir):
    """A narração fala "depende", "prontas", "sai"; os sinais do RTL ficam só na tela (03-decode-issue-narration.md §2)."""
    import tomllib

    doc = tomllib.loads((repo_dir / "videos/audio/ep03/audio.toml").read_text(encoding="utf-8"))
    assert doc["voice"] == {"engine": "piper", "model": "pt_BR-cadu-medium", "length_scale": 1.08,
                            "noise_scale": 0.5, "noise_w": 0.333, "sentence_silence": 0.22}
    assert doc["music"]["track"] == "rainv-estudo"
    ep02 = tomllib.loads((repo_dir / "videos/audio/ep02/audio.toml").read_text(encoding="utf-8"))
    assert doc["music"] == ep02["music"] and doc["mix"] == ep02["mix"] and doc["voice"] == ep02["voice"]
    spoken = " ".join(line["text"] for line in doc["lines"]).lower()
    for word in ("raw", "issue", "decode", "stall", "issue_count", "issue_valid", "0x", "0110"):
        assert word not in spoken, word


def test_no_resource_arbitration_claimed(repo_dir):
    """O issue_unit não arbitra recursos (só operandos): nada na tela fala em portas ocupadas ou ALU disputada."""
    texts = " ".join([*ep.CAPTIONS.values(), *ep.LABELS.values()]).lower()
    for word in ("porta ocupada", "conflito estrutural", "alu ocupada", "fora de ordem", "out-of-order"):
        assert word not in texts, word


# ---- estrutura da cena --------------------------------------------------------------
def test_one_method_per_storyboard_scene():
    plan = scene_plan("03")
    methods = [m for m in dir(ep.Ep03DecodeIssue) if m.startswith("scene_")]
    assert sorted(int(m.split("_")[1]) for m in methods) == [p.number for p in plan]
    for m in methods:
        src = inspect.getsource(getattr(ep.Ep03DecodeIssue, m))
        n = int(m.split("_")[1])
        assert f"# Roteiro: episodes/03-decode-issue.md, Cena {n} " in src, m


def test_scene_plan_durations():
    assert [p.duration for p in scene_plan("03")] == [4, 12, 12, 12, 18, 16, 11, 5]


def test_no_technical_literals_in_scene_code():
    """PCs, máscaras, ciclos e contagens vêm do traço; só as legendas (cópia do roteiro) têm números."""
    src = inspect.getsource(ep.Ep03DecodeIssue)
    for literal in ("0x10", "0x14", "0x1C", "0x20", "0x24", "\"0110\"", "\"0001\"", "\"1111\"", "\"1001\"",
                    "0b", "== 2", "== 1", "lanes(2)", "rec(2)", "mask(2)", "c = 2"):
        assert literal not in src, literal


def test_scene_geometry_inside_safe_area():
    from rainv import layout

    xs = [ep.TOKEN_X, *ep.FIELD_X, ep.LABEL_X, *ep.MATRIX_X, ep.RAW_X, ep.READY_X, ep.VALID_X, *ep.EXEC_X,
          *ep.DECODER_FRAME_X, ep.PORT_CHIP_X, ep.BANK_X, ep.BINARY_LEFT, ep.PANEL_LEFT, ep.PANEL2_LEFT,
          ep.QUEUE7_X0, *ep.MASK7_X, *ep.ISSUED7_X]
    assert all(layout.X_MIN <= x <= layout.X_MAX for x in xs)
    # lane 0 em cima: as linhas da tabela descem de L0 a L3, nas alturas do bloco Execute
    assert list(decode.ROW_Y) == sorted(decode.ROW_Y, reverse=True)


def test_components_inside_safe_area(di):
    from rainv import layout

    rows = [(ln.text, ln.rd, ln.rs1, ln.rs2) for ln in di.lanes(2)]
    mobs = [decode.DecodeTable(rows, ep.TOKEN_X, ep.FIELD_X, ep.LABEL_X), decode.CompareMatrix(ep.MATRIX_X),
            decode.MaskColumn("raw_group", di.raw_mask(2), ep.RAW_X),
            decode.MaskColumn("issue_valid", di.issue_mask(2), ep.VALID_X),
            decode.RegisterReadPorts(ep.BANK_X, ep.BANK_TOP)]
    for mob in mobs:
        assert layout.X_MIN - 1e-6 <= mob.get_left()[0] and mob.get_right()[0] <= layout.X_MAX + 1e-6
        assert layout.Y_MIN - 1e-6 <= mob.get_bottom()[1] and mob.get_top()[1] <= layout.Y_MAX + 1e-6


# ---- ciclos das cenas -----------------------------------------------------------------
def test_derived_cycles_match_storyboard(derived):
    assert derived.c_free == 1
    assert derived.c_raw == 2
    assert derived.c_walk == [3, 4]
    assert derived.issued == {1: 4, 2: 1, 3: 1, 4: 4}
    assert derived.discard == ([0x20, 0x24], 5)
    assert f"Ciclo {derived.c_free}:" in ep.CAPTIONS["04a"]


def test_captions_quote_the_trace(di, derived):
    c = derived.c_raw
    assert f"issue_valid = {bits(di.issue_mask(derived.c_free))}" in ep.CAPTIONS["04b"]
    assert f"raw_group = {bits(di.raw_mask(c))}" in ep.CAPTIONS["05b"]
    assert f"issue_valid = {bits(di.issue_mask(c))}" in ep.CAPTIONS["06c"]
    assert f"issue_count = {di.issue_count(c)}" in ep.CAPTIONS["06c"]
    lanes = di.lanes(c)
    assert lanes[1].text.startswith("add x6, x5") and lanes[0].text.startswith("add x5")
    assert lanes[3].text.startswith("beq")


# ---- Tabela F do roteiro (observado) ---------------------------------------------------
TABLE_F = {  # ciclo → (PCs da janela L0..L3, raw_group, prontas, issue_valid, issue_count)
    1: ([0x00, 0x04, 0x08, 0x0C], "0000", "1111", "1111", 4),
    2: ([0x10, 0x14, 0x18, 0x1C], "0110", "1001", "0001", 1),
    3: ([0x14, 0x18, 0x1C, 0x20], "0010", "1101", "0001", 1),
    4: ([0x18, 0x1C, 0x20, 0x24], "0000", "1111", "1111", 4),
}


@pytest.mark.parametrize("c", sorted(TABLE_F))
def test_storyboard_table_f(di, c):
    pcs, raw, ready, valid, count = TABLE_F[c]
    assert di.window_pcs(c) == pcs
    assert bits(di.raw_mask(c)) == raw
    assert bits(di.ready(c)) == ready
    assert bits(di.issue_mask(c)) == valid
    assert di.issue_count(c) == count
    assert not di.stall(c)
    assert bits(di.pending_mask(c)) == "0000"


def test_queue_state_around_the_decision(di):
    """Cena 2 (ciclo 2): a janela é o topo da fila; cena 7: depois da decisão a fila tem 7, e só 1 sai por ciclo."""
    assert di.pointers(2) == (4, 0) and di.occupancy(2) == 4
    assert [e.pc for e in di.entries(2)][:4] == di.window_pcs(2)
    assert di.pointers(3) == (5, 4) and di.occupancy(3) == 7
    assert [e.pc for e in di.entries(3)] == [0x14, 0x18, 0x1C, 0x20, 0x24, 0x28, 0x2C]
    assert di.push_pop(2) == (4, 1)
    assert di.push_pop(3) == (0, 1)
    assert di.pointers(4) == (6, 4) and di.occupancy(4) == 6


# ---- máscaras: significado dos bits -----------------------------------------------------
def test_mask_bit_order_lane3_left():
    assert bits([False, True, True, False]) == "0110"  # L1 e L2
    assert bits([True, False, False, False]) == "0001"  # só L0
    assert bits([True, False, False, True]) == "1001"  # L0 e L3


def test_raw_0110_means_lanes_1_and_2(di):
    lanes = di.lanes(2)
    assert [ln.lane for ln in lanes if ln.raw] == [1, 2]
    assert di.raw_producer(2, 1) == (0, 5)  # L1 lê x5, escrito por L0
    assert di.raw_producer(2, 2) == (1, 6)  # L2 lê x6, escrito por L1
    assert di.raw_producer(2, 3) is None and di.raw_producer(2, 0) is None
    beq = lanes[3]
    assert beq.rd is None and beq.rs1 == 0 and beq.rs2 == 0  # não escreve; só lê x0
    assert di.rec(2)["x_decode"]["reg_write"][3] == 0


def test_four_masks_are_distinct_in_cycle_2(di):
    """Candidatas prontas (1001) ≠ dependência (0110) ≠ prefixo/emitidas (0001)."""
    ready, raw, cons, issued = di.ready(2), di.raw_mask(2), prefix(di.ready(2)), di.issue_mask(2)
    assert (bits(ready), bits(raw), bits(cons), bits(issued)) == ("1001", "0110", "0001", "0001")
    assert ready[3] and not issued[3]  # o beq está pronto, mas não sai


# ---- regras do issue_unit sobre todo o traço --------------------------------------------
def test_compare_matches_rtl_formula_and_raw_group(di):
    for c in CYCLES:
        cmp = di.compare(c)
        assert set(cmp) == {(j, lane) for lane in range(4) for j in range(lane)}
        raw = [any(cmp[(j, lane)] for j in range(lane)) for lane in range(4)]
        assert raw == di.raw_mask(c), c


@pytest.mark.parametrize("ready,expected", [
    ([True, True, True, True], [True, True, True, True]),
    ([True, False, False, True], [True, False, False, False]),
    ([False, True, True, True], [False, False, False, False]),
    ([True, True, False, True], [True, True, False, False]),
])
def test_prefix_rule(ready, expected):
    assert prefix(ready) == expected


def test_issue_is_always_a_prefix(di):
    """Nunca sai fora de ordem: issue_valid é sempre 1…10…0 (a partir de L0)."""
    for c in CYCLES:
        iss = di.issue_mask(c)
        n = sum(iss)
        assert iss == [i < n for i in range(4)], c
        assert n == di.issue_count(c) or any(di.rec(c)["x_decode"]["illegal"])
        assert iss == [a and not b for a, b in zip(prefix(di.ready(c)), di.rec(c)["x_decode"]["illegal"])]


def test_blocked_instructions_stay_in_window_in_order(di):
    """Sem mispredict no ciclo: o que não saiu continua na janela do ciclo seguinte, na mesma ordem, no topo."""
    for c in CYCLES:
        if c + 1 > max(CYCLES) or di.rec(c)["branch"]["mispredict"] or di.rec(c + 1)["branch"]["mispredict"]:
            continue
        cur, n = di.window_pcs(c), di.issue_count(c)
        if not cur:
            continue
        assert di.window_pcs(c + 1)[:len(cur) - n] == cur[n:], c


def test_issued_prefix_reaches_execute_next_cycle(di):
    for c in (1, 2, 3, 4):
        n = di.issue_count(c)
        assert [p for p in di.ex_pcs(c + 1) if p is not None] == di.window_pcs(c)[:n], c


def test_stall_rule(di):
    """stall_request = group_valid[0] & (issue_count == 0) (issue_unit.v:39); no T1 nunca acontece."""
    for c in CYCLES:
        r = di.rec(c)
        expected = bool(r["window"]["valid"][0]) and di.issue_count(c) == 0
        assert di.stall(c) == expected, c
    assert not any(di.stall(c) for c in CYCLES)


def test_trace_check_rejects_tampered_mask(videos_dir, tmp_path):
    doc = json.loads((videos_dir / "data/t1_decode_issue.json").read_text(encoding="utf-8"))
    rec = next(r for r in doc["cycles"] if r["cycle"] == 2)
    rec["issue"]["valid"] = [1, 0, 0, 1]  # o beq "ultrapassando": não é o que o RTL faz
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError):
        DecodeIssueTrace(bad)


# ---- decodificação ---------------------------------------------------------------------
def test_fields_of_add_x5_x1_x2():
    f = {x.name: x.bits for x in dmod.fields(0x002082B3)}
    assert f == {"funct7": "0000000", "rs2": "00010", "rs1": "00001", "funct3": "000", "rd": "00101",
                 "opcode": "0110011"}
    assert 0b0110011 in ep.OPCODE_NAMES


def test_decoded_words_match_rom(di):
    for c in CYCLES:
        for ln in di.lanes(c):
            if ln.valid:
                assert ln.word == di.rom[ln.pc]


def test_eight_reads_in_cycle_2(di):
    reads = [(ln.lane, r) for ln in di.lanes(2) for r in (ln.rs1, ln.rs2) if r is not None]
    assert len(reads) == 8


# ---- dados × RTL --------------------------------------------------------------------------
def test_common_groups_equal_frontend_and_canonical(videos_dir):
    d = json.loads((videos_dir / "data/t1_decode_issue.json").read_text(encoding="utf-8"))
    f = json.loads((videos_dir / "data/t1_frontend.json").read_text(encoding="utf-8"))
    c = json.loads((videos_dir / "data/t1_canonical.json").read_text(encoding="utf-8"))
    assert d["program"] == f["program"] == c["program"]
    for rd, rf, rc in zip(d["cycles"], f["cycles"], c["cycles"]):
        assert {k: v for k, v in rd.items() if k not in ("x_decode", "x_issue")} == rf, rd["cycle"]
        assert {k: v for k, v in rd.items() if not k.startswith("x_")} == rc, rd["cycle"]
    assert d["source"]["rtl_dirty"] is False


def test_decode_trace_matches_cpu_testbench(videos_dir):
    import importlib.util

    spec = importlib.util.spec_from_file_location("extract_trace", videos_dir / "tools/extract_trace.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    doc = json.loads((videos_dir / "data/t1_decode_issue.json").read_text(encoding="utf-8"))
    assert mod.check_tb(doc) == []


@pytest.mark.skipif(shutil.which("iverilog") is None or shutil.which("vvp") is None,
                    reason="Icarus Verilog não instalado")
def test_json_equals_fresh_simulation(videos_dir, tmp_path):
    """O JSON versionado é exatamente o que o RTL atual produz (sem edição à mão)."""
    out = tmp_path / "fresh.json"
    subprocess.run([sys.executable, str(videos_dir / "tools/extract_trace.py"), "--program", "t1_canonical",
                    "--cycles", "19", "--frontend", "--decode", "--out", str(out)], check=True, capture_output=True)
    fresh = json.loads(out.read_text(encoding="utf-8"))
    saved = json.loads((videos_dir / "data/t1_decode_issue.json").read_text(encoding="utf-8"))
    assert fresh["program"] == saved["program"]
    assert fresh["cycles"] == saved["cycles"]


# ---- componentes -----------------------------------------------------------------------
def test_mask_column_word_is_rtl_order():
    col = decode.MaskColumn("raw_group", [False, True, True, False], 0.0)
    assert col.bits == [False, True, True, False]
    assert col.word.text == "0110"


def test_decode_table_tracks_values_and_marks(di):
    t = decode.DecodeTable([(ln.text, ln.rd, ln.rs1, ln.rs2) for ln in di.lanes(1)])
    assert t.values[:3] == ["x1", "x0", decode.EMPTY]
    t.mark(0, "rd")
    assert t.marked == {0}
    t.set_fields([(ln.text, ln.rd, ln.rs1, ln.rs2) for ln in di.lanes(2)])
    assert t.values[:3] == ["x5", "x1", "x2"] and not t.marked


# ---- manifesto / CLI ---------------------------------------------------------------------
def test_manifest_ep03_renderable_and_05_07_not():
    m = manifest.load()
    ep3 = m.episodes["03"]
    assert ep3.renderable()[0]
    assert ep3.g4 == "pendente"
    assert ep3.audio and "ep03" in str(ep3.audio)
    for n in ("05", "06", "07"):
        assert not m.episodes[n].renderable()[0], n
    assert [e for e, x in m.episodes.items() if x.renderable()[0]] == ["01", "02", "03", "04"]
