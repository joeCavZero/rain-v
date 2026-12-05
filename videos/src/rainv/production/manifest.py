"""Manifesto da série (``videos/episodes.toml``): leitura, validação e caminhos.

Não importa o Manim (``produce.py list``/``status`` funcionam sem ele).
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

VIDEOS = Path(__file__).resolve().parents[3]
REPO = VIDEOS.parent
MANIFEST = VIDEOS / "episodes.toml"
RENDERS = VIDEOS / "renders"
MEDIA = VIDEOS / "media"

STATUS = ("planejado", "implementado")
G3_STATES = ("pendente", "aprovado")
G4_STATES = ("pendente", "aprovado", "reprovado")


@dataclass(frozen=True)
class Preset:
    name: str
    width: int
    height: int
    fps: int
    folder: str

    @property
    def resolution(self) -> str:
        return f"{self.width}x{self.height}"


PRESETS = {
    "preview": Preset("preview", 854, 480, 30, "previews"),
    "final": Preset("final", 1920, 1080, 30, "final"),
}


class ManifestError(ValueError):
    pass


@dataclass
class Episode:
    number: str  # "01"
    title: str
    storyboard: str
    status: str
    g3: str
    g4: str
    duration_s: float
    visual_spec: str | None = None
    module: str | None = None
    scene_class: str | None = None
    g3_audit: str | None = None
    g4_audit: str | None = None
    data: list[str] = field(default_factory=list)
    audio: str | None = None  # audio/epNN/audio.toml (narração, trilha, mixagem)

    @property
    def label(self) -> str:
        return f"EP{self.number}"

    @property
    def storyboard_path(self) -> Path:
        return REPO / self.storyboard

    def renderable(self) -> tuple[bool, str]:
        """(pode renderizar?, motivo em português)."""
        if self.status != "implementado":
            return False, f"{self.label} não implementado (status: {self.status})"
        if self.g3 != "aprovado":
            return False, f"{self.label} sem aprovação G3 (g3: {self.g3})"
        if not self.module or not self.scene_class:
            return False, f"{self.label} sem module/scene_class no manifesto"
        return True, "implementado e com G3 aprovado"

    def output(self, preset: Preset, suffix: str = ".mp4") -> Path:
        """``renders/previews/rainv_ep01_preview.mp4`` etc."""
        return RENDERS / preset.folder / f"rainv_ep{self.number}_{preset.name}{suffix}"

    def module_file(self) -> Path:
        if not self.module:
            raise ManifestError(f"{self.label} sem module")
        return VIDEOS / "src" / Path(*self.module.split(".")).with_suffix(".py")

    @property
    def audio_path(self) -> Path | None:
        return REPO / self.audio if self.audio else None

    def silent_output(self, preset: Preset) -> Path:
        """Vídeo do Manim, ainda sem áudio (intermediário; ``media/`` é ignorada pelo Git)."""
        return MEDIA / "silent" / f"rainv_ep{self.number}_{preset.name}.mp4"

    def mix_output(self, suffix: str = ".wav") -> Path:
        """Mixagem final (independe da resolução): ``renders/audio/rainv_epNN_mix.wav``."""
        return RENDERS / "audio" / f"rainv_ep{self.number}_mix{suffix}"

    def timing_file(self, preset: Preset) -> Path:
        """JSON de tempos gravado pela ``Timeline`` durante o render."""
        return MEDIA / "timing" / f"ep{self.number}_{preset.width}x{preset.height}.json"


@dataclass
class Manifest:
    series: dict
    episodes: dict[str, Episode]
    path: Path

    def get(self, number: str | int) -> Episode:
        key = normalize_number(number)
        if key not in self.episodes:
            raise ManifestError(f"episódio {key} não existe no manifesto ({', '.join(self.episodes)})")
        return self.episodes[key]


def normalize_number(number: str | int) -> str:
    s = str(number).strip().upper().removeprefix("EP")
    if not s.isdigit():
        raise ManifestError(f"número de episódio inválido: {number!r}")
    return f"{int(s):02d}"


_REQUIRED = ("title", "storyboard", "status", "g3", "g4", "duration_s")


def parse(doc: dict, path: Path = MANIFEST) -> Manifest:
    errors = validate(doc)
    if errors:
        raise ManifestError("manifesto inválido:\n  " + "\n  ".join(errors))
    episodes = {}
    for key, body in sorted(doc["episodes"].items()):
        episodes[key] = Episode(number=key, **body)
    return Manifest(doc.get("series", {}), episodes, path)


def load(path: Path = MANIFEST) -> Manifest:
    with open(path, "rb") as fh:
        return parse(tomllib.load(fh), path)


def storyboard_title(path: Path) -> str | None:
    """Título do H1 ``# EP NN — <título>``."""
    m = re.search(r"^# EP \d+ — (.+)$", path.read_text(encoding="utf-8"), re.M)
    return m.group(1).strip() if m else None


def validate(doc: dict, check_files: bool = True) -> list[str]:
    errors: list[str] = []
    eps = doc.get("episodes")
    if not isinstance(eps, dict) or not eps:
        return ["seção [episodes] ausente ou vazia"]
    allowed = set(Episode.__dataclass_fields__) - {"number"}
    for key, body in eps.items():
        where = f"episodes.{key}"
        if not re.fullmatch(r"\d\d", key):
            errors.append(f"{where}: chave deve ter 2 dígitos")
        if not isinstance(body, dict):
            errors.append(f"{where}: deve ser tabela")
            continue
        for f in _REQUIRED:
            if f not in body:
                errors.append(f"{where}: campo obrigatório '{f}' ausente")
        for f in body:
            if f not in allowed:
                errors.append(f"{where}: campo desconhecido '{f}'")
        if body.get("status") not in STATUS:
            errors.append(f"{where}: status deve ser um de {STATUS}")
        if body.get("g3") not in G3_STATES:
            errors.append(f"{where}: g3 deve ser um de {G3_STATES}")
        if body.get("g4") not in G4_STATES:
            errors.append(f"{where}: g4 deve ser um de {G4_STATES}")
        if body.get("status") == "implementado" and not (body.get("module") and body.get("scene_class")):
            errors.append(f"{where}: implementado exige module e scene_class")
        if body.get("status") == "planejado" and (body.get("module") or body.get("scene_class")):
            errors.append(f"{where}: planejado não pode apontar module/scene_class")
        if check_files and isinstance(body.get("storyboard"), str):
            sb = REPO / body["storyboard"]
            if not sb.is_file():
                errors.append(f"{where}: roteiro {body['storyboard']} não existe")
            else:
                title = storyboard_title(sb)
                if title != body.get("title"):
                    errors.append(f"{where}: título difere do roteiro ({title!r})")
            for f in ("visual_spec", "g3_audit", "audio"):
                if body.get(f) and not (REPO / body[f]).is_file():
                    errors.append(f"{where}: {f} {body[f]} não existe")
            for d in body.get("data", []):
                if not (REPO / d).is_file():
                    errors.append(f"{where}: dado {d} não existe")
            if body.get("module"):
                mod_file = VIDEOS / "src" / Path(*body["module"].split(".")).with_suffix(".py")
                if not mod_file.is_file():
                    errors.append(f"{where}: módulo {body['module']} não encontrado em src/")
    return errors
