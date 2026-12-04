"""Integridade de manim.cfg (carregado pelo próprio Manim, sem render)."""

import configparser

import pytest

from rainv import theme


def test_cfg_parses(videos_dir):
    cp = configparser.ConfigParser()
    assert cp.read(videos_dir / "manim.cfg")
    assert "CLI" in cp


def test_cfg_values_through_manim(videos_dir):
    from manim._config.utils import ManimConfig, make_config_parser

    cfg = ManimConfig().digest_parser(make_config_parser())
    cfg.digest_file(videos_dir / "manim.cfg")
    assert (cfg.pixel_width, cfg.pixel_height) == (1920, 1080)
    assert cfg.pixel_width * 9 == cfg.pixel_height * 16  # 16:9
    assert cfg.frame_rate == theme.FPS == 30
    assert cfg.frame_height == pytest.approx(theme.FRAME_HEIGHT_UNITS)
    assert cfg.frame_width == pytest.approx(theme.FRAME_WIDTH_UNITS)
    assert str(cfg.background_color).upper() == theme.BG.upper()
    assert cfg.media_dir.endswith("media")


def test_quality_presets_documented():
    """-qh força 60 fps: o README manda usar `-qh --fps 30` ou nenhum -q."""
    from manim.constants import QUALITIES

    assert QUALITIES["high_quality"]["frame_rate"] == 60
    assert QUALITIES["medium_quality"]["frame_rate"] == 30


def test_gitignore_rules(repo_dir):
    lines = (repo_dir / ".gitignore").read_text().splitlines()
    for rule in ["/target", "/ideas", "/librelane/runs", "*.mp4", "/videos/media/", "/videos/renders/"]:
        assert rule in lines, rule
