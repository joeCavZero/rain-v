"""Importação do pacote e carregamento do tema (valores = visual-style.md)."""

import re

import pytest

import rainv
from rainv import theme


def test_package_imports():
    import rainv.fonts  # noqa: F401
    import rainv.trace  # noqa: F401

    assert rainv.__version__


def _style_tokens(repo_dir):
    text = (repo_dir / "docs/videos/visual-style.md").read_text(encoding="utf-8")
    return dict(re.findall(r"`([A-Z][A-Z0-9_]+)`\s*\|\s*`(#[0-9A-Fa-f]{6})`", text))


def test_theme_colors_match_visual_style(repo_dir):
    tokens = _style_tokens(repo_dir)
    # 8 base + 5 estágios + 6 semânticas
    assert len(tokens) == 19, tokens
    for name, hexval in tokens.items():
        assert getattr(theme, name).upper() == hexval.upper(), name


def test_theme_has_no_extra_colors(repo_dir):
    tokens = _style_tokens(repo_dir)
    defined = {k for k, v in vars(theme).items() if isinstance(v, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", v)}
    assert defined == set(tokens), "cor no tema sem origem no visual-style.md"


def test_stage_order_and_labels():
    assert theme.STAGES == ("fetch", "queue", "issue", "exec", "memwb")
    assert [theme.STAGE_LABELS[s] for s in theme.STAGES] == [
        "Fetch", "Fila", "Decode/Issue", "Execute", "Memory/Writeback"]
    assert theme.STAGE_COLORS["exec"] == theme.ST_EXEC
    assert theme.PIPELINE_STAGE_COUNT == 4 and theme.LANES == 4


def test_scale_conversions():
    assert theme.PX_PER_UNIT == 135
    assert theme.px(135) == 1
    assert theme.font_size(36) == pytest.approx(19.2)  # 36 px = 0,2667 u de corpo
    assert theme.font_size(theme.MIN_TEXT_PX) == pytest.approx(13.8667, rel=1e-4)
    assert theme.stroke(3) == pytest.approx(2.2222, rel=1e-4)


def test_reading_rules():
    assert theme.count_words("4 lanes · 4 estágios · sempre em ordem") == 7
    assert theme.count_words("Instruções independentes: 3,73 · Cadeia de dependências: 0,99") == 7
    assert theme.min_caption_seconds(3) == 2.0
    assert theme.min_caption_seconds(10) == pytest.approx(10 / 3)


def test_type_scale_respects_minimum():
    assert all(px >= theme.MIN_TEXT_PX for _, px, _ in theme.TYPE_SCALE.values())
