"""EP05: RAW, forwarding, prioridade da escrita mais jovem e load-use fiéis ao traço e ao RTL; textos e estrutura."""

import inspect
import json
import shutil
import subprocess
import sys
import tomllib

import pytest

from rainv import layout, theme
from rainv.components import forwarding as fc
from rainv.production import manifest
from rainv.scenes import ep05_hazards_forwarding as ep
from rainv.utils.forwarding import T1, T2, ForwardingTrace, source_index, source_lane, source_stage
from rainv.utils.storyboard import quoted_texts, scene_plan


@pytest.fixture(scope="module")
def t1():
    return ForwardingTrace(T1)


@pytest.fixture(scope="module")
def t2():
    return ForwardingTrace(T2)


@pytest.fixture(scope="module")
def derived(t1, t2):
    """Os casos que a cena acha no traço (sem renderizar)."""
    obj = ep.Ep05HazardsForwarding.__new__(ep.Ep05HazardsForwarding)
    obj.t1, obj.t2 = t1, t2
    obj._derive()
    return obj


def _all(t1, t2):
    return [(tr, c) for tr in (t1, t2) for c in tr.cycles]


# ==== os 12 testes pedidos =================================================================
def test_01_raw_identification(t1, derived):
    c, lane = derived.c_raw, derived.cons_lane
    ln = t1.lanes(c)[lane]
    assert ln.raw and not ln.issued
    prod_lane, reg = t1.raw_producer(c, lane)
    assert t1.lanes(c)[prod_lane].issued and prod_lane < lane
    assert t1.text(derived.prod_pc) == "add x5, x1, x2" and t1.text(derived.cons_pc) == "add x6, x5, x3"
    assert reg == 5 and t1.instr(derived.prod_pc).rd == reg and reg in (ln.rs1, ln.rs2)
    assert (c, derived.c_fwd, derived.c_wb) == (2, 3, 4)


def test_02_producer_selection(t1, derived):
    c = derived.c_fwd
    rs1, rs2 = derived.fwd_ops
    s1, s2 = t1.sources(c)[rs1.source], t1.sources(c)[rs2.source]
    assert (rs1.reg, rs1.source, s1.stage, s1.lane, s1.pc) == (5, 3, "exec", 0, derived.prod_pc)
    assert (rs2.reg, rs2.source, s2.stage, s2.lane) == (3, 5, "memwb", 2)
    assert (rs1.value, rs2.value) == (3, 3) and (rs1.bank, rs2.bank) == (0, 0)
    # numeração das fontes: 0–3 = Execute L3…L0, 4–7 = Mem/WB L3…L0 (LANE = 3 − g)
    assert [(source_stage(p), source_lane(p)) for p in range(8)] == \
        [("exec", 3), ("exec", 2), ("exec", 1), ("exec", 0), ("memwb", 3), ("memwb", 2), ("memwb", 1), ("memwb", 0)]
    assert all(source_index(source_stage(p), source_lane(p)) == p for p in range(8))


def test_03_youngest_writer_priority(t1, t2, derived):
    young, old = derived.young, derived.old
    assert (young.index, young.stage, young.lane, old.index, old.stage, old.lane) == (3, "exec", 0, 4, "memwb", 3)
    assert old.lane > young.lane and old.index > young.index      # lane maior, mas mais antiga
    assert old.superseded and not old.pending and not old.forward and not young.superseded
    # em todo ciclo: o operando encaminhado vem sempre da escrita MAIS JOVEM daquele registrador
    for tr, c in _all(t1, t2):
        for lane in range(4):
            for w in ("rs1", "rs2"):
                op = tr.operand(c, lane, w)
                if op.source is not None:
                    assert op.source == tr.writers(c, op.reg)[0].index, (tr.name, c, lane, w)
                    assert op.value == tr.sources(c)[op.source].data
    assert t2.superseded_cycles() == [5, 9] and t1.superseded_cycles() == [13, 14]


def test_04_value_7_discarded(t2, derived):
    c = derived.c_res
    assert derived.old.data == 7 and derived.c_lu == 5
    for op in derived.res_ops:
        assert op.bank == 7 and op.value != 7       # o banco tem 7 no ciclo 6; o mux não o usa
    assert all(not s.forward for s in t2.sources(derived.c_lu) if s.data == 7 and s.rd == 5)
    assert t2.regfile(c)[5] == 7


def test_05_0x55_forwarded(t2, derived):
    lu = derived.lu
    s = t2.sources(lu.resume_cycle)[lu.resume_source]
    assert (lu.resume_source, s.stage, s.lane, s.pc, s.data) == (7, "memwb", 0, lu.load_pc, 0x55)
    assert t2.text(lu.load_pc) == "lw x5, 0x100(x0)"
    assert t2.dmem(lu.resume_cycle, 0x100) == 0x55
    for op in derived.res_ops:
        assert (op.reg, op.source, op.value, op.resolved) == (5, 7, 0x55, True)


def test_06_cycle_6_and_bank_only_at_the_edge(t1, t2, derived):
    assert derived.c_res == 6 and derived.lu.resume_cycle == 6
    assert [t2.regfile(c)[5] for c in (5, 6, 7)] == [0, 7, 0x55]   # 0x55 só no banco a partir do ciclo 7
    for tr in (t1, t2):
        for c in tr.cycles[:-1]:
            expect = tr.regfile(c)
            for r, v in tr.bank_writes(c):
                if r:
                    expect[r] = v
            assert tr.regfile(c + 1) == expect, (tr.name, c)


def test_07_consumer_result(t2, derived):
    ln = derived.add_lane
    assert derived.c_after == 7 and t2.text(ln.pc) == "add x6, x5, x5"
    assert (ln.a, ln.b, ln.result) == (0x55, 0x55, 0xAA)
    assert (7 + 7) not in (ln.result,)                               # nunca o cenário errado 7 + 7
    assert any(v == 0xAA for _, v in t2.writes_to(6))


def test_08_no_forwarding_from_invalid_instructions(t1, t2):
    for tr, c in _all(t1, t2):
        ex_valid, wb = tr.ex_valid(c), tr.rec(c)["wb"]
        for s in tr.sources(c):
            if s.write:
                ok = ex_valid[s.lane] if s.stage == "exec" else bool(wb["write_enable"][s.lane])
                assert ok and s.pc is not None, (tr.name, c, s.index)
            if s.forward:
                assert s.write and s.has_data and not s.superseded
    # o load em Execute (sem dado) nunca encaminha
    assert all(not s.forward for tr, c in _all(t1, t2) for s in tr.sources(c) if s.stage == "exec" and not s.has_data)


def test_09_x0_never_forwarded(t1, t2):
    for tr, c in _all(t1, t2):
        assert tr.regfile(c)[0] == 0
        assert not any(s.write and s.rd == 0 for s in tr.sources(c))
        for lane in range(4):
            for w in ("rs1", "rs2"):
                op = tr.operand(c, lane, w)
                if op.reg == 0:
                    assert op.source is None and op.value == 0
    # o programa hazards escreve em x0 de propósito (addi x0, x0, 5 e lui x0)
    texts = [t2.text(pc) for pc in {pc for c in t2.cycles for pc in t2.ex_pcs(c) if pc is not None}]
    assert any(t.startswith("addi x0, x0, 5") for t in texts) and any(t.startswith("lui x0") for t in texts)


def test_10_load_use_stall_one_cycle(t2, derived):
    lu, c, nxt = derived.lu, derived.c_lu, derived.c_res
    assert lu.stall_cycles == [5] and lu.length == 1 and lu.full_stall == [True]
    assert t2.stall(c) and not any(t2.issue_mask(c))
    lane = derived.lu_lane
    # bloqueada: só a L0; prefixo emitível vazio; fila preservada; bolha; resultado encaminhado
    assert t2.blocked_by_load(c, lane) == (3, 5)
    assert t2.window_pcs(nxt) == t2.window_pcs(c)
    assert not any(t2.ex_valid(nxt)) and t2.issue_mask(nxt) == [True, False, False, False]
    assert t2.rec(nxt)["mem"]["pc"][0] == lu.load_pc            # a CPU não para: o load seguiu para Mem/WB
    # cada load em Execute custa 1 ciclo: 0x80 espera dois loads em sequência (3 ciclos = 1 + 2 do 2º grupo)
    assert [(lu_.lane_pc, lu_.length) for lu_ in t2.load_uses()] == \
        [(0x20, 1), (0x48, 1), (0x74, 1), (0x7C, 1), (0x80, 3)]


def test_11_in_order_issue(t1, t2, derived):
    for tr, c in _all(t1, t2):
        iss = tr.issue_mask(c)
        assert iss == sorted(iss, reverse=True), (tr.name, c)     # prefixo: L0, L0–L1, …
    c = derived.c_pre
    assert c == 9 and t2.issue_mask(c) == [True, True, False, False]
    assert t2.text(derived.lu_pre.lane_pc) == "add x9, x8, x8" and derived.pre_lane == 2
    assert t2.lanes(c)[3].valid and not t2.lanes(c)[3].issued and t2.blocked_by_load(c, 3) is None


@pytest.mark.parametrize("name,args", [
    ("t1_forwarding.json", ["--program", "t1_canonical", "--cycles", "19"]),
    ("t2_forwarding.json", ["--program", "t2_hazards", "--hex", "inputs/cpu/hazards.hex", "--cycles", "40",
                            "--check-program"]),
])
def test_12_json_equals_fresh_simulation(videos_dir, tmp_path, name, args):
    if shutil.which("iverilog") is None or shutil.which("vvp") is None:
        pytest.skip("Icarus Verilog não instalado")
    out = tmp_path / "fresh.json"
    subprocess.run([sys.executable, str(videos_dir / "tools/extract_trace.py"), *args,
                    "--frontend", "--decode", "--execute", "--forward", "--out", str(out)],
                   check=True, capture_output=True)
    fresh = json.loads(out.read_text(encoding="utf-8"))
    saved = json.loads((videos_dir / "data" / name).read_text(encoding="utf-8"))
    assert fresh["program"] == saved["program"]
    assert fresh["cycles"] == saved["cycles"]
    assert saved["source"]["rtl_dirty"] is False


# ==== textos ===============================================================================
def test_captions_are_verbatim_from_storyboard():
    quoted = quoted_texts("05")
    for key, text in ep.CAPTIONS.items():
        assert text in quoted, f"CAPTIONS[{key!r}] não está no roteiro: {text!r}"


def test_labels_are_from_storyboard(repo_dir):
    story = (repo_dir / "docs/videos/episodes/05-hazards-forwarding.md").read_text(encoding="utf-8")
    for key, text in ep.LABELS.items():
        probe = text.split("{")[0].strip() or text.split("}")[-1].strip()
        assert probe in story, f"LABELS[{key!r}] não está no roteiro: {text!r}"
    for row in ep.SUMMARY:
        for cell in row:
            assert cell in story, cell


def test_captions_respect_reading_limits():
    from rainv.utils.text import styled

    for key, text in ep.CAPTIONS.items():
        assert theme.count_words(text) <= theme.MAX_WORDS_PER_LINE, key
        if key != "09a":
            assert styled(text, "body").width <= layout.CAPTION_MAX_WIDTH, key
    assert styled(ep.CAPTIONS["09a"], "scene_title").width <= layout.X_MAX - layout.X_MIN


def test_captions_quote_the_trace(derived):
    derived._check_captions()  # levanta se uma legenda citar número diferente do traço


def test_narration_voice_mix_and_no_signal_names(repo_dir):
    doc = tomllib.loads((repo_dir / "videos/audio/ep05/audio.toml").read_text(encoding="utf-8"))
    ep04 = tomllib.loads((repo_dir / "videos/audio/ep04/audio.toml").read_text(encoding="utf-8"))
    assert doc["voice"] == {"engine": "piper", "model": "pt_BR-cadu-medium", "length_scale": 1.08,
                            "noise_scale": 0.5, "noise_w": 0.333, "sentence_silence": 0.22}
    assert doc["voice"] == ep04["voice"] and doc["music"] == ep04["music"] and doc["mix"] == ep04["mix"]
    assert doc["music"]["track"] == "rainv-estudo"
    assert all("pace" not in line for line in doc["lines"])  # voz nunca acelerada fala a fala
    spoken = " ".join(line["text"] for line in doc["lines"])
    assert spoken.startswith("RAIN-V")
    low = spoken.lower()
    for word in ("forward_source", "issue_valid", "pending", "0x", "0001", "0000", "load", "stall", "kokoro"):
        assert word not in low, word
    assert "forwarding" in doc["lines"][3]["text"] and doc["lines"][3]["id"] == "03a"   # termo apresentado
    assert doc["lexicon"]["forwarding"]["status"] == "candidata"


def test_no_frozen_cpu_or_wrong_sum_claims():
    texts = " ".join([*ep.CAPTIONS.values(), *ep.LABELS.values()]).lower()
    for word in ("cpu para", "tudo para", "pipeline para", "14", "7 + 7"):
        assert word not in texts, word
    assert "seguem" in ep.CAPTIONS["05b"]


# ==== estrutura da cena ====================================================================
def test_one_method_per_storyboard_scene():
    plan = scene_plan("05")
    methods = [m for m in dir(ep.Ep05HazardsForwarding) if m.startswith("scene_")]
    assert sorted(int(m.split("_")[1]) for m in methods) == [p.number for p in plan]
    for m in methods:
        src = inspect.getsource(getattr(ep.Ep05HazardsForwarding, m))
        assert f"# Roteiro: episodes/05-hazards-forwarding.md, Cena {int(m.split('_')[1])} " in src, m


def test_scene_plan_durations():
    assert [p.duration for p in scene_plan("05")] == [4, 10, 14, 12, 14, 14, 9, 8, 5]


def test_no_technical_literals_in_scene_code():
    src = inspect.getsource(ep.Ep05HazardsForwarding)
    for literal in ("0x55", "0xAA", "0x100", "0x20", "0x48", "== 5", "== 6", "== 9", "c = 5", "c = 6",
                    "rec(5)", "rec(6)", "lanes(5)", "lanes(6)", "(9)", "\"0000\"", "\"0001\"", "\"0011\"", "= 85"):
        assert literal not in src, literal


def test_scene_geometry_inside_safe_area():
    xs = [*ep.GRID_COL_X, ep.GRID_TOKEN_X, ep.PANEL_LEFT, ep.PANEL5_LEFT, ep.LEGEND_LEFT, ep.MASK_LEGEND_X,
          ep.STALL_X, *ep.TABLE_X, *[a for b in fc.STAGE_X.values() for a in b], *fc.TOKEN_X.values(),
          *fc.RESULT_X.values(), *fc.BADGE_X.values(), *fc.GUTTER_X.values(), fc.ISSUE_COL_X, fc.BANK_LEFT,
          fc.NAME_LEFT, fc.OUT_X, fc.MUX_X]
    assert all(layout.X_MIN <= x <= layout.X_MAX for x in xs)
    ys = [*ep.GRID_ROW_Y, ep.GAP_Y, ep.PANEL_TOP, *ep.LEGEND_Y, *ep.NOTE_Y, *ep.TABLE_Y, ep.TABLE_HEADER_Y,
          *fc.BOX_Y, fc.HEADER_Y, *fc.OPERAND_Y.values()]
    assert all(layout.Y_MIN <= y <= layout.Y_MAX for y in ys)


def test_components_inside_safe_area(t1, t2):
    dp = fc.ForwardingDatapath({"issue": "Decode/Issue", "exec": "Execute", "memwb": "Memory/Writeback"}, "banco")
    mobs = [dp, dp.all_badges(),
            *[fc.OperandMux(w, f"{w} · x5", "7", "banco" if w == "rs1" else None) for w in ("rs1", "rs2")],
            fc.HazardGrid(["add x5, x1, x2", "add x6, x5, x3"], [2, 3, 4], list(ep.GRID_COL_X), list(ep.GRID_ROW_Y),
                          "ciclo", ep.GRID_TOKEN_X, cell_h=ep.GRID_CELL_H),
            *[dp.token("issue", k, t2.text(pc)) for k, pc in enumerate(t2.window_pcs(5)) if pc is not None]]
    for mob in mobs:
        assert layout.X_MIN - 1e-6 <= mob.get_left()[0] and mob.get_right()[0] <= layout.X_MAX + 1e-6
        assert layout.Y_MIN - 1e-6 <= mob.get_bottom()[1] and mob.get_top()[1] <= layout.Y_MAX + 1e-6


def test_verilog_panels_cite_the_right_lines():
    from rainv.components.verilog import read_snippet

    assert "rs1_values[i*32 +: 32] = source_data" in read_snippet("forwarding_unit.v", 35, 37,
                                                                   "if (uses_rs1[i] && !hit_rs1[i] &&")[2]
    assert "superseded[p] = 1'b1" in read_snippet("central_processing_unit.v", 158, 160,
                                                   "if (source_write[q] && source_write[p] &&")[2]
    assert "pending_source & source_has_data" in read_snippet("central_processing_unit.v", 162, 163,
                                                               "wire [7:0] forward_source")[1]
    assert "hit_rs1[i] = 1'b1" in read_snippet("forwarding_unit.v", 37, 38,
                                                "rs1_values[i*32 +: 32] = source_data[p*32 +: 32];")[1]


# ==== dados × RTL ===========================================================================
@pytest.mark.parametrize("group,key,lane,value", [
    ("x_forward", "rs1_value", 0, 7),      # "o add receberia 7": recusado
    ("x_forward", "superseded", 4, 0),     # o 7 deixaria de estar superado
    ("x_forward", "bank_rs1", 0, 0x55),    # o banco "já teria" 0x55 no ciclo 6
    ("x_regfile", None, 5, 0x55),          # x5 escrito antes da borda real
])
def test_trace_check_rejects_tampered_json(videos_dir, tmp_path, group, key, lane, value):
    doc = json.loads((videos_dir / "data/t2_forwarding.json").read_text(encoding="utf-8"))
    cyc = 5 if key == "superseded" else 6
    rec = next(r for r in doc["cycles"] if r["cycle"] == cyc)
    target = rec[group] if key is None else rec[group][key]
    target[lane] = value
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError):
        ForwardingTrace(bad)


def _extract_module(videos_dir):
    import importlib.util

    spec = importlib.util.spec_from_file_location("extract_trace", videos_dir / "tools/extract_trace.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_t2_matches_program_reference(videos_dir):
    mod = _extract_module(videos_dir)
    doc = json.loads((videos_dir / "data/t2_forwarding.json").read_text(encoding="utf-8"))
    assert mod.check_program(doc, "inputs/cpu/hazards.hex") == []
    doc["cycles"][-1]["x_dmem"]["words"][0] = 7
    assert mod.check_program(doc, "inputs/cpu/hazards.hex")


def test_t1_common_groups_equal_execute_trace(videos_dir):
    f = json.loads((videos_dir / "data/t1_forwarding.json").read_text(encoding="utf-8"))
    e = json.loads((videos_dir / "data/t1_execute.json").read_text(encoding="utf-8"))
    assert f["program"] == e["program"]
    new = ("x_forward", "x_regfile", "x_dmem")
    for rf, re_ in zip(f["cycles"], e["cycles"]):
        assert {k: v for k, v in rf.items() if k not in new} == re_, rf["cycle"]
    assert _extract_module(videos_dir).check_tb(f) == []


# ==== manifesto =============================================================================
def test_manifest_ep05_renderable_and_06_07_not():
    m = manifest.load()
    ep5 = m.episodes["05"]
    assert ep5.renderable()[0]
    assert ep5.g4 == "pendente"
    assert ep5.audio and "ep05" in str(ep5.audio)
    for n in ("06", "07"):
        assert not m.episodes[n].renderable()[0], n
    assert [e for e, x in m.episodes.items() if x.renderable()[0]] == ["01", "02", "03", "04", "05"]
