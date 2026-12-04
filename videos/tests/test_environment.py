"""Ambiente: Manim Community, FFmpeg, fontes. Nenhum render é feito."""

import shutil
import subprocess
import tomllib
from importlib import metadata

import pytest


def test_manim_community_pinned_and_installed(videos_dir):
    pyproject = tomllib.loads((videos_dir / "pyproject.toml").read_text())
    deps = pyproject["project"]["dependencies"]
    pins = [d for d in deps if d.startswith("manim")]
    assert pins == ["manim==0.22.1"], "Manim deve ter versão exata"
    import manim

    assert manim.__version__ == "0.22.1"
    # pacote da Community (distribuição "manim"), não ManimGL/manimlib
    assert metadata.version("manim") == "0.22.1"
    with pytest.raises(metadata.PackageNotFoundError):
        metadata.version("manimgl")


def test_all_dependencies_pinned(videos_dir):
    pyproject = tomllib.loads((videos_dir / "pyproject.toml").read_text())
    deps = pyproject["project"]["dependencies"] + pyproject["project"]["optional-dependencies"]["dev"]
    assert all("==" in d for d in deps), deps


@pytest.mark.parametrize("tool", ["ffmpeg", "ffprobe"])
def test_ffmpeg_available(tool):
    path = shutil.which(tool)
    assert path, f"{tool} não encontrado no PATH"
    out = subprocess.run([path, "-version"], capture_output=True, text=True, check=True).stdout
    assert out.startswith(f"{tool} version")


def test_pyav_can_encode_h264():
    import av

    assert "libx264" in av.codecs_available or "h264" in av.codecs_available


def test_sans_font_is_official():
    from rainv.fonts import resolve_fonts

    sans = resolve_fonts()["sans"]
    assert sans.used == "Inter" and not sans.is_fallback


def test_mono_font_resolvable():
    from rainv.fonts import resolve_fonts

    assert resolve_fonts()["mono"].used in {"JetBrains Mono", "DejaVu Sans Mono"}


def test_mono_font_official():
    from rainv.fonts import resolve_fonts

    mono = resolve_fonts()["mono"]
    if mono.is_fallback:
        pytest.skip("PENDENTE: JetBrains Mono não instalada; usando fallback documentado "
                    f"'{mono.used}'. Render final exige a oficial (videos/README.md, Fontes).")
