"""Narração de um episódio: ``audio/epNN/audio.toml`` → falas WAV sincronizadas.

O arquivo TOML é a fonte (texto narrado, início de cada fala, evento visual
que ela acompanha, limite ``end_by``, voz, léxico de pronúncia). As falas
geradas ficam em ``audio/epNN/voice/<id>.wav`` e são registradas em
``voice/takes.json`` (texto falado, parâmetros, hash, duração). Uma fala só é
regerada quando o texto ou os parâmetros mudam (ou com ``force``/``only``).

Regras de encaixe verificadas (:func:`fit_problems`):

* a fala começa dentro da sua cena e termina até ``end_by`` e até o fim da cena;
* entre duas falas há pelo menos ``min_gap`` s (respiração);
* ``start`` nunca antecede o evento ancorado (o autor escolhe ``start`` ≥ evento).
"""

from __future__ import annotations

import hashlib
import json
import re
import tomllib
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from rainv.production.manifest import REPO, VIDEOS
from rainv.utils.storyboard import ScenePlan

DOC_START = "<!-- narration-table:start -->"
DOC_END = "<!-- narration-table:end -->"


class NarrationError(RuntimeError):
    pass


@dataclass
class Voice:
    engine: str
    model: str
    length_scale: float = 1.0
    noise_scale: float = 0.5
    noise_w: float = 0.333
    sentence_silence: float = 0.2


@dataclass
class Line:
    id: str
    scene: int
    start: float
    end_by: float
    text: str
    anchor: str = ""
    visible: str = ""
    pace: float | None = None


@dataclass
class Music:
    track: str | None = None
    file: str | None = None
    title: str | None = None
    author: str | None = None
    source: str | None = None
    license: str | None = None
    url: str | None = None
    attribution: str | None = None


@dataclass
class Mix:
    speech_lufs: float = -16.0
    music_open_db: float = -8.0
    music_body_db: float = -13.0
    music_duck_db: float = -19.0
    music_open_duck_db: float = -14.0
    duck_attack: float = 0.3
    duck_hold: float = 1.5
    duck_release: float = 0.7
    fade_in: float = 1.0
    fade_out: float = 2.0
    true_peak_max: float = -1.5
    final_lufs: float = -16.0


@dataclass
class Script:
    path: Path
    episode: str
    language: str
    doc: str
    min_gap: float
    voice: Voice
    lexicon: dict[str, str]
    lines: list[Line]
    music: Music = field(default_factory=Music)
    mix: Mix = field(default_factory=Mix)

    @property
    def voice_dir(self) -> Path:
        return self.path.parent / "voice"

    @property
    def takes_path(self) -> Path:
        return self.voice_dir / "takes.json"

    @property
    def doc_path(self) -> Path:
        return REPO / self.doc

    def wav(self, line: Line) -> Path:
        return self.voice_dir / f"{line.id}.wav"

    def get(self, line_id: str) -> Line:
        for ln in self.lines:
            if ln.id == line_id:
                return ln
        raise NarrationError(f"fala '{line_id}' não existe ({', '.join(x.id for x in self.lines)})")

    def spoken(self, line: Line) -> str:
        """Texto enviado ao TTS: léxico aplicado (palavra inteira, chaves mais longas antes)."""
        out = line.text
        for key in sorted(self.lexicon, key=len, reverse=True):
            out = re.sub(rf"(?<![\w-]){re.escape(key)}(?![\w-])", self.lexicon[key], out)
        return out

    def settings(self, line: Line) -> dict:
        v = self.voice
        return {"engine": v.engine, "model": v.model, "length_scale": line.pace or v.length_scale,
                "noise_scale": v.noise_scale, "noise_w": v.noise_w, "sentence_silence": v.sentence_silence,
                "spoken": self.spoken(line)}

    def fingerprint(self, line: Line) -> str:
        return hashlib.sha256(json.dumps(self.settings(line), sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# ---------------------------------------------------------------------- leitura
def script_path(episode: str) -> Path:
    return VIDEOS / "audio" / f"ep{episode}" / "audio.toml"


def load(path: Path) -> Script:
    path = Path(path)
    if not path.is_file():
        raise NarrationError(f"arquivo de áudio não encontrado: {path}")
    doc = tomllib.loads(path.read_text(encoding="utf-8"))
    errs = validate(doc)
    if errs:
        raise NarrationError(f"{path.relative_to(VIDEOS) if path.is_relative_to(VIDEOS) else path}:\n  - "
                             + "\n  - ".join(errs))
    n = doc["narration"]
    return Script(path=path, episode=n["episode"], language=n.get("language", "pt-BR"), doc=n["doc"],
                  min_gap=float(n.get("min_gap", 0.3)), voice=Voice(**doc["voice"]),
                  lexicon=dict(doc.get("lexicon", {})), lines=[Line(**ln) for ln in doc["lines"]],
                  music=Music(**doc.get("music", {})), mix=Mix(**doc.get("mix", {})))


def validate(doc: dict) -> list[str]:
    errs = []
    for sec in ("narration", "voice", "lines"):
        if sec not in doc:
            errs.append(f"seção [{sec}] ausente")
    if errs:
        return errs
    if doc["voice"].get("engine") != "piper":
        errs.append(f"motor de voz '{doc['voice'].get('engine')}' não suportado (use 'piper')")
    known_voice = set(Voice.__dataclass_fields__)
    errs += [f"[voice]: campo desconhecido '{k}'" for k in doc["voice"] if k not in known_voice]
    known_line = set(Line.__dataclass_fields__)
    ids, prev = set(), -1.0
    for i, ln in enumerate(doc["lines"]):
        tag = ln.get("id", f"#{i + 1}")
        for req in ("id", "scene", "start", "end_by", "text"):
            if req not in ln:
                errs.append(f"fala {tag}: campo '{req}' ausente")
        errs += [f"fala {tag}: campo desconhecido '{k}'" for k in ln if k not in known_line]
        if tag in ids:
            errs.append(f"fala {tag}: id repetido")
        ids.add(tag)
        if "start" in ln and "end_by" in ln:
            if ln["start"] >= ln["end_by"]:
                errs.append(f"fala {tag}: start {ln['start']} ≥ end_by {ln['end_by']}")
            if ln["start"] < prev:
                errs.append(f"fala {tag}: falas fora de ordem (start {ln['start']} < {prev})")
            prev = ln["start"]
    music = doc.get("music", {})
    known_music = set(Music.__dataclass_fields__)
    errs += [f"[music]: campo desconhecido '{k}'" for k in music if k not in known_music]
    if music.get("file"):
        missing = [k for k in ("title", "author", "source", "license", "url", "attribution") if not music.get(k)]
        if missing:
            errs.append(f"[music]: faixa externa sem {', '.join(missing)} (licença precisa ser verificável)")
    known_mix = set(Mix.__dataclass_fields__)
    errs += [f"[mix]: campo desconhecido '{k}'" for k in doc.get("mix", {}) if k not in known_mix]
    return errs


# ---------------------------------------------------------------------- takes
def load_takes(script: Script) -> dict:
    if script.takes_path.is_file():
        return json.loads(script.takes_path.read_text(encoding="utf-8"))
    return {"lines": {}}


def save_takes(script: Script, takes: dict) -> None:
    script.voice_dir.mkdir(parents=True, exist_ok=True)
    script.takes_path.write_text(json.dumps(takes, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def stale(script: Script, takes: dict) -> list[Line]:
    """Falas sem WAV, com WAV diferente do registrado ou com texto/parâmetros alterados."""
    from rainv.audio.tts import file_sha256

    out = []
    for ln in script.lines:
        rec = takes["lines"].get(ln.id)
        wav = script.wav(ln)
        if (rec is None or not wav.is_file() or rec.get("fingerprint") != script.fingerprint(ln)
                or rec.get("sha256") != file_sha256(wav)):
            out.append(ln)
    return out


def generate(script: Script, only: list[str] | None = None, force: bool = False, log=print) -> dict:
    """Gera as falas necessárias e atualiza ``takes.json``. Devolve o registro."""
    from rainv.audio import tts

    takes = load_takes(script)
    if only:
        todo = [script.get(i) for i in only]
    elif force:
        todo = list(script.lines)
    else:
        todo = stale(script, takes)
    onnx, cfg = tts.model_files(script.voice.model)
    model_sha = tts.file_sha256(onnx) if onnx.is_file() else None
    for ln in todo:
        st = script.settings(ln)
        dur, sr = tts.synthesize(script.voice.model, st["spoken"], script.wav(ln), length_scale=st["length_scale"],
                                 noise_scale=st["noise_scale"], noise_w=st["noise_w"],
                                 sentence_silence=st["sentence_silence"])
        takes["lines"][ln.id] = {"fingerprint": script.fingerprint(ln), "text": ln.text, **st,
                                 "file": script.wav(ln).name, "sha256": tts.file_sha256(script.wav(ln)),
                                 "duration": round(dur, 4), "sample_rate": sr,
                                 "generated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        log(f"  {ln.id}: {dur:5.2f} s  «{ln.text}»")
    takes.update({"episode": script.episode, "engine": "piper", "piper_tts": tts.piper_version(),
                  "model": script.voice.model, "model_sha256": model_sha,
                  "note": "Piper não é determinístico: estes WAVs são as falas preservadas; regerar muda os bytes."})
    for gone in set(takes["lines"]) - {ln.id for ln in script.lines}:
        del takes["lines"][gone]
    save_takes(script, takes)
    return takes


def durations(script: Script, takes: dict) -> dict[str, float]:
    return {i: rec["duration"] for i, rec in takes["lines"].items()}


# ---------------------------------------------------------------------- encaixe
def fit_problems(script: Script, durs: dict[str, float], plan: list[ScenePlan]) -> list[str]:
    scenes = {p.number: p for p in plan}
    probs = []
    lines = script.lines
    for i, ln in enumerate(lines):
        if ln.id not in durs:
            probs.append(f"{ln.id}: sem áudio gerado")
            continue
        sc = scenes.get(ln.scene)
        if sc is None:
            probs.append(f"{ln.id}: cena {ln.scene} não existe no roteiro")
            continue
        end = ln.start + durs[ln.id]
        if ln.start < sc.start:
            probs.append(f"{ln.id}: começa em {ln.start:.2f} s, antes da cena {ln.scene} ({sc.start:.2f} s)")
        if end > ln.end_by + 1e-9:
            probs.append(f"{ln.id}: termina em {end:.2f} s, depois do limite {ln.end_by:.2f} s "
                         f"(excede {end - ln.end_by:.2f} s) — simplifique o texto")
        if end > sc.end:
            probs.append(f"{ln.id}: invade a cena {ln.scene + 1} (termina em {end:.2f} s; cena acaba em {sc.end:.2f} s)")
        if i + 1 < len(lines) and lines[i + 1].id in durs:
            gap = lines[i + 1].start - end
            if gap < script.min_gap - 1e-9:
                probs.append(f"{ln.id}→{lines[i + 1].id}: intervalo de {gap:.2f} s (< {script.min_gap:.2f} s)")
    return probs


def timeline(script: Script, durs: dict[str, float]) -> list[dict]:
    rows = []
    for i, ln in enumerate(script.lines):
        d = durs.get(ln.id)
        end = ln.start + d if d is not None else None
        nxt = script.lines[i + 1].start if i + 1 < len(script.lines) else None
        rows.append({"id": ln.id, "scene": ln.scene, "start": ln.start, "end": end, "duration": d,
                     "end_by": ln.end_by, "slack": (ln.end_by - end) if end is not None else None,
                     "gap_after": (nxt - end) if (end is not None and nxt is not None) else None})
    return rows


# ---------------------------------------------------------------------- documento
def estimate(text: str) -> float:
    """Estimativa grosseira de fala calma em pt-BR: ~14 caracteres/s + 0,25 s por pausa."""
    return len(text) / 14.0 + 0.25 * len(re.findall(r"[.:;,]\s", text))


def _fmt(t: float | None, nd: int = 2) -> str:
    return "—" if t is None else f"{t:.{nd}f}".replace(".", ",")


def markdown_table(script: Script, durs: dict[str, float]) -> str:
    head = ("| Fala | Cena | Início (s) | Fim (s) | Texto visível | Texto narrado | Estimada (s) | Real (s) | "
            "Pausa depois (s) | Sincronização |\n"
            "| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |\n")
    rows = []
    for r, ln in zip(timeline(script, durs), script.lines):
        sync = f"ancorada em {ln.anchor}; termina até {_fmt(ln.end_by)} s"
        if r["slack"] is not None:
            sync += f" (folga {_fmt(r['slack'])} s)"
        rows.append(f"| {ln.id} | {ln.scene} | {_fmt(ln.start)} | {_fmt(r['end'])} | {ln.visible} | {ln.text} | "
                    f"{_fmt(estimate(ln.text), 1)} | {_fmt(r['duration'])} | {_fmt(r['gap_after'])} | {sync} |")
    return head + "\n".join(rows) + "\n"


def update_doc(script: Script, durs: dict[str, float]) -> bool:
    """Reescreve a tabela entre os marcadores do documento. Devolve True se mudou."""
    path = script.doc_path
    text = path.read_text(encoding="utf-8")
    if DOC_START not in text or DOC_END not in text:
        raise NarrationError(f"{path}: marcadores {DOC_START} / {DOC_END} ausentes")
    a = text.index(DOC_START) + len(DOC_START)
    b = text.index(DOC_END)
    new = text[:a] + "\n" + markdown_table(script, durs) + text[b:]
    if new != text:
        path.write_text(new, encoding="utf-8")
        return True
    return False


def summary(script: Script, takes: dict) -> dict:
    durs = durations(script, takes)
    return {"lines": len(script.lines), "speech_seconds": round(sum(durs.values()), 3),
            "voice": asdict(script.voice), "lexicon": script.lexicon}
