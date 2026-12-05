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

from rainv.audio import blocks
from rainv.audio.lexicon import Lexicon, LexiconError, build as build_lexicon
from rainv.audio.providers import REGISTRY as ENGINES, VoiceSpec
from rainv.production.manifest import REPO, VIDEOS
from rainv.utils.storyboard import ScenePlan

DOC_START = "<!-- narration-table:start -->"
DOC_END = "<!-- narration-table:end -->"


class NarrationError(RuntimeError):
    pass


@dataclass
class Voice:
    """``[voice]`` do audio.toml.

    Piper (padrão histórico): ``model`` é a voz; ``length_scale``,
    ``noise_scale``, ``noise_w`` e ``sentence_silence`` são os ajustes.
    Outros motores (``rainv.audio.providers``): ``voice`` é a voz, ``model`` o
    modelo do motor (opcional), ``speed`` a velocidade (1,0 = natural),
    ``style`` a direção de voz (só motores com suporte) e ``options`` os
    ajustes específicos.
    """

    engine: str
    model: str = ""
    length_scale: float = 1.0
    noise_scale: float = 0.5
    noise_w: float = 0.333
    sentence_silence: float = 0.2
    voice: str = ""
    speed: float = 1.0
    style: str = ""
    options: dict = field(default_factory=dict)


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
    block: str | None = None  # falas com o mesmo bloco são sintetizadas juntas (ver rainv.audio.blocks)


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
    lexicon: Lexicon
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
        """Texto enviado ao TTS: léxico da série + do episódio (termo inteiro, mais longos antes)."""
        return self.lexicon.apply(line.text, self.voice.engine)

    def block_lines(self, line: Line) -> list[Line]:
        """As falas sintetizadas junto com ``line`` (ela mesma, se não tiver bloco)."""
        if not line.block:
            return [line]
        return [ln for ln in self.lines if ln.block == line.block]

    def settings(self, line: Line) -> dict:
        v = self.voice
        if v.engine == "piper":  # formato histórico: mantém as impressões digitais das falas já aprovadas
            st = {"engine": v.engine, "model": v.model, "length_scale": line.pace or v.length_scale,
                  "noise_scale": v.noise_scale, "noise_w": v.noise_w, "sentence_silence": v.sentence_silence,
                  "spoken": self.spoken(line)}
        else:
            st = {"engine": v.engine, "model": v.model, "voice": v.voice, "speed": line.pace or v.speed,
                  "style": v.style, "options": dict(sorted(v.options.items())), "spoken": self.spoken(line)}
        if line.block:
            st["block"] = line.block
            st["block_spoken"] = blocks.join([self.spoken(ln) for ln in self.block_lines(line)])
        return st

    def spec(self, line: Line) -> VoiceSpec:
        """Pedido ao motor para esta fala (ou para o bloco dela)."""
        v = self.voice
        if v.engine == "piper":
            return VoiceSpec("piper", v.model, options={"length_scale": line.pace or v.length_scale,
                                                        "noise_scale": v.noise_scale, "noise_w": v.noise_w,
                                                        "sentence_silence": v.sentence_silence})
        return VoiceSpec(v.engine, v.voice, model=v.model, language=self.language, speed=line.pace or v.speed,
                         style=v.style, options=dict(v.options))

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
    try:
        lex = build_lexicon(doc.get("lexicon", {}), doc["voice"]["engine"])
    except LexiconError as err:
        raise NarrationError(str(err)) from err
    return Script(path=path, episode=n["episode"], language=n.get("language", "pt-BR"), doc=n["doc"],
                  min_gap=float(n.get("min_gap", 0.3)), voice=Voice(**doc["voice"]),
                  lexicon=lex, lines=[Line(**ln) for ln in doc["lines"]],
                  music=Music(**doc.get("music", {})), mix=Mix(**doc.get("mix", {})))


def validate(doc: dict) -> list[str]:
    errs = []
    for sec in ("narration", "voice", "lines"):
        if sec not in doc:
            errs.append(f"seção [{sec}] ausente")
    if errs:
        return errs
    engine = doc["voice"].get("engine")
    if engine not in ENGINES:
        errs.append(f"motor de voz '{engine}' não suportado (use {', '.join(ENGINES)})")
    elif engine == "piper" and not doc["voice"].get("model"):
        errs.append("[voice]: Piper exige 'model' (a voz, ex.: pt_BR-cadu-medium)")
    elif engine != "piper" and not doc["voice"].get("voice"):
        errs.append(f"[voice]: {engine} exige 'voice'")
    known_voice = set(Voice.__dataclass_fields__)
    errs += [f"[voice]: campo desconhecido '{k}'" for k in doc["voice"] if k not in known_voice]
    known_line = set(Line.__dataclass_fields__)
    ids, prev, blocks_seen = set(), -1.0, {}
    for i, ln in enumerate(doc["lines"]):
        tag = ln.get("id", f"#{i + 1}")
        for req in ("id", "scene", "start", "end_by", "text"):
            if req not in ln:
                errs.append(f"fala {tag}: campo '{req}' ausente")
        errs += [f"fala {tag}: campo desconhecido '{k}'" for k in ln if k not in known_line]
        if tag in ids:
            errs.append(f"fala {tag}: id repetido")
        ids.add(tag)
        if ln.get("block") and blocks_seen.get(ln["block"], i - 1) != i - 1:
            errs.append(f"fala {tag}: bloco '{ln['block']}' não é contínuo (falas de um bloco ficam em sequência)")
        if ln.get("block"):
            first = next(x for x in doc["lines"] if x.get("block") == ln["block"])
            if ln.get("pace") != first.get("pace"):
                errs.append(f"fala {tag}: 'pace' diferente das outras falas do bloco '{ln['block']}'")
            blocks_seen[ln["block"]] = i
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


def generate(script: Script, only: list[str] | None = None, force: bool = False, log=print,
             provider=None, refresh: bool | None = None) -> dict:
    """Gera as falas necessárias e atualiza ``takes.json``. Devolve o registro.

    Toda síntese passa por :func:`rainv.audio.cache.render`: um pedido igual a
    um já feito (texto, voz, motor, ajustes) reaproveita o áudio sem nova
    chamada. ``refresh`` (padrão: verdadeiro quando há ``only``/``force``)
    ignora o cache e grava uma nova tomada. Uma fala com ``block`` regera o
    bloco inteiro e corta cada fala nas pausas (:mod:`rainv.audio.blocks`).
    """
    from rainv.audio import cache, providers, tts

    takes = load_takes(script)
    if only:
        todo = [script.get(i) for i in only]
    elif force:
        todo = list(script.lines)
    else:
        todo = stale(script, takes)
    refresh = bool(only or force) if refresh is None else refresh
    provider = provider or providers.get(script.voice.engine)
    units: list[list[Line]] = []
    for ln in todo:
        unit = script.block_lines(ln)
        if unit not in units:
            units.append(unit)
    for unit in units:
        spec = script.spec(unit[0])
        if len(unit) == 1 and not unit[0].block:
            ln = unit[0]
            text = script.spoken(ln)
            r = cache.render(provider, spec, text, out=script.wav(ln), refresh=refresh)
            pieces = [(ln, r.duration)]
        else:
            text = blocks.join([script.spoken(x) for x in unit])
            r = cache.render(provider, spec, text, refresh=refresh)
            x, sr = tts.read_wav(r.path)
            texts = [script.spoken(x_) for x_ in unit]
            # duração de cada fala sozinha (cacheada): estimativa das fronteiras do corte
            expected = [cache.render(provider, script.spec(x_), t).duration for x_, t in zip(unit, texts)]
            pieces = []
            try:
                segs = blocks.split(x, sr, texts, expected)
            except blocks.BlockError as err:
                raise NarrationError(f"bloco '{unit[0].block}': {err}") from err
            for ln, seg in zip(unit, segs):
                pcm = tts.trim(cache.to_int16(seg), sr)
                cache.write_wav(script.wav(ln), pcm.astype(float) / 32768, sr)
                pieces.append((ln, len(pcm) / sr))
        for ln, dur in pieces:
            takes["lines"][ln.id] = {"fingerprint": script.fingerprint(ln), "text": ln.text, **script.settings(ln),
                                     "file": script.wav(ln).name, "sha256": tts.file_sha256(script.wav(ln)),
                                     "duration": round(dur, 4), "sample_rate": r.sample_rate,
                                     "origin": r.origin, "cache_key": cache.cache_key(provider, spec, text),
                                     "cache_hit": r.cache_hit,
                                     "generated": datetime.now(timezone.utc).isoformat(timespec="seconds")}
            log(f"  {ln.id}: {dur:5.2f} s  «{ln.text}»{' (cache)' if r.cache_hit else ''}")
    takes.update(_takes_header(script, provider))
    for gone in set(takes["lines"]) - {ln.id for ln in script.lines}:
        del takes["lines"][gone]
    save_takes(script, takes)
    return takes


def _takes_header(script: Script, provider) -> dict:
    from rainv.audio import tts

    v = script.voice
    if v.engine == "piper":
        onnx, _ = tts.model_files(v.model)
        return {"episode": script.episode, "engine": "piper", "piper_tts": tts.piper_version(), "model": v.model,
                "model_sha256": tts.file_sha256(onnx) if onnx.is_file() else None,
                "note": "Piper não é determinístico: estes WAVs são as falas preservadas; regerar muda os bytes."}
    return {"episode": script.episode, "engine": v.engine, "engine_version": provider.version(), "model": v.model,
            "voice": v.voice, "kind": provider.kind, "license_note": provider.license_note,
            "note": "Falas preservadas: regerar (outra tomada) muda os bytes; o cache evita chamadas repetidas."}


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
            "voice": asdict(script.voice), "lexicon": script.lexicon.as_dict(script.voice.engine)}
