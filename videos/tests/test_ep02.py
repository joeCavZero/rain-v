"""EP02: textos idênticos ao roteiro, dados do traço do front-end, componentes e estrutura da cena."""

import inspect
import json

import pytest

from rainv.components import predictor, queue
from rainv.scenes import ep02_fetch as ep
from rainv.utils import frontend
from rainv.utils.frontend import FrontEndTrace
from rainv.utils.storyboard import quoted_texts, scene_plan


@pytest.fixture(scope="module")
def quoted():
    return quoted_texts("02")


@pytest.fixture(scope="module")
def fe():
    return FrontEndTrace()


@pytest.fixture(scope="module")
def derived(fe):
    """Os valores que a cena calcula do traço (sem renderizar)."""
    obj = ep.Ep02Fetch.__new__(ep.Ep02Fetch)
    obj.fe = fe
    obj._derive()
    return obj


# ---- textos -----------------------------------------------------------------------
def test_captions_are_verbatim_from_storyboard(quoted):
    for key, text in ep.CAPTIONS.items():
        assert text in quoted, f"CAPTIONS[{key!r}] não está no roteiro: {text!r}"


def test_labels_are_from_storyboard(repo_dir):
    story = (repo_dir / "docs/videos/episodes/02-fetch.md").read_text(encoding="utf-8")
    for key, text in ep.LABELS.items():
        probe = text.split("{")[0].strip()
        assert probe in story, f"LABELS[{key!r}] não está no roteiro: {text!r}"


def test_captions_respect_reading_limits():
    from rainv import theme

    for key, text in ep.CAPTIONS.items():
        assert theme.count_words(text) <= theme.MAX_WORDS_PER_LINE, key


def test_no_forbidden_concepts(repo_dir):
    """Nada de preditores que o RTL não tem (02-fetch.md, G)."""
    texts = " ".join([*ep.CAPTIONS.values(), *ep.LABELS.values()]).lower()
    narr = (repo_dir / "videos/audio/ep02/audio.toml").read_text(encoding="utf-8").lower()
    for word in ("gshare", "ras", "2 níveis", "dois níveis", "histórico global", "estágio fila", "cinco estágios"):
        assert f" {word} " not in f" {texts} " and f" {word} " not in f" {narr} ", word


# ---- estrutura da cena --------------------------------------------------------------
def test_one_method_per_storyboard_scene():
    plan = scene_plan("02")
    methods = [m for m in dir(ep.Ep02Fetch) if m.startswith("scene_")]
    assert sorted(int(m.split("_")[1]) for m in methods) == [p.number for p in plan]
    for m in methods:
        src = inspect.getsource(getattr(ep.Ep02Fetch, m))
        n = int(m.split("_")[1])
        assert f"# Roteiro: episodes/02-fetch.md, Cena {n} " in src, m


def test_no_technical_literals_in_scene_code():
    """PCs, estados, ponteiros e máscaras vêm do traço; só as legendas (cópia do roteiro) têm números."""
    src = inspect.getsource(ep.Ep02Fetch)
    for literal in ("0x2C", "0x30", "0x34", "\"0011\"", "\"10\"", "0b", "= 12", "(12)", "[12]", "== 3"):
        assert literal not in src, literal


def test_scene_geometry_inside_safe_area():
    from rainv import layout

    xs = [ep.PANEL_LEFT_WIDE, ep.PANEL_LEFT_QUEUE, ep.PLUS16_X, ep.QUESTION_X, ep.ARROW_LABEL_X,
          ep.MINI_PIPE_X0, ep.MASK_CELLS_CENTER[0], *ep.CARD_X]
    assert all(layout.X_MIN <= x <= layout.X_MAX for x in xs)
    for x in ep.CARD_X:
        assert layout.X_MIN <= x - ep.CARD_W / 2 and x + ep.CARD_W / 2 <= layout.X_MAX
    right = ep.MINI_PIPE_X0 + sum(w for _, w, _ in ep.MINI_PIPE_BOXES) + ep.MINI_PIPE_GAP * (len(ep.MINI_PIPE_BOXES) - 1)
    assert right <= layout.X_MAX
    fsm_right = ep.FSM5_CENTER_X + 1.5 * ep.FSM5_SPACING + 0.36 + 0.3  # raio + laço de 11
    assert fsm_right <= layout.X_MAX


def test_components_inside_safe_area():
    from rainv import layout

    q = queue.QueueBuffer()
    fsm = predictor.CounterFSM(center_x=ep.FSM5_CENTER_X, spacing=ep.FSM5_SPACING)
    for mob in (q, fsm):
        assert layout.X_MIN - 1e-6 <= mob.get_left()[0] and mob.get_right()[0] <= layout.X_MAX + 1e-6


# ---- legendas × traço ---------------------------------------------------------------
def test_derived_cycles_match_storyboard(derived, fe):
    assert derived.seq_cycles == [0, 1, 2]
    assert derived.stall_cycle == 3
    assert derived.pred_cycles == [10, 11, 12]
    assert (derived.branch_pc, derived.branch_target) == (0x30, 0x2C)
    assert [e.cycle for e in derived.events] == [9, 13, 14]
    assert f"Ciclo {derived.stall_cycle}:" in ep.CAPTIONS["03b"]
    assert f"Ciclo {derived.pred_cycles[-1]}:" in ep.CAPTIONS["06c"]
    assert f"0x{derived.branch_pc:02X}" in ep.CAPTIONS["04a"]
    assert f"0x{derived.branch_target:02X}" in ep.CAPTIONS["04a"] and f"0x{derived.branch_target:02X}" in ep.CAPTIONS["06b"]
    assert f"0x{derived.branch_pc + 4:02X}" in ep.CAPTIONS["04a"]
    free = frontend.QUEUE_DEPTH - fe.occupancy(derived.stall_cycle)
    assert f"só {free} vaga" in ep.CAPTIONS["03b"]


# ---- dados do front-end (t1_frontend.json) ------------------------------------------
def test_frontend_standard_groups_equal_canonical(videos_dir):
    a = json.loads((videos_dir / "data/t1_frontend.json").read_text(encoding="utf-8"))
    b = json.loads((videos_dir / "data/t1_canonical.json").read_text(encoding="utf-8"))
    assert a["program"] == b["program"] and len(a["cycles"]) == len(b["cycles"])
    for ra, rb in zip(a["cycles"], b["cycles"]):
        assert {k: v for k, v in ra.items() if not k.startswith("x_")} == rb, ra["cycle"]


TABLE_F = {  # 02-fetch.md, seção F: ciclo → (fetch_pc, PCs empurrados, ocupação, próximo PC)
    0: (0x00, [0x00, 0x04, 0x08, 0x0C], 0, 0x10),
    1: (0x10, [0x10, 0x14, 0x18, 0x1C], 4, 0x20),
    2: (0x20, [0x20, 0x24, 0x28, 0x2C], 4, 0x30),
    3: (0x30, [], 7, 0x30),
    10: (0x2C, [0x2C, 0x30], 0, 0x2C),
    11: (0x2C, [0x2C, 0x30], 2, 0x2C),
    12: (0x2C, [0x2C, 0x30], 3, 0x2C),
}


@pytest.mark.parametrize("c", sorted(TABLE_F))
def test_storyboard_table_f(fe, c):
    pc, pushed, occ, nxt = TABLE_F[c]
    assert fe.fetch_pc(c) == pc
    assert [s.pc for s in fe.slots(c) if s.pushed] == pushed
    assert fe.occupancy(c) == occ
    assert fe.fetch_pc(c + 1) == nxt


def test_stall_cycle_cannot_push(fe):
    assert not fe.can_push(3) and not fe.fetch_enable(3)
    assert fe.push_pop(3)[0] == 0


def test_queue_pointers_follow_rtl(fe):
    """head/tail/ocupação do ciclo c + 1 = c + pops/pushes (instruction_queue.v:48-57, 73-84);
    num flush (erro de previsão, ciclos 5, 9, 14, 17) a fila esvazia."""
    for c in range(0, 18):
        if fe.rec(c)["x_queue"]["flush"]:
            assert fe.occupancy(c + 1) == 0 and fe.pointers(c + 1) == (0, 0), c
            continue
        h, t = fe.pointers(c)
        push, pop = fe.push_pop(c)
        assert fe.pointers(c + 1) == ((h + pop) % 8, (t + push) % 8), c
        assert fe.occupancy(c + 1) == fe.occupancy(c) + push - pop, c
        assert 0 <= fe.occupancy(c) <= frontend.QUEUE_DEPTH


def test_queue_entries_keep_fetch_order(fe):
    """Entrada mais antiga primeiro; o que entra no fim do ciclo c aparece no fim da fila em c + 1."""
    for c in (0, 1, 2, 10, 11):
        pushed = [s.pc for s in fe.slots(c) if s.pushed]
        after = [e.pc for e in fe.entries(c + 1)]
        assert after[len(after) - len(pushed):] == pushed, c


def test_window_cycle_12(fe):
    assert [e.pc for e in fe.entries(12)][:3] == [0x30, 0x2C, 0x30]
    assert fe.window(12)[:3] == [0x30, 0x2C, 0x30]


def test_counter_and_btb_table_reference_traces_1_3(fe):
    """reference-traces §1.3: contador 12 = 01 (0–9) → 10 (10–13) → 11 (14) → 10 (15–18)."""
    expected = {**{c: 1 for c in range(0, 10)}, **{c: 2 for c in range(10, 14)}, 14: 3,
                **{c: 2 for c in range(15, 19)}}
    for c, v in expected.items():
        assert fe.counter(c, 0x30) == v, c
    assert frontend.bp_index(0x30) == frontend.btb_index(0x30) == 12
    assert fe.btb_row(9, 12)["valid"] is False
    row = fe.btb_row(10, 12)
    assert row == {"index": 12, "valid": True, "tag": 0, "target": 0x2C, "kind": 0}


def test_train_events_of_the_branch(fe):
    evs = fe.train_events(0x30)
    got = [(e.cycle, e.taken, e.predicted_taken, e.counter_before, e.counter_after, e.btb_write) for e in evs]
    assert got == [(9, True, False, 1, 2, True), (13, True, True, 2, 3, True), (14, False, True, 3, 2, False)]
    for e in evs:
        assert predictor.next_state(e.counter_before, e.taken) == e.counter_after


def test_prediction_never_shown_as_resolution(fe):
    """A previsão (Fetch, ciclo 10) acontece antes de qualquer resolução vista na cena 7 depois dela."""
    first_pred = min(c for c in range(19) if any(s.taken for s in fe.slots(c)))
    assert first_pred == 10
    assert all(e.cycle != first_pred for e in fe.train_events(0x30))


def test_nothing_before_its_cycle(fe):
    """O treino do fim do ciclo c só vale em c + 1: em c o contador ainda tem o valor antigo."""
    for e in fe.train_events(0x30):
        assert fe.counter(e.cycle, 0x30) == e.counter_before
        assert fe.counter(e.cycle + 1, 0x30) == e.counter_after


# ---- componentes --------------------------------------------------------------------
@pytest.mark.parametrize("state,taken,new", [(0, False, 0), (0, True, 1), (1, False, 0), (1, True, 2),
                                             (2, False, 1), (2, True, 3), (3, False, 2), (3, True, 3)])
def test_counter_saturate(state, taken, new):
    assert predictor.next_state(state, taken) == new


def test_counter_prediction_is_bit_1():
    assert [predictor.predicts_taken(s) for s in range(4)] == [False, False, True, True]
    with pytest.raises(ValueError):
        predictor.next_state(4, True)


def test_counter_fsm_predict_does_not_update():
    fsm = predictor.CounterFSM(state=2)
    fsm.predict()
    assert fsm.state == 2
    fsm.train(True)
    assert fsm.state == 3
    fsm.train(True)
    assert fsm.state == 3  # saturado


def test_btb_index_and_tag():
    assert predictor.btb_index(0x30) == 12 and predictor.btb_tag(0x30) == 0
    assert predictor.btb_index(0x70) == 12 and predictor.btb_tag(0x70) == 1  # mesmo índice, tag diferente


def test_btb_row_format_marks_unwritten_entries():
    empty = predictor.BTBTable.format_row({"index": 11, "valid": False, "tag": None, "target": None, "kind": None})
    assert empty[0] == "11" and set(empty[2:]) == {"—"}
    full = predictor.BTBTable.format_row({"index": 12, "valid": True, "tag": 0, "target": 0x2C, "kind": 0})
    assert "0x2C" in full and "condicional" in full


def _data(pc):
    return queue.EntryData("addi", pc, False, 0)


def test_queue_tick_follows_rtl_rules():
    q = queue.QueueBuffer()
    q.tick(0, [(None, _data(4 * i)) for i in range(4)], head=0, tail=4, occupancy=4)
    assert q.occupied_cells() == [0, 1, 2, 3]
    q.tick(1, [(None, _data(16 + 4 * i)) for i in range(4)], head=1, tail=0, occupancy=7)
    assert q.occupied_cells() == [1, 2, 3, 4, 5, 6, 7]
    with pytest.raises(ValueError, match="can_push"):  # 1 vaga: o grupo de 4 não entra
        q.tick(0, [(None, _data(0x40))], head=1, tail=1, occupancy=8)


def test_queue_tick_rejects_inconsistent_trace():
    q = queue.QueueBuffer()
    with pytest.raises(ValueError, match="incoerente"):
        q.tick(0, [(None, _data(0))], head=0, tail=2, occupancy=1)
    with pytest.raises(ValueError, match="pop"):
        q.tick(1, [], head=1, tail=0, occupancy=0)
    with pytest.raises(ValueError, match="no máximo 4"):
        q.tick(0, [(None, _data(4 * i)) for i in range(5)], head=0, tail=5, occupancy=5)


def test_can_push_threshold():
    assert [queue.can_push(o) for o in range(9)] == [True] * 5 + [False] * 4
