"""TracePlayer, decodificador RV32 e leitura dos roteiros."""

import pytest

from rainv.trace import Trace
from rainv.utils.rv32 import decode
from rainv.utils.storyboard import quoted_texts, scene_plan, storyboard_path
from rainv.utils.timing import check_plan
from rainv.utils.traces import TraceModelError, TracePlayer


@pytest.fixture(scope="module")
def player(videos_dir):
    return TracePlayer(Trace.load(videos_dir / "data/t1_canonical.json"))


# ---- rv32 -------------------------------------------------------------------
@pytest.mark.parametrize("word,pc,text,short", [
    (0x00100093, 0x00, "addi x1, x0, 1", "addi x1"),
    (0x00400213, 0x0C, "addi x4, x0, 4", "addi x4"),
])
def test_decode_addi(word, pc, text, short):
    i = decode(word, pc)
    assert i.text() == text and i.short() == short
    assert i.writes == int(short[-1]) and set(i.reads) == {0}


def test_decode_from_rom_matches_reference_program(player):
    """Desmontagem da ROM gravada no traço = tabela de reference-traces.md."""
    assert player.instr(0x10).text(compact=True) == "add x5,x1,x2"
    assert player.instr(0x14).text(compact=True) == "add x6,x5,x3"
    assert player.instr(0x18).text(compact=True) == "add x7,x6,x4"
    assert player.instr(0x1C).text(compact=True) == "beq x0,x0,0x24"
    i = player.instr(0x14)
    assert i.writes == 6 and 5 in i.reads


def test_decode_rejects_pc_outside_rom(player):
    with pytest.raises(TraceModelError):
        player.instr(0x1000)


# ---- TracePlayer --------------------------------------------------------------
def test_player_ep01_states(player):
    s0, s1, s2, s3, s4 = (player.state(c) for c in range(5))
    assert s0.fetch == ["00@0", "04@0", "08@0", "0C@0"] and not s0.queue
    assert s1.queue == ["00@0", "04@0", "08@0", "0C@0"] and s1.fetch[0] == "10@1"
    assert s2.exec == ["00@0", "04@0", "08@0", "0C@0"]
    assert s3.memwb == ["00@0", "04@0", "08@0", "0C@0"] and s3.exec[0] == "10@1"
    assert len(s3.queue) == 7 and s3.fetch == []
    assert s4.memwb[0] == "10@1" and s4.exec[0] == "14@1" and len(s4.queue) == 6


def test_player_issue_decision_cycle2(player):
    assert player.issued(2) == ["10@1"]
    assert player.first_blocked_lane(2) == 1
    assert player.raw_producer(2, 1) == (0, 5)
    assert player.raw_producer(2, 0) is None


def test_player_register_writes_only_at_cycle3(player):
    assert player.register_writes(2) == {}
    assert player.register_writes(3) == {1: 1, 2: 2, 3: 3, 4: 4}


def test_player_uids_stable_and_in_order(player):
    """Nenhuma ultrapassagem: a ordem relativa na janela nunca muda (M2)."""
    for c in range(player.trace.first_cycle, player.trace.last_cycle):
        a, b = player.state(c).queue, player.state(c + 1).queue
        common = [u for u in a if u in b]
        assert common == [u for u in b if u in common], c


def test_player_rejects_divergent_trace(videos_dir):
    t = Trace.load(videos_dir / "data/t1_canonical.json")
    t._by_cycle[2]["queue"]["occupancy"] = 3
    with pytest.raises(TraceModelError):
        TracePlayer(t)


# ---- roteiros -----------------------------------------------------------------
@pytest.mark.parametrize("ep", ["01", "02", "03", "04", "05", "06", "07"])
def test_storyboard_scenes_cover_90s(ep):
    plan = scene_plan(ep)
    records = [{"number": p.number, "effective_start": p.start, "effective_end": p.end,
                "planned_start": p.start, "planned_end": p.end} for p in plan]
    assert check_plan(records, 90.0) == []
    assert [p.number for p in plan] == list(range(1, len(plan) + 1))


def test_storyboard_path_excludes_visual_spec():
    assert storyboard_path("01").name == "01-overview.md"


def test_ep01_plan_values():
    plan = scene_plan("01")
    assert [(p.start, p.end) for p in plan] == [(0, 4), (4, 14), (14, 26), (26, 44), (44, 62), (62, 74), (74, 85), (85, 90)]


def test_quoted_texts_contains_screen_text():
    q = quoted_texts("01")
    assert "L0 é sempre a mais antiga." in q
