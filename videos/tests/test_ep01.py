"""EP01: textos idênticos ao roteiro, dados do traço e estrutura da cena."""

import inspect
import json

import pytest

from rainv.scenes import ep01_overview as ep
from rainv.utils.storyboard import quoted_texts, scene_plan


@pytest.fixture(scope="module")
def quoted():
    return quoted_texts("01")


def test_captions_are_verbatim_from_storyboard(quoted):
    for key, text in ep.CAPTIONS.items():
        assert text in quoted, f"CAPTIONS[{key!r}] não está no roteiro: {text!r}"


def test_labels_are_from_storyboard(quoted):
    for key, text in ep.LABELS.items():
        assert text in quoted or f"{text}: 0" in quoted, key


def test_block_caption_breaks_documented(repo_dir):
    spec = (repo_dir / "docs/videos/episodes/01-overview-visual.md").read_text(encoding="utf-8")
    for stage, k in ep.BLOCK_CAPTION_BREAK.items():
        words = ep.CAPTIONS[f"04{stage}"].split()
        assert f'"{" ".join(words[:k])} / {" ".join(words[k:])}"' in spec, stage


def test_ipc_caption_matches_benchmark_data(videos_dir):
    bench = json.loads((videos_dir / "data/t4_benchmark.json").read_text(encoding="utf-8"))
    for name in ep.BENCH_PROGRAMS:
        run = bench["programs"][name]["predicao"]
        assert ep.pt_br(run["retired"] / run["cycles"]) in ep.CAPTIONS["07b"]


def test_one_method_per_storyboard_scene():
    plan = scene_plan("01")
    methods = [m for m in dir(ep.Ep01Overview) if m.startswith("scene_")]
    assert sorted(int(m.split("_")[1]) for m in methods) == [p.number for p in plan]
    for m in methods:
        src = inspect.getsource(getattr(ep.Ep01Overview, m))
        n = int(m.split("_")[1])
        assert f"# Roteiro: episodes/01-overview.md, Cena {n} " in src, m


def test_no_technical_literals_in_scene():
    """PCs, valores e máscaras vêm do TracePlayer/JSON, não de literais na cena."""
    src = inspect.getsource(ep)
    for literal in ("0x10", "0x14", "0x20", "\"1111\"", "\"0001\"", "3.73", "0.99", "194", "131"):
        assert literal not in src, literal


def test_outro_minimap_fits_safe_area():
    from rainv import layout
    from rainv.components.pipeline import PipelineMiniMap

    m = PipelineMiniMap().scale(ep.MINIMAP_OUTRO_SCALE)
    assert m.width <= 2 * layout.X_MAX


def test_scene_geometry_inside_safe_area():
    from rainv import layout

    xs = [ep.S2_PROGRAM_X, *ep.S2_CPU[:2], *ep.S3_STACK[:2], *ep.S6_WINDOW, *ep.S6_ISSUE, *ep.S6_EXEC, ep.S6_LANE_LABEL_X,
          ep.S7_AXIS_X, ep.S7_AXIS_X + ep.S7_UNIT * 4]
    assert all(layout.X_MIN <= x <= layout.X_MAX for x in xs)
