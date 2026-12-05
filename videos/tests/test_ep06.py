"""EP06: load, store, RAM de 4 portas, bypass store→load, writeback e aposentadoria fiéis ao traço e ao RTL;
textos e estrutura."""

import inspect
import json
import shutil
import subprocess
import sys
import tomllib

import pytest

from rainv import layout, theme
from rainv.components import memwb as mc
from rainv.production import manifest
from rainv.scenes import ep06_memory_writeback as ep
from rainv.utils.memwb import BYPASS_PAIRS, T1, T2, MemWBTrace, merge_bytes
from rainv.utils.storyboard import quoted_texts, scene_plan


@pytest.fixture(scope="module")
def t1():
    return MemWBTrace(T1)


@pytest.fixture(scope="module")
def t2():
    return MemWBTrace(T2)


@pytest.fixture(scope="module")
def derived(t1, t2):
    """Os casos que a cena acha no traço (sem renderizar)."""
    obj = ep.Ep06MemoryWriteback.__new__(ep.Ep06MemoryWriteback)
    obj.t1, obj.t2 = t1, t2
    obj._derive()
    return obj


def _all(t1, t2):
    return [(tr, c) for tr in (t1, t2) for c in tr.cycles]


def _valid(tr, c):
    return [ln for ln in tr.memwb(c) if ln.valid]


# ==== os 12 testes pedidos =================================================================
def test_01_load_identification(t2, derived):
    ld = derived.load
    assert (derived.c_load, ld.lane, ld.pc) == (6, 0, 0x1C)
    assert t2.text(ld.pc) == "lw x5, 0x100(x0)"
    assert ld.mem_read and not ld.mem_write and ld.request and ld.wb_sel == 1 and ld.source == "load"
    assert ld.rd == 5 and ld.write_enable and ld.data == ld.load_result == 0x55
    # todo load válido do traço pede à RAM, escolhe o dado da memória e escreve rd
    loads = [(c, ln) for c in t2.cycles for ln in _valid(t2, c) if ln.kind == "load"]
    assert [c for c, _ in loads] == [6, 10, 23, 25, 27]
    for c, ln in loads:
        assert ln.mem_read and ln.request and ln.wb_sel == 1 and ln.write_enable and ln.data == ln.load_result, c


def test_02_store_identification(t2, derived):
    st = derived.store
    assert (derived.c_store, st.lane, st.pc) == (9, 0, 0x24)
    assert t2.text(st.pc) == "sw x6, 0x108(x0)"
    assert st.mem_write and not st.mem_read and st.store and st.byte_mask == 0b1111
    assert not st.reg_write and not st.write_enable and st.no_write_reason == "store"
    stores = [(c, ln) for c in t2.cycles for ln in _valid(t2, c) if ln.kind == "store"]
    assert [c for c, _ in stores] == [4, 5, 9, 13, 23]
    for c, ln in stores:
        assert ln.store and ln.request and not ln.write_enable and not ln.mem_read, c


def test_03_addresses_come_from_execute(t2, derived):
    """Endereço em Mem/WB = resultado de Execute no ciclo anterior = rs1 + imediato."""
    ax = derived.addr_lane
    assert (derived.c_addr, ax.a, ax.b, ax.alu_result) == (5, 0, 0x100, 0x100)
    n = 0
    for c in t2.cycles:
        for ln in _valid(t2, c):
            if not ln.request:
                continue
            ex = next(e for e in t2.ex_lanes(c - 1) if e.valid and e.pc == ln.pc and e.lane == ln.lane)
            ins = t2.instr(ln.pc)
            assert ln.result == ex.alu_result == (ex.a + ex.b) & 0xFFFFFFFF, c
            assert ex.b == ins.imm & 0xFFFFFFFF and ln.address == ln.result & ~3, c
            n += 1
    assert n == 10
    # rs1 ≠ x0 também: lw x17, 0x89(x16) no ciclo 27 → 0x77 + 0x89 = 0x100
    ln = t2.lane(27, 0x7C)
    ex = next(e for e in t2.ex_lanes(26) if e.valid and e.pc == 0x7C)
    assert (ex.a, ex.b, ln.address, ln.data) == (0x77, 0x89, 0x100, 0x55)


def test_04_read_and_write_data(t2, derived):
    # leitura: a palavra da RAM do ciclo (sem store mais antigo no mesmo endereço)
    ld = derived.load
    assert ld.ram_word == ld.read_word == t2.ram_at(derived.c_load, 0x100) == 0x55
    # escrita: o dado do store é o rs2 que chegou a Execute e vira a palavra da RAM só depois da borda
    st = derived.store
    ex = next(e for e in t2.ex_lanes(derived.c_store - 1) if e.valid and e.pc == st.pc)
    assert st.store_data == t2.operands_raw(derived.c_store - 1, ex.lane)[1] == 0xAA
    assert t2.ram_at(derived.c_store, 0x108) == 0 and t2.ram_at(derived.c_store + 1, 0x108) == 0xAA
    # estado final da RAM (as 5 palavras tocadas pelo programa)
    last = t2.cycles[-1]
    assert [t2.ram_at(last, a) for a in derived.ram_addrs] == [0x55, 0x66, 0xAA, 0xCC, 0x77]


def test_05_sw_lw_0x110_same_cycle(t2, derived):
    c, r, o = derived.c_sl, derived.sl_load, derived.sl_store
    assert (c, o, r, derived.sl_addr) == (23, 0, 1, 0x110)
    st, ld = t2.memwb(c)[o], t2.memwb(c)[r]
    assert (st.pc, t2.text(st.pc)) == (0x6C, "sw x13, 0x110(x0)")
    assert (ld.pc, t2.text(ld.pc)) == (0x70, "lw x14, 0x110(x0)")
    assert [ln.valid for ln in t2.memwb(c)] == [True, True, False, False]
    assert st.store_data == 0x77 and t2.regfile(c)[13] == 0x77
    # antes da borda: RAM ainda 0 (zerada pelo banco de testes); a porta da L1 aplica o store da L0
    assert t2.ram_at(c, 0x110) == 0 and ld.ram_word == 0
    assert t2.bypass_hits(c)[(r, o)] and ld.read_word == ld.load_result == ld.data == 0x77
    assert [s.word for s in t2.bypass_chain(c, r)] == [0, 0x77]
    # efeitos na mesma borda: RAM e banco
    assert t2.regfile(c)[14] == 0 and t2.regfile(c + 1)[14] == 0x77 and t2.ram_at(c + 1, 0x110) == 0x77
    assert t2.writes(c) == [(14, 0x77)]
    # a L3 tem hit (L3←L0) no traço, mas está inválida: sem pedido, lê 0
    l3 = t2.memwb(c)[3]
    assert t2.bypass_hits(c)[(3, 0)] and not l3.valid and not l3.request and l3.read_word == 0
    # no ciclo 25, outro lw em 0x110 lê 0x77 da própria RAM (sem bypass)
    l2 = t2.lane(25, 0x78)
    assert l2.ram_word == l2.read_word == 0x77 and not any(t2.bypass_hits(25).values())


MEM_TB = r"""
`timescale 1ns/1ps
module tb;
  reg clk = 0;
  reg [3:0] rv, we; reg [127:0] addr, wd; reg [15:0] be;
  wire [127:0] rd; wire [3:0] av;
  memory_4wide #(.WORDS(16)) ram (.clk(clk), .request_valid(rv), .write_enable(we), .address(addr),
      .write_data(wd), .byte_enable(be), .read_data(rd), .address_valid(av));
  integer i;
  initial begin
    for (i = 0; i < 16; i = i + 1) ram.mem[i] = 32'h0;
    ram.mem[4] = 32'h11111111;
    // A: L0 load, L1 store no mesmo endereço -> o load NÃO vê o store mais jovem
    rv = 4'b0011; we = 4'b0010; addr = {32'h0, 32'h0, 32'h10, 32'h10}; wd = {32'h0, 32'h0, 32'hAAAAAAAA, 32'h0};
    be = {4'h0, 4'h0, 4'hF, 4'h0}; #1;
    $display("A %h", rd[31:0]);
    clk = 1; #1; clk = 0; #1;
    $display("A2 %h", ram.mem[4]);
    // B: L0 e L2 gravam o mesmo byte -> vence a mais jovem (L2); L3 lê: vê a cadeia L0 -> L2
    rv = 4'b1101; we = 4'b0101; addr = {32'h20, 32'h20, 32'h0, 32'h20};
    wd = {32'h0, 32'h000000BB, 32'h0, 32'h0000CC33}; be = {4'h0, 4'h1, 4'h0, 4'h3}; #1;
    $display("B %h", rd[127:96]);
    clk = 1; #1; clk = 0; #1;
    $display("B2 %h", ram.mem[8]);
    // C: lane sem pedido lê 0 e não escreve
    rv = 4'b0000; we = 4'b0001; addr = {32'h0, 32'h0, 32'h0, 32'h20}; wd = {96'h0, 32'hFFFFFFFF}; be = {12'h0, 4'hF}; #1;
    $display("C %h", rd[31:0]);
    clk = 1; #1; clk = 0; #1;
    $display("C2 %h", ram.mem[8]);
    $finish;
  end
endmodule
"""


def test_06_priority_between_simultaneous_operations(repo_dir, tmp_path, t2):
    """Ordem de programa dentro do grupo, executada no próprio ``memory_4wide.v`` (Icarus) e no traço."""
    # traço: só pares (lane mais jovem ← lane mais antiga) existem, e cada acerto exige store válido no mesmo endereço
    for c in t2.cycles:
        assert sorted(t2.bypass_hits(c)) == sorted(BYPASS_PAIRS)
        assert all(o < r for r, o in t2.bypass_hits(c))
    # modelo da escrita: lanes 0 → 3, a mais jovem vence por byte
    w = merge_bytes(merge_bytes(0, 0x0000CC33, 0b0011), 0x000000BB, 0b0001)
    assert w == 0x0000CCBB
    if shutil.which("iverilog") is None or shutil.which("vvp") is None:
        pytest.skip("Icarus Verilog não instalado")
    tb = tmp_path / "tb.v"
    tb.write_text(MEM_TB, encoding="utf-8")
    out = tmp_path / "sim"
    subprocess.run(["iverilog", "-g2012", "-o", str(out), str(tb), str(repo_dir / "src/memory_4wide.v")],
                   check=True, capture_output=True)
    res = dict(line.split() for line in subprocess.run(["vvp", "-n", str(out)], check=True, capture_output=True,
                                                         text=True).stdout.splitlines() if line[:1] in "ABC")
    assert res["A"] == "11111111"     # o load da L0 não vê o store da L1 (mais jovem)
    assert res["A2"] == "aaaaaaaa"    # o store vale na borda
    assert res["B"] == "0000ccbb"     # L3 vê L0 e L2, em ordem: o byte 0 da L2 vence
    assert res["B2"] == "0000ccbb"    # na borda, idem: a lane mais jovem vence por byte
    assert res["C"] == "00000000"     # sem pedido: lê 0
    assert res["C2"] == "0000ccbb"    # e não escreve


def test_07_register_writes(t1, t2, derived):
    for tr, c in _all(t1, t2):
        lanes = tr.memwb(c)
        assert tr.writes(c) == [(ln.rd, ln.data) for ln in lanes if ln.write_enable]
        for ln in lanes:
            if ln.write_enable:
                assert ln.data == (ln.load_result if ln.wb_sel == 1 else ln.result)
        if c + 1 in tr.cycles:
            after = tr.regfile(c)
            for r, v in tr.writes(c):
                after[r] = v
            assert after == tr.regfile(c + 1), c
    # ciclo 25: uma escrita de Execute (0xEE) e uma da memória (0x77), na mesma borda
    wb = {ln.rd: (ln.source, ln.data) for ln in derived.wb_lanes}
    assert wb == {15: ("ALU", 0xEE), 16: ("load", 0x77)}
    assert t2.regfile(26)[15] == 0xEE and t2.regfile(26)[16] == 0x77 and t2.regfile(25)[15] == 0
    # ciclo 9: 4 lanes válidas, 1 escrita (store e nops não escrevem)
    assert [ln.no_write_reason for ln in t2.memwb(9)] == ["store", None, "rd = x0", "rd = x0"]


def test_08_invalidated_instructions_never_write(t1, t2):
    # T1 ciclo 6: 0x20 (addi x8, x0, 99) e 0x24 foram anuladas em Execute no ciclo 5
    assert t1.kill_mask(5) == [False, False, True, True] and t1.ghosts(6) == [2, 3]
    l2 = t1.memwb(6)[2]
    assert l2.pc == 0x20 and not l2.valid and l2.data == 99 and not l2.write_enable and not l2.retire
    assert all(t1.regfile(c)[8] != 99 for c in t1.cycles)
    for tr, c in _all(t1, t2):
        for lane in tr.ghosts(c):
            ln = tr.memwb(c)[lane]
            assert not (ln.valid or ln.write_enable or ln.request or ln.store or ln.retire), (c, lane)
        for ln in tr.memwb(c):
            if not ln.valid:
                assert not (ln.write_enable or ln.request or ln.store or ln.retire)
    assert [(c, t1.ghosts(c)) for c in t1.cycles if t1.ghosts(c)] == [(6, [2, 3]), (10, [1, 2, 3]), (15, [1]),
                                                                    (18, [1, 2, 3])]


def test_09_x0_never_written(t1, t2):
    for tr, c in _all(t1, t2):
        assert tr.regfile(c)[0] == 0
        assert all(r != 0 for r, _ in tr.writes(c))
    # T2 ciclo 13: addi x0, x0, 5 e lui x0 têm reg_write = 1, mas rd = x0: não escrevem
    x0 = [ln for ln in t2.memwb(13) if ln.valid and ln.rd == 0]
    assert [t2.text(ln.pc) for ln in x0] == ["addi x0, x0, 5", "lui x0, 0x12345"]
    assert all(ln.reg_write and not ln.write_enable and ln.no_write_reason == "rd = x0" for ln in x0)
    assert x0[1].data == 0x12345000 and x0[1].wb_sel == 3


def test_10_in_order_retirement(t1, t2, videos_dir):
    for tr in (t1, t2):
        seq = tr.retired_pcs()
        for c in tr.cycles:
            mask = tr.retire(c)
            assert mask == sorted(mask, reverse=True), (tr.name, c)   # prefixo L0..Lk
        # cada instrução aposentada é a seguinte, em ordem de programa, da anterior
        for (c0, l0, p0), (_, _, p1) in zip(seq, seq[1:]):
            assert tr.prediction(c0 - 1, l0).actual_next == p1, (tr.name, c0, p0)
    # o cronograma do T1 é o do testbench da CPU (máscara e PCs por ciclo)
    sched = _extract_module(videos_dir).tb_schedule()
    for c in t1.cycles:
        mask, pcs = sched.get(c, ([False] * 4, [0] * 4))   # ciclos sem at(...) valem 0000
        assert t1.retire(c) == [bool(b) for b in mask], c
        assert [p for cc, _, p in t1.retired_pcs() if cc == c] == [p for b, p in zip(mask, pcs) if b], c
    assert _extract_module(videos_dir).check_tb(json.loads(T1.read_text(encoding="utf-8"))) == []


def test_11_retired_count(t1, t2, derived):
    per = [(c, t1.retire_count(c), len(t1.writes(c))) for c in t1.cycles if t1.retire_count(c)]
    assert per == [(3, 4, 4), (4, 1, 1), (5, 1, 1), (6, 2, 1), (9, 3, 3), (10, 1, 0), (13, 1, 1), (14, 2, 1),
                   (15, 1, 0), (18, 1, 0)]
    assert (derived.retired, derived.written, len(t1.cycles)) == (17, 12, 19)
    for tr in (t1, t2):
        for c in tr.cycles[:-1]:
            assert tr.perf_retired(c + 1) == tr.perf_retired(c) + tr.retire_count(c)
    assert t1.perf_retired(18) == 16 and t1.perf_retired(18) + t1.retire_count(18) == 17
    assert (t2.retired_total(), t2.write_total()) == (52, 34)


@pytest.mark.parametrize("name,args", [
    ("t1_memory_writeback.json", ["--program", "t1_canonical", "--cycles", "19", "--check-tb"]),
    ("t2_memory_writeback.json", ["--program", "t2_hazards", "--hex", "inputs/cpu/hazards.hex", "--cycles", "40",
                                  "--check-program"]),
])
def test_12_json_equals_fresh_simulation(videos_dir, tmp_path, name, args):
    if shutil.which("iverilog") is None or shutil.which("vvp") is None:
        pytest.skip("Icarus Verilog não instalado")
    out = tmp_path / "fresh.json"
    subprocess.run([sys.executable, str(videos_dir / "tools/extract_trace.py"), *args,
                    "--frontend", "--decode", "--execute", "--forward", "--memory", "--out", str(out)],
                   check=True, capture_output=True)
    fresh = json.loads(out.read_text(encoding="utf-8"))
    saved = json.loads((videos_dir / "data" / name).read_text(encoding="utf-8"))
    assert fresh["program"] == saved["program"]
    assert fresh["cycles"] == saved["cycles"]
    assert saved["source"]["rtl_dirty"] is False and saved["source"]["rtl_commit"] == "2d61cd6"


# ==== textos ===============================================================================
def test_captions_are_verbatim_from_storyboard():
    quoted = quoted_texts("06")
    for key, text in ep.CAPTIONS.items():
        assert text in quoted, f"CAPTIONS[{key!r}] não está no roteiro: {text!r}"


def test_labels_are_from_storyboard(repo_dir):
    story = (repo_dir / "docs/videos/episodes/06-memory-writeback.md").read_text(encoding="utf-8")
    for key, text in ep.LABELS.items():
        probe = text.split("{")[0].strip() or text.split("}")[-1].strip()
        assert probe in story, f"LABELS[{key!r}] não está no roteiro: {text!r}"


def test_captions_respect_reading_limits():
    from rainv.utils.text import styled

    for key, text in ep.CAPTIONS.items():
        assert theme.count_words(text) <= theme.MAX_WORDS_PER_LINE, key
        if key != "08a":
            assert styled(text, "body").width <= layout.CAPTION_MAX_WIDTH, key
    closing = theme.count_words(ep.CAPTIONS["08a"]) + theme.count_words(ep.CAPTIONS["08b"])
    assert closing / 3 <= scene_plan("06")[-1].duration      # B-15: leitura do encerramento em 5 s


def test_captions_quote_the_trace(derived):
    derived._check_captions()  # levanta se uma legenda citar número diferente do traço


def test_narration_voice_mix_and_no_signal_names(repo_dir):
    doc = tomllib.loads((repo_dir / "videos/audio/ep06/audio.toml").read_text(encoding="utf-8"))
    ep05 = tomllib.loads((repo_dir / "videos/audio/ep05/audio.toml").read_text(encoding="utf-8"))
    assert doc["voice"] == {"engine": "piper", "model": "pt_BR-cadu-medium", "length_scale": 1.08,
                            "noise_scale": 0.5, "noise_w": 0.333, "sentence_silence": 0.22}
    assert doc["voice"] == ep05["voice"] and doc["music"] == ep05["music"] and doc["mix"] == ep05["mix"]
    assert doc["music"]["track"] == "rainv-estudo" and "lexicon" not in doc
    assert all("pace" not in line for line in doc["lines"])  # voz nunca acelerada fala a fala
    spoken = " ".join(line["text"] for line in doc["lines"])
    assert spoken.startswith("RAIN-V")
    low = spoken.lower()
    for word in ("write_enable", "retire_valid", "request", "0x", "0001", "0011", "load", "store", "writeback",
                 "kokoro", "reset", "zerad"):
        assert word not in low, word


def test_no_false_claims_on_screen():
    texts = " ".join([*ep.CAPTIONS.values(), *ep.LABELS.values()]).lower()
    for word in ("começa zerada", "reset zera", "árbitro escolhe", "espera a porta", "fila de memória", "cache",
                 "store buffer", "trap", "desfaz"):
        assert word not in texts, word
    assert "não tem reset" in ep.LABELS["no_reset"]
    assert "até {m} acessos" in ep.LABELS["observed"]


def test_rtl_has_no_ram_reset_and_no_arbitration(repo_dir):
    from rainv.components.verilog import read_snippet

    assert "SEM reset" in (repo_dir / "src/memory_4wide.v").read_text(encoding="utf-8").splitlines()[14]
    arb = read_snippet("memory_arbiter.v", 26, 28, "assign grant = request_valid;")
    assert arb == ["assign grant = request_valid;", "assign stalled_requests = 4'b0000;",
                   "assign issue_allow_mask = 4'b1111;"]


# ==== estrutura da cena ====================================================================
def test_one_method_per_storyboard_scene():
    plan = scene_plan("06")
    methods = [m for m in dir(ep.Ep06MemoryWriteback) if m.startswith("scene_")]
    assert sorted(int(m.split("_")[1]) for m in methods) == [p.number for p in plan]
    for m in methods:
        src = inspect.getsource(getattr(ep.Ep06MemoryWriteback, m))
        assert f"# Roteiro: episodes/06-memory-writeback.md, Cena {int(m.split('_')[1])} " in src, m


def test_scene_plan_durations():
    assert [p.duration for p in scene_plan("06")] == [4, 10, 16, 10, 20, 13, 12, 5]


def test_no_technical_literals_in_scene_code():
    src = inspect.getsource(ep.Ep06MemoryWriteback)
    for literal in ("0x55", "0xAA", "0x77", "0x100", "0x110", "0x108", "0xEE", "== 6", "== 9", "== 23", "== 25",
                    "rec(6)", "rec(23)", "memwb(23)", "memwb(25)", "(23)", "(25)", "= 17", "= 12", "\"0010\"",
                    "\"0011\"", "= 119", "= 272"):
        assert literal not in src, literal


def test_scene_geometry_inside_safe_area():
    xs = [ep.PANEL_LEFT, ep.NOTE_LEFT, ep.CHAIN_LEFT, *ep.MUX_LEFT, ep.MASK_LEGEND_X, ep.LEGEND_LEFT,
          ep.RETIRE_PANEL_LEFT, *mc.FRAME_X, mc.TOKEN_X, *mc.COL_X.values(), *mc.RAM_X, mc.BANK_LEFT,
          mc.LANE_LABEL_X]
    assert all(layout.X_MIN <= x <= layout.X_MAX for x in xs)
    ys = [ep.PANEL_TOP, ep.PANEL5_TOP, ep.NOTE_Y, *ep.LEGEND_Y, ep.COUNTER_Y, *mc.BOX_Y, *mc.RAM_Y, mc.HEADER_Y,
          mc.CHAIN_Y, mc.MUX_Y]
    assert all(layout.Y_MIN <= y <= layout.Y_MAX for y in ys)


def test_components_inside_safe_area(t1, t2, derived):
    ram = mc.RamBlock("RAM de dados", derived.ram_addrs, [0] * 5, "5 de 256 palavras")
    view = mc.MemWBView("Memory/Writeback", {"exec": "de Execute", "store": "dado do store", "read": "lido",
                                             "wb": "para o banco"}, ram, "banco")
    chain = mc.BypassChain([("palavra da RAM", "0", theme.SIG_DATA), ("store da L0 · mesmo endereço", "0x77",
                                                                     theme.SIG_FORWARD),
                            ("lido pela L1", "0x77", theme.ST_MEMWB)], ep.CHAIN_LEFT)
    muxes = [mc.WritebackMux(t2.text(ln.pc), [("Execute", "0x110"), ("memória", "0x77")], "para o banco", left)
             for ln, left in zip(derived.wb_lanes, ep.MUX_LEFT)]
    tline = mc.RetireTimeline(t1.cycles, "ciclo")
    toks = [view.token(i, t2.text(ln.pc)) for i, ln in enumerate(t2.memwb(9))]
    for mob in [view, chain, *muxes, tline, *toks]:
        assert layout.X_MIN - 1e-6 <= mob.get_left()[0] and mob.get_right()[0] <= layout.X_MAX + 1e-6
        assert layout.Y_MIN - 1e-6 <= mob.get_bottom()[1] and mob.get_top()[1] <= layout.Y_MAX + 1e-6
    # R-MID: nada desce até as legendas (R-CAP)
    for mob in [chain, *muxes]:
        assert mob.get_bottom()[1] >= layout.R_MID[0] - 1e-6


def test_verilog_panels_cite_the_right_lines():
    from rainv.components.verilog import VerilogPanel, read_snippet

    assert "older<r" in read_snippet("memory_4wide.v", 59, 62, "for (older=0; older<r; older=older+1) begin: FORWARD")[0]
    assert "write_enable[i]=1;" in read_snippet("writeback_unit.v", 36, 38,
                                                "if (valid_in[i] && reg_write_in[i] && !exception_mask[i]")[2]
    assert read_snippet("central_processing_unit.v", 293, 294, "assign retire_valid = mem_valid;") == [
        "assign retire_valid = mem_valid;", "assign retire_pc = mem_pc;"]
    assert ".effective_address(mem_result)" in read_snippet("central_processing_unit.v", 279, 279,
                                                           ".effective_address(mem_result)")[0]
    for args, top in ((("memory_4wide.v", 59, 62, "for (older=0"), ep.PANEL5_TOP),
                      (("writeback_unit.v", 36, 38, "if (valid_in"), ep.PANEL_TOP),
                      (("memory_arbiter.v", 26, 28, "assign grant"), ep.PANEL_TOP)):
        p = VerilogPanel(*args[:3], anchor=args[3], left=ep.PANEL_LEFT, top=top, ligatures=False)
        assert p.get_bottom()[1] >= layout.R_MID[0] - 1e-6 and p.get_right()[0] <= layout.X_MAX


# ==== dados × RTL ===========================================================================
@pytest.mark.parametrize("group,key,lane,value,cycle", [
    ("x_memwb", "read_word", 1, 0, 23),      # "o load leria a RAM antiga": recusado
    ("x_memwb", "ram_word", 1, 0x77, 23),    # a RAM "já teria" 0x77 antes da borda
    ("x_memwb", "request", 3, True, 23),     # lane inválida "pediria" à RAM
    ("x_memwb", "store", 0, False, 23),      # o store "não seria aplicado"
    ("x_memwb", "safe_prefix", 1, False, 23),
    ("wb", "write_enable", 2, True, 6),      # escrita de lane inválida
    ("wb", "data", 1, 0x110, 23),            # writeback com o endereço no lugar do dado
    ("retire", "valid", 2, True, 23),        # aposentadoria de lane inválida
    ("x_memwb", "perf_retired", None, 0, 24),
])
def test_trace_check_rejects_tampered_json(videos_dir, tmp_path, group, key, lane, value, cycle):
    doc = json.loads((videos_dir / "data/t2_memory_writeback.json").read_text(encoding="utf-8"))
    rec = next(r for r in doc["cycles"] if r["cycle"] == cycle)
    if lane is None:
        rec[group][key] = value
    else:
        rec[group][key][lane] = value
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError):
        MemWBTrace(bad)


def test_trace_check_rejects_ram_written_before_the_edge(videos_dir, tmp_path):
    doc = json.loads((videos_dir / "data/t2_memory_writeback.json").read_text(encoding="utf-8"))
    rec = next(r for r in doc["cycles"] if r["cycle"] == 23)
    rec["x_ram"].append([0x110, 0x77])
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(doc), encoding="utf-8")
    with pytest.raises(ValueError):
        MemWBTrace(bad)


def _extract_module(videos_dir):
    import importlib.util

    spec = importlib.util.spec_from_file_location("extract_trace", videos_dir / "tools/extract_trace.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_t2_matches_program_reference(videos_dir):
    mod = _extract_module(videos_dir)
    doc = json.loads((videos_dir / "data/t2_memory_writeback.json").read_text(encoding="utf-8"))
    assert mod.check_program(doc, "inputs/cpu/hazards.hex") == []


def test_common_groups_equal_forwarding_traces(videos_dir):
    new = ("x_memwb", "x_bypass", "x_ram")
    for name in ("t1", "t2"):
        m = json.loads((videos_dir / f"data/{name}_memory_writeback.json").read_text(encoding="utf-8"))
        f = json.loads((videos_dir / f"data/{name}_forwarding.json").read_text(encoding="utf-8"))
        assert m["program"] == f["program"]
        for rm, rf in zip(m["cycles"], f["cycles"]):
            assert {k: v for k, v in rm.items() if k not in new} == rf, (name, rm["cycle"])
        # a janela x_dmem do EP05 é um recorte da RAM completa
        for rm in m["cycles"]:
            words = {a: v for a, v in rm["x_ram"]}
            dm = rm["x_dmem"]
            assert [words.get(dm["base"] + 4 * k, 0) for k in range(len(dm["words"]))] == dm["words"]


def test_testbench_zeroes_ram_documented(videos_dir, repo_dir):
    tb = (videos_dir / "tools/trace_tb.v").read_text(encoding="utf-8")
    assert "dut.memory.ram.mem[i] = 32'b0" in tb and "cpu_program_tb.v:67" in tb
    doc = json.loads((videos_dir / "data/t2_memory_writeback.json").read_text(encoding="utf-8"))
    assert "zera" in doc["source"]["memory_extensions"] or "RAM" in doc["source"]["memory_extensions"]


# ==== manifesto =============================================================================
def test_manifest_ep06_renderable_and_07_not():
    m = manifest.load()
    e = m.episodes["06"]
    assert e.renderable()[0]
    assert e.g4 == "pendente" and e.g3 == "aprovado"
    assert e.audio and "ep06" in str(e.audio)
    assert not m.episodes["07"].renderable()[0]
    assert [n for n, x in m.episodes.items() if x.renderable()[0]] == ["01", "02", "03", "04", "05", "06"]
