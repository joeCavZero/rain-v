from pathlib import Path

import pytest

VIDEOS = Path(__file__).resolve().parents[1]
REPO = VIDEOS.parent


@pytest.fixture(scope="session")
def videos_dir() -> Path:
    return VIDEOS


@pytest.fixture(scope="session")
def repo_dir() -> Path:
    return REPO
