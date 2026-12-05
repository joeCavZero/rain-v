"""Leitura dos roteiros (``docs/videos/episodes/NN-*.md``): cenas e textos.

Os tempos planejados e o texto exato vêm do roteiro aprovado, nunca de
uma cópia: ``check_durations``, a linha do tempo das cenas e os testes de
``CAPTIONS`` usam este módulo.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
EPISODES_DIR = REPO / "docs" / "videos" / "episodes"

_SCENE = re.compile(r"^### Cena (\d+) — (.*?) \((\d\d):(\d\d)–(\d\d):(\d\d), (\d+) s\)", re.M)


@dataclass(frozen=True)
class ScenePlan:
    number: int
    title: str
    start: float
    end: float

    @property
    def duration(self) -> float:
        return self.end - self.start


# documentos que acompanham o roteiro (não são o roteiro): especificação visual, narração
COMPANION_SUFFIXES = ("-visual", "-narration")


def storyboard_path(episode: str) -> Path:
    matches = sorted(EPISODES_DIR.glob(f"{int(episode):02d}-*.md"))
    matches = [m for m in matches if not m.stem.endswith(COMPANION_SUFFIXES)]
    if len(matches) != 1:
        raise FileNotFoundError(f"roteiro do EP{int(episode):02d} não encontrado em {EPISODES_DIR}")
    return matches[0]


def scene_plan(episode: str, path: Path | None = None) -> list[ScenePlan]:
    text = (path or storyboard_path(episode)).read_text(encoding="utf-8")
    plans = []
    for m in _SCENE.finditer(text):
        n, title = int(m.group(1)), m.group(2)
        start = int(m.group(3)) * 60 + int(m.group(4))
        end = int(m.group(5)) * 60 + int(m.group(6))
        if end - start != int(m.group(7)):
            raise ValueError(f"Cena {n}: intervalo {start}–{end} não bate com {m.group(7)} s")
        plans.append(ScenePlan(n, title, float(start), float(end)))
    if not plans:
        raise ValueError("nenhuma cena encontrada no roteiro")
    return plans


def quoted_texts(episode: str) -> set[str]:
    """Todo texto entre aspas retas no roteiro (Texto na tela, rótulos)."""
    text = storyboard_path(episode).read_text(encoding="utf-8")
    return set(re.findall(r'"([^"\n]+)"', text))
