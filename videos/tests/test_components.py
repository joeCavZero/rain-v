"""Componentes reutilizáveis (geometria, estados e regras do visual-style)."""

import re

import numpy as np
import pytest

from rainv import layout, theme
from rainv.components.caption import CaptionBand
from rainv.components.clock import ClockIndicator, CycleCounter
from rainv.components.icons import check_icon, lock_icon
from rainv.components.instruction import MODES, InstrToken, ValueTag
from rainv.components.pipeline import (Block, DataFlowArrow, InstructionQueue, LaneStack, PipelineMiniMap,
                                       PipelineView, StageBlock)
from rainv.components.registers import BitMask, RegisterFile
from rainv.components.verilog import AnchorError, VerilogPanel, read_snippet
from rainv.utils.text import glyph_slice, styled


def test_token_modes_geometry():
    for mode, g in MODES.items():
        t = InstrToken("addi x1", "00@0", mode, "fetch" if mode != "neutral" else None)
        assert t.box.width == pytest.approx(g.width) and t.box.height == pytest.approx(g.height)
        assert t.label is not None and t.label.width < g.width


def test_ghost_has_no_text_and_visible_needs_text():
    g = InstrToken(None, "10@1", "lane", "fetch", ghost=True)
    assert g.label is None and len(g.submobjects) == 1
    assert g.box.get_stroke_opacity() == pytest.approx(theme.DIM_OPACITY)
    with pytest.raises(ValueError):
        InstrToken(None, "x", "lane")
    with pytest.raises(ValueError):
        InstrToken("addi", "x", "bogus")


def test_token_morph_updates_state_and_keeps_mobject_dim():
    t = InstrToken("addi x1", "00@0", "lane", "fetch", position=[-5, 1, 0])
    anim = t.morph([-2.6, 2, 0], mode="cell", stage="queue", dim=0.3)
    assert (t.mode, t.stage, t.dimming) == ("cell", "queue", 0.3)
    assert t.dim == 3  # Mobject.dim (dimensão espacial) não é sobrescrito
    anim.begin()
    anim.interpolate(1)
    anim.finish()
    assert np.allclose(t.get_center(), [-2.6, 2, 0])


def test_token_highlight_and_text_point():
    t = InstrToken("add x6,x5,x3", "14@1", "full", "queue", highlights=((7, 9, theme.SIG_STALL),))
    sl = glyph_slice("add x6,x5,x3", 7, 9)
    assert all(m.get_fill_color().to_hex().upper() == theme.SIG_STALL.upper() for m in t.label[sl])
    assert t.text_point(7, 9, "top")[1] > t.text_point(7, 9, "bottom")[1]


def test_glyph_slice_skips_spaces():
    assert glyph_slice("addi x1, x0, 1", 5, 7) == slice(4, 6)


def test_value_tag():
    v = ValueTag(4, [1, 1, 0])
    assert v.label.text == "4" and np.allclose(v.get_center(), [1, 1, 0])


def test_lane_stack_matches_layout():
    stack = LaneStack(4, *layout.PIPE_COLUMNS["fetch"], *layout.BLOCK_Y)
    for i in range(4):
        assert stack.centers_y[i] == pytest.approx(layout.lane_y(i))
    assert stack.centers_y == sorted(stack.centers_y, reverse=True)  # L0 em cima


def test_pipeline_view_queue_is_not_a_stage():
    view = PipelineView()
    assert list(view.parts) == list(theme.STAGES)
    assert isinstance(view.queue, InstructionQueue) and not isinstance(view.queue, Block)
    assert len(view.queue.cells) == layout.QUEUE_DEPTH == 8
    for s in ("fetch", "issue", "exec", "memwb"):
        assert isinstance(view.block(s), StageBlock)
        x0, x1 = layout.PIPE_COLUMNS[s]
        assert view.block(s).frame.get_left()[0] == pytest.approx(x0)
        assert view.block(s).frame.get_right()[0] == pytest.approx(x1)
    q = view.queue
    assert q.width < view.block("fetch").width
    assert q.cell_center(0)[1] > q.cell_center(7)[1]  # head em cima


def test_block_activation_states():
    b = StageBlock("exec", *layout.PIPE_COLUMNS["exec"])
    assert b.frame.get_fill_color().to_hex().upper() == theme.SURFACE.upper()
    b.set_active(True)
    assert b.active and b.frame.get_fill_color().to_hex().upper() == theme.SURFACE_2.upper()
    b.set_active(False)
    assert not b.active and b.glow.get_stroke_opacity() == 0


def test_data_flow_arrow_kinds():
    for kind in ("bus", "dependency", "forward", "control"):
        DataFlowArrow([0, 0, 0], [1, 0, 0], kind=kind)
    with pytest.raises(ValueError):
        DataFlowArrow([0, 0, 0], [1, 0, 0], kind="x")


def test_minimap_fits_top_band():
    m = PipelineMiniMap()
    assert list(m.boxes) == list(theme.STAGES)
    assert m.get_left()[0] == pytest.approx(layout.X_MIN)
    assert m.boxes["queue"].height < m.boxes["fetch"].height
    assert layout.R_TOP[0] <= m.get_bottom()[1] and m.get_top()[1] <= layout.R_TOP[1]


def test_caption_band_rules():
    band = CaptionBand()
    band.add_line("uma")
    band.add_line("duas")
    band.add_line("três")
    assert [i.text for i in band.items] == ["duas", "três"]
    with pytest.raises(ValueError):
        band.add_line("um dois três quatro cinco seis sete oito nove dez onze doze treze")
    assert band.clear() is not None and band.items == []
    assert band.clear() is None


def test_bitmask_and_register_file():
    m = BitMask("retire_valid", [False] * 4)
    assert m.set_bits([False] * 4) is None  # nada muda, nada anima
    assert m.set_bits([True] * 4) is not None
    rf = RegisterFile([1, 2, 3, 4], [0, 0, 0, 0], left=-6.2, top=-0.95)
    assert rf.cell(1).get_center()[0] < rf.cell(4).get_center()[0]
    assert rf.get_left()[0] == pytest.approx(-6.2, abs=0.05)


def test_clock_and_counter():
    c = ClockIndicator(0)
    assert c.get_right()[0] == pytest.approx(layout.CLOCK_RIGHT, abs=0.02)
    c.tick()
    c.jump_to(2)
    k = CycleCounter(0)
    k.set_value(3)
    assert k.value == 3


def test_icons_use_semantic_colors():
    assert check_icon().get_stroke_color().to_hex().upper() == theme.SIG_OK.upper()
    lock = lock_icon()
    assert any(m.get_color().to_hex().upper() == theme.SIG_STALL.upper() for m in lock.family_members_with_points())


def test_verilog_snippet_anchor():
    lines = read_snippet("central_processing_unit.v", 293, 294, "assign retire_valid = mem_valid;")
    assert lines[0].startswith("assign retire_valid")
    with pytest.raises(AnchorError):
        read_snippet("central_processing_unit.v", 293, 294, "texto que não existe")
    panel = VerilogPanel("central_processing_unit.v", 293, 294, anchor="retire_valid", highlight=[293], left=1.4, top=-0.95, width=5.2)
    assert panel.get_left()[0] == pytest.approx(1.4, abs=0.01) and panel.get_right()[0] == pytest.approx(6.6, abs=0.01)


def test_text_contrast_rules():
    with pytest.raises(ValueError):
        styled("x", "body", theme.SIG_KILL)
    with pytest.raises(ValueError):
        styled("x", "body", theme.BRAND_BLUE)  # < 48 px
    styled("x", "episode_title", theme.BRAND_BLUE)


def test_no_hardcoded_colors_outside_theme(videos_dir):
    """Cores só via ``rainv.theme`` (nenhum hex em componentes/cenas/layout)."""
    files = list((videos_dir / "src/rainv/components").glob("*.py")) + list((videos_dir / "src/rainv/scenes").glob("*.py"))
    files.append(videos_dir / "src/rainv/layout.py")
    for f in files:
        text = f.read_text(encoding="utf-8")
        assert not re.search(r"#[0-9A-Fa-f]{6}\b", text), f.name
        assert not re.search(r"\b(RED|BLUE|GREEN|YELLOW|WHITE|BLACK|GRAY|GREY)\b", text), f.name
