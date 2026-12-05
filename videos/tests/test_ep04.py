"""EP04: lanes de Execute, resolução de desvio e recuperação fiéis ao traço e ao RTL; textos e estrutura da cena."""

import inspect
import json
import shutil
import subprocess
import sys
import tomllib

import pytest

from rainv import layout, theme
from rainv.components import execute as xc
from rainv.components.decode import ROW_Y
from rainv.production import manifest
from rainv.scenes import ep04_execute as ep
from rainv.utils.decode_issue import bits
from rainv.utils.execute import ALU_OPS, ExecuteTrace, alu, kill_from
from rainv.utils.storyboard import quoted_texts, scene_plan


@pytest.fixture(scope="module")
def tr():
    return ExecuteTrace()


@pytest.fixture(scope="module")
def derived(tr):
    """Os valores que a cena calcula do traço (sem renderizar)."""
    obj = ep.Ep04Execute.__new__(ep.Ep04Execute)
    obj.tr = tr
    obj._derive()
    return obj


# ==== os 12 testes pedidos =================================================================
def test_01_lane_order_l0_on_top(tr):
    """Lane 0 em cima: as linhas descem de L0 a L3, e a ExecuteLanes desenha nessa ordem."""
    assert list(ROW_Y) == sorted(ROW_Y, reverse=True)
    lanes = ep.Ep04Execute.new_lanes(None)
    ys = [lanes.labels[i].get_center()[1] for i in range(4)]
    assert ys == sorted(ys, reverse=True)
    assert [lanes.labels[i].text for i in range(4)] == ["L0", "L1", "L2", "L3"]


def test_02_instructions_in_execute(tr, derived):
    assert derived.c_par == 2
    assert [ln.text for ln in tr.ex_lanes(2)] == ["addi x1, x0, 1", "addi x2, x0, 2", "addi x3, x0, 3",
                                                    "addi x4, x0, 4"]
    assert derived.c_br == 5
    assert tr.ex_pcs(5) == [0x18, 0x1C, 0x20, 0x24]
    assert [ln.text for ln in tr.ex_lanes(5)] == ["add x7, x6, x4", "beq x0, x0, 0x24", "addi x8, x0, 99",
                                                    "addi x9, x0, 9"]
    assert tr.ex_valid(2) == [True] * 4 and tr.ex_valid(5) == [True] * 4


def test_03_operation_results(tr):
    c2 = tr.ex_lanes(2)
    assert [(ln.op, ln.a, ln.b, ln.result) for ln in c2] == [("ADD", 0, k, k) for k in (1, 2, 3, 4)]
    c5 = tr.ex_lanes(5)
    assert (c5[0].a, c5[0].b, c5[0].result) == (6, 4, 10)
    assert (c5[2].alu_result, c5[3].alu_result) == (99, 9)
    # a ALU recalculada confere com o RTL em todos os ciclos e lanes válidas
    for c in tr.cycles:
        x = tr.rec(c)["x_exec"]
        for ln in tr.ex_lanes(c):
            if ln.valid:
                assert alu(x["alu_op"][ln.lane], ln.a, ln.b) == ln.alu_result, (c, ln.lane)
    assert set(ALU_OPS) == set(range(14))


def test_04_branch_result(tr):
    br = tr.ex_lanes(5)[1]
    rs1, rs2 = tr.operands_raw(5, 1)
    assert br.branch == "BEQ" and (rs1, rs2) == (0, 0) and br.taken
    assert tr.immediate(5, 1) == 8 and br.target == br.pc + 8 == 0x24
    assert br.rd is None  # beq não escreve: resultado "—" na tela


def test_05_prediction(tr, derived):
    p = tr.prediction(5, 1)
    assert not p.predicted_taken and p.predicted_next == 0x20
    # BTB sem entrada válida quando 0x1C foi buscado (ciclo 1)
    assert derived.c_fetch_br == 1
    assert not any(tr.btb_row(1, i)["valid"] for i in range(16))


def test_06_divergence(tr):
    p = tr.prediction(5, 1)
    assert p.actual_next == 0x24 and p.mispredict
    assert tr.lane_mispredict(5) == [False, True, False, False]
    assert tr.mispredict(5) and tr.mispredict_lane(5) == 1 and tr.correct_pc(5) == 0x24
    # as outras lanes válidas do ciclo 5 não divergem
    for lane in (0, 2, 3):
        assert not tr.prediction(5, lane).mispredict


def test_07_meaning_of_1100(tr):
    kill = tr.kill_mask(5)
    assert kill == [False, False, True, True]        # L2 e L3 anuladas
    assert bits(kill) == "1100"                       # palavra do RTL: lane 3 à esquerda
    assert bits(kill) not in ("1110", "1000")
    assert kill_from(tr.lane_mispredict(5)) == kill   # só as mais jovens que o desvio
    col = xc.KillMask("kill_mask", kill, 0.0)
    assert col.word.text == "1100"
    assert [col.boxes[i].get_center()[1] for i in range(4)] == list(ROW_Y)
    gates = col.write_gates(tr.effective(5))
    assert len(gates) == 4
    assert tr.effective(5) == [True, True, False, False]


def test_08_no_write_to_x8(tr, derived):
    assert derived.victim.lane == 2 and derived.victim.rd == 8 and derived.victim.alu_result == 99
    assert tr.writes_to(8) == []
    assert all(tr.reg(c, 8) == 0 for c in tr.cycles)
    m6 = tr.mem_lanes(6)
    assert [m["valid"] for m in m6] == [True, True, False, False]
    assert [m["write_enable"] for m in m6] == [True, False, False, False]
    assert tr.writes(6) == [(7, 10)]
    last = tr.cycles[-1]
    assert (tr.reg(last, 7), tr.reg(last, 8), tr.reg(last, 9)) == (10, 0, 9)


def test_09_recovery(tr, derived):
    assert derived.discarded == [0x28, 0x2C]
    assert tr.issue_mask(5) == [True, True, False, False]
    assert tr.pc_load(5) == (True, 0x24)
    assert tr.occupancy(6) == 0 and not any(tr.ex_valid(6))
    assert tr.fetch_pc(6) == 0x24 and tr.fetch_enable(6)


def test_10_empty_cycles_and_arrival(tr, derived):
    pen = tr.penalty(5)
    assert pen.empty_cycles == [6, 7]
    assert pen.arrival_cycle == 8 and pen.arrival_lane == 0 and pen.delay == 3
    assert tr.ex_pcs(8)[0] == 0x24
    assert derived.grid_cycles == [5, 6, 7, 8]
    # o mesmo padrão em todo erro de previsão do T1 que chega dentro do traço
    for c in tr.mispredict_cycles():
        if c + 3 <= tr.cycles[-1]:
            assert len(tr.penalty(c).empty_cycles) == 2 and tr.penalty(c).delay == 3
    assert "3 ciclos depois" in ep.CAPTIONS["07b"]
    assert ep.LABELS["empty_n"].format(n=len(pen.empty_cycles)) == "2 ciclos sem instrução em Execute"


def test_11_json_equals_fresh_simulation(videos_dir, tmp_path):
    if shutil.which("iverilog") is None or shutil.which("vvp") is None:
        pytest.skip("Icarus Verilog não instalado")
    out = tmp_path / "fresh.json"
    subprocess.run([sys.executable, str(videos_dir / "tools/extract_trace.py"), "--program", "t1_canonical",
                    "--cycles", "19", "--frontend", "--decode", "--execute", "--out", str(out)],
                   check=True, capture_output=True)
    fresh = json.loads(out.read_text(encoding="utf-8"))
    saved = json.loads((videos_dir / "data/t1_execute.json").read_text(encoding="utf-8"))
    assert fresh["program"] == saved["program"]
    assert fresh["cycles"] == saved["cycles"]


def test_12_no_out_of_order_execution(tr):
    for c in tr.cycles:
        # ordem de programa: cada lane é a instrução que segue a anterior no fluxo previsto pelo Fetch
        # (PC + 4 ou o alvo previsto; o laço do T1 volta de 0x30 para 0x2C, por isso não basta ordenar PCs)
        x = tr.rec(c)["x_exec"]
        lanes = [ln for ln in tr.ex_lanes(c) if ln.valid]
        for prev, nxt in zip(lanes, lanes[1:]):
            follow = x["predicted_target"][prev.lane] if prev.predicted_taken else prev.pc + 4
            assert nxt.pc == follow, (c, prev.lane)
        valid = tr.ex_valid(c)
        # as lanes válidas são um prefixo (L0, L0–L1, …): nunca uma lane mais jovem sem a anterior
        assert valid == sorted(valid, reverse=True), c
        # a anulação também respeita a idade: anulada → todas as seguintes anuladas
        kill = tr.kill_mask(c)
        assert kill == sorted(kill), c


# ==== textos ===============================================================================
def test_captions_are_verbatim_from_storyboard():
    quoted = quoted_texts("04")
    for key, text in ep.CAPTIONS.items():
        assert text in quoted, f"CAPTIONS[{key!r}] não está no roteiro: {text!r}"


def test_labels_are_from_storyboard(repo_dir):
    story = (repo_dir / "docs/videos/episodes/04-execution.md").read_text(encoding="utf-8")
    for key, text in ep.LABELS.items():
        probe = text.split("{")[0].strip() or text.split("}")[-1].strip()
        assert probe in story, f"LABELS[{key!r}] não está no roteiro: {text!r}"


def test_captions_respect_reading_limits():
    from rainv.utils.text import styled

    for key, text in ep.CAPTIONS.items():
        assert theme.count_words(text) <= theme.MAX_WORDS_PER_LINE, key
        if key != "08a":
            assert styled(text, "body").width <= layout.CAPTION_MAX_WIDTH, key
    assert styled(ep.CAPTIONS["08a"], "scene_title").width <= layout.X_MAX - layout.X_MIN


def test_captions_quote_the_trace(derived):
    derived._check_captions()  # levanta se uma legenda citar número diferente do traço


def test_narration_voice_mix_and_no_signal_names(repo_dir):
    doc = tomllib.loads((repo_dir / "videos/audio/ep04/audio.toml").read_text(encoding="utf-8"))
    ep03 = tomllib.loads((repo_dir / "videos/audio/ep03/audio.toml").read_text(encoding="utf-8"))
    assert doc["voice"] == {"engine": "piper", "model": "pt_BR-cadu-medium", "length_scale": 1.08,
                            "noise_scale": 0.5, "noise_w": 0.333, "sentence_silence": 0.22}
    assert doc["voice"] == ep03["voice"] and doc["music"] == ep03["music"] and doc["mix"] == ep03["mix"]
    assert all("pace" not in line for line in doc["lines"])  # voz nunca acelerada fala a fala
    spoken = " ".join(line["text"] for line in doc["lines"]).lower()
    for word in ("kill", "mask", "ex_valid", "wb_sel", "0x", "1100", "fetch", "branch", "desfe"):
        assert word not in spoken, word


def test_no_undo_or_redirect_claims():
    texts = " ".join([*ep.CAPTIONS.values(), *ep.LABELS.values()]).lower()
    for word in ("desfeit", "desfaz", "redirect", "fora de ordem"):
        assert word not in texts, word


# ==== estrutura da cena ====================================================================
def test_one_method_per_storyboard_scene():
    plan = scene_plan("04")
    methods = [m for m in dir(ep.Ep04Execute) if m.startswith("scene_")]
    assert sorted(int(m.split("_")[1]) for m in methods) == [p.number for p in plan]
    for m in methods:
        src = inspect.getsource(getattr(ep.Ep04Execute, m))
        assert f"# Roteiro: episodes/04-execution.md, Cena {int(m.split('_')[1])} " in src, m


def test_scene_plan_durations():
    assert [p.duration for p in scene_plan("04")] == [4, 13, 13, 10, 14, 18, 13, 5]


def test_no_technical_literals_in_scene_code():
    src = inspect.getsource(ep.Ep04Execute)
    for literal in ("0x18", "0x1C", "0x20", "0x24", "0x28", "0x2C", "\"1100\"", "\"1111\"", "99", "== 5",
                    "== 2", "ex_lanes(5)", "ex_lanes(2)", "rec(5)", "c = 5", "c = 2", "(16)"):
        assert literal not in src, literal


def test_scene_geometry_inside_safe_area():
    xs = [ep.LABEL_X, ep.TOKEN_X, ep.A_X, ep.B_X, ep.OP_X, ep.RES_X, ep.MASK_X, ep.PANEL_LEFT, ep.PANEL5B_LEFT,
          *ep.TABLE4_X, ep.MUX4_X, ep.MUX4_IN_X, ep.AUIPC_LEFT, *ep.ZOOM_X, ep.PRED_LEFT, ep.PRED_BOX_X,
          *ep.QUEUE6_X, ep.PC6_X, *ep.CARDS_X, ep.REGS_LEFT, *ep.GRID_X]
    assert all(layout.X_MIN <= x <= layout.X_MAX for x in xs)


def test_components_inside_safe_area(tr):
    lanes = tr.ex_lanes(5)
    ex = ep.Ep04Execute.new_lanes(None)
    ex.fill_tokens(lanes)
    mobs = [ep.Ep04Execute.new_lanes(None), xc.ExecutionLaneDiagram(ep.LABELS, ep.DIAGRAM_DX),
            xc.KillMask("kill_mask", tr.kill_mask(5), ep.MASK_X),
            xc.PredictionPanel(("Previsto", "Real"), ("0x20", "0x24"), (ep.LABELS["pred_note"], ep.LABELS["act_note"]),
                               ep.PRED_LEFT, ep.PRED_Y, ep.PRED_BOX_X),
            xc.CycleGrid([("Fetch", "fetch"), ("Decode/Issue", "issue"), ("Execute", "exec")], [5, 6, 7, 8],
                         list(ep.GRID_X), list(ep.GRID_Y)),
            *[t for t in ex.tokens if t is not None]]
    for mob in mobs:
        assert layout.X_MIN - 1e-6 <= mob.get_left()[0] and mob.get_right()[0] <= layout.X_MAX + 1e-6
        assert layout.Y_MIN - 1e-6 <= mob.get_bottom()[1] and mob.get_top()[1] <= layout.Y_MAX + 1e-6


def test_verilog_panels_cite_the_right_lines():
    from rainv.components.verilog import read_snippet

    assert "alu_src_pc" in read_snippet("operand_selection.v", 22, 23, "assign operand_a")[0]
    assert "operand_a + operand_b" in read_snippet("arithmetic_logic_unit.v", 101, 103, "ALU_ADD: begin")[1]
    assert "WB_PC_PLUS_4" in read_snippet("execution_lane.v", 70, 72, "WB_PC_PLUS_4: result")[0]
    assert "BEQ" in read_snippet("branch_unit.v", 41, 41, "BEQ:     taken = equal;")[0]
    assert "lane_mispredict" in read_snippet("branch_recovery.v", 48, 49, "assign lane_mispredict[g]")[0]
    assert "kill_mask[3]" in read_snippet("branch_recovery.v", 70, 72, "assign kill_mask[1]")[2]
    assert "ex_valid & ~kill_mask" in read_snippet("central_processing_unit.v", 252, 252,
                                                    "wire [3:0] ex_effective")[0]


# ==== dados × RTL ===========================================================================
def test_trace_check_rejects_tampered_kill_mask(videos_dir, tmp_path):
    doc = json.loads((videos_dir / "data/t1_execute.json").read_text(encoding="utf-8"))
    rec = next(r for r in doc["cycles"] if r["cycle"] == 5)
    rec["branch"]["kill_mask"] = [0, 1, 1, 1]  # "1110": anularia o próprio desvio
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError):
        ExecuteTrace(bad)


def test_trace_check_rejects_tampered_alu(videos_dir, tmp_path):
    doc = json.loads((videos_dir / "data/t1_execute.json").read_text(encoding="utf-8"))
    rec = next(r for r in doc["cycles"] if r["cycle"] == 5)
    rec["x_exec"]["alu_result"][0] = 11
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError):
        ExecuteTrace(bad)


def test_common_groups_equal_decode_issue(videos_dir):
    e = json.loads((videos_dir / "data/t1_execute.json").read_text(encoding="utf-8"))
    d = json.loads((videos_dir / "data/t1_decode_issue.json").read_text(encoding="utf-8"))
    assert e["program"] == d["program"]
    new = ("x_exec", "x_recovery", "x_mem", "x_regs")
    for re_, rd in zip(e["cycles"], d["cycles"]):
        assert {k: v for k, v in re_.items() if k not in new} == rd, re_["cycle"]
    assert e["source"]["rtl_dirty"] is False


def test_execute_trace_matches_cpu_testbench(videos_dir):
    import importlib.util

    spec = importlib.util.spec_from_file_location("extract_trace", videos_dir / "tools/extract_trace.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    doc = json.loads((videos_dir / "data/t1_execute.json").read_text(encoding="utf-8"))
    assert mod.check_tb(doc) == []


# ==== manifesto =============================================================================
def test_manifest_ep04_renderable_and_05_07_not():
    m = manifest.load()
    ep4 = m.episodes["04"]
    assert ep4.renderable()[0]
    assert ep4.g4 == "pendente"
    assert ep4.audio and "ep04" in str(ep4.audio)
    for n in ("05", "06", "07"):
        assert not m.episodes[n].renderable()[0], n
    assert [e for e, x in m.episodes.items() if x.renderable()[0]] == ["01", "02", "03", "04"]
