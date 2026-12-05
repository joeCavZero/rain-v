"""Léxico de pronúncia: grafia escrita → texto enviado ao TTS.

Duas camadas, nesta ordem de prioridade:

1. ``[lexicon]`` do ``audio/epNN/audio.toml`` (ajustes do episódio);
2. ``audio/lexicon.toml`` (léxico da SÉRIE: pronúncia oficial da marca e dos
   termos técnicos, igual em todos os episódios).

Cada termo (``[[term]]`` no arquivo da série) tem:

``written``
    grafia exata no roteiro (é a que aparece na tela; nunca muda).
``pronunciation``
    pronúncia desejada, em linguagem humana (ex.: "Rain Five").
``lang``
    idioma/variante da pronúncia desejada (``en``, ``pt-BR``, ``sigla``).
``ipa``
    opcional: transcrição de referência da pronúncia desejada.
``tts``
    representação por motor (``{ piper = "Rêin Fáiv", neural = "Rain Five" }``).
    Cada motor consulta as chaves de :data:`ENGINE_KEYS` em ordem (o Kokoro
    herda as do Piper; os de nuvem usam ``neural``). Sem entrada, o texto vai
    ao TTS como está (termo revisado, leitura nativa ok).
``prefer``
    opcional: tradução preferida no texto narrado (ex.: Fetch → "busca"); a
    verificação de pronúncia avisa quando o termo inglês aparece numa fala.
``asr``
    opcional: expressões regulares aplicadas à transcrição automática
    normalizada (minúsculas, sem acento, "5" → "five"); nenhuma casando, a
    amostra é sinalizada. Servem só para SINALIZAR suspeitas, nunca para aprovar.
``note``
    observações.
``exceptions``
    contextos em que a regra muda: ``[{ context = "<regex>", tts = {...} }]``;
    uma ocorrência dentro de um trecho que casa com ``context`` usa o ``tts``
    da exceção (ou a grafia original, se a exceção não tiver ``tts``).

A troca é sempre por TERMO INTEIRO: ``(?<![\\w-])termo(?![\\w-])``. ``lane``
não casa dentro de ``lanes`` nem de ``planejar``; ``RAIN-V`` não casa dentro de
``RAIN-V2``. Termos mais longos são aplicados antes.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from rainv.production.manifest import VIDEOS

SERIES_PATH = VIDEOS / "audio" / "lexicon.toml"
TERM_FIELDS = {"written", "pronunciation", "lang", "ipa", "tts", "prefer", "asr", "note", "exceptions",
               "status", "case_sensitive"}
STATUSES = {"nativa", "candidata", "aprovada"}


# Chaves de ``tts`` consultadas por motor, em ordem. Piper e Kokoro usam o mesmo
# fonemizador (eSpeak NG pt-br): as grafias fonéticas do Piper valem para o
# Kokoro. Motores de nuvem leem texto "normal": a chave comum é ``neural``
# (ex.: RAIN-V → "Rain Five"); uma chave com o nome do motor prevalece; sem
# nenhuma das duas vale a grafia do Piper (ortografia portuguesa: "lêins").
ENGINE_KEYS = {
    "piper": ("piper",),
    "kokoro": ("kokoro", "piper"),
    "openai": ("openai", "neural", "piper"),
    "elevenlabs": ("elevenlabs", "neural", "piper"),
    "google": ("google", "neural", "piper"),
    "azure": ("azure", "neural", "piper"),
}
TTS_KEYS = {k for keys in ENGINE_KEYS.values() for k in keys}


def engine_keys(engine: str) -> tuple[str, ...]:
    return ENGINE_KEYS.get(engine, (engine,))


class LexiconError(ValueError):
    pass


@dataclass
class TermException:
    context: str
    tts: dict[str, str] = field(default_factory=dict)
    note: str = ""


@dataclass
class Term:
    written: str
    pronunciation: str = ""
    lang: str = "pt-BR"
    ipa: str = ""
    tts: dict[str, str] = field(default_factory=dict)
    prefer: str = ""
    asr: list[str] = field(default_factory=list)
    note: str = ""
    exceptions: list[TermException] = field(default_factory=list)
    status: str = "nativa"
    case_sensitive: bool = True
    origin: str = "série"

    @property
    def pattern(self) -> re.Pattern:
        flags = 0 if self.case_sensitive else re.IGNORECASE
        return re.compile(rf"(?<![\w-]){re.escape(self.written)}(?![\w-])", flags)

    def for_engine(self, engine: str) -> str | None:
        for key in engine_keys(engine):
            if key in self.tts:
                return self.tts[key]
        return None


@dataclass
class Lexicon:
    terms: list[Term]

    def __post_init__(self):
        # mais longos primeiro: "lanes" antes de "lane", "RAIN-V" antes de "RAIN"
        self.terms = sorted(self.terms, key=lambda t: len(t.written), reverse=True)

    def get(self, written: str) -> Term | None:
        return next((t for t in self.terms if t.written == written), None)

    def apply(self, text: str, engine: str) -> str:
        """Texto para o TTS. Cada termo é trocado uma única vez (sem trocas em cascata)."""
        hits = self.matches(text)
        out, pos = [], 0
        for start, end, term in hits:
            rep = self.replacement(text, start, end, term, engine)
            out += [text[pos:start], rep]
            pos = end
        out.append(text[pos:])
        return "".join(out)

    def matches(self, text: str) -> list[tuple[int, int, Term]]:
        """Ocorrências sem sobreposição, termos mais longos com prioridade."""
        taken: list[tuple[int, int, Term]] = []
        for term in self.terms:
            for m in term.pattern.finditer(text):
                if all(m.end() <= a or m.start() >= b for a, b, _ in taken):
                    taken.append((m.start(), m.end(), term))
        return sorted(taken, key=lambda h: h[0])

    @staticmethod
    def replacement(text: str, start: int, end: int, term: Term, engine: str) -> str:
        for exc in term.exceptions:
            for m in re.finditer(exc.context, text):
                if m.start() <= start and end <= m.end():
                    return next((exc.tts[k] for k in engine_keys(engine) if k in exc.tts), text[start:end])
        rep = term.for_engine(engine)
        return text[start:end] if rep is None else rep

    def as_dict(self, engine: str) -> dict[str, str]:
        """Resumo ``grafia → texto ao TTS`` (só termos que mudam algo)."""
        return {t.written: t.for_engine(engine) for t in self.terms if t.for_engine(engine) is not None}


# ---------------------------------------------------------------------- leitura
def _term(raw: dict, origin: str, where: str) -> Term:
    unknown = set(raw) - TERM_FIELDS
    if unknown:
        raise LexiconError(f"{where}: campo desconhecido {sorted(unknown)}")
    if not raw.get("written"):
        raise LexiconError(f"{where}: 'written' ausente")
    for rx in raw.get("asr", []):
        try:
            re.compile(rx)
        except re.error as err:
            raise LexiconError(f"{where}: 'asr' com regex inválida ({err})") from err
    bad = set(raw.get("tts", {})) - TTS_KEYS
    if bad:
        raise LexiconError(f"{where}: motor(es) desconhecido(s) em 'tts': {sorted(bad)} (use {sorted(TTS_KEYS)})")
    excs = []
    for i, e in enumerate(raw.get("exceptions", [])):
        if "context" not in e:
            raise LexiconError(f"{where}: exceção #{i + 1} sem 'context'")
        try:
            re.compile(e["context"])
        except re.error as err:
            raise LexiconError(f"{where}: exceção #{i + 1}: regex inválida ({err})") from err
        excs.append(TermException(e["context"], dict(e.get("tts", {})), e.get("note", "")))
    status = raw.get("status", "candidata" if raw.get("tts") else "nativa")
    if status not in STATUSES:
        raise LexiconError(f"{where}: status '{status}' (use {', '.join(sorted(STATUSES))})")
    return Term(written=raw["written"], pronunciation=raw.get("pronunciation", ""), lang=raw.get("lang", "pt-BR"),
                ipa=raw.get("ipa", ""), tts=dict(raw.get("tts", {})), prefer=raw.get("prefer", ""),
                asr=list(raw.get("asr", [])), note=raw.get("note", ""), exceptions=excs,
                status=status, case_sensitive=raw.get("case_sensitive", True), origin=origin)


def load_series(path: Path = SERIES_PATH) -> list[Term]:
    if not path.is_file():
        raise LexiconError(f"léxico da série não encontrado: {path}")
    doc = tomllib.loads(path.read_text(encoding="utf-8"))
    terms = [_term(raw, "série", f"{path.name} termo #{i + 1}") for i, raw in enumerate(doc.get("term", []))]
    seen = set()
    for t in terms:
        if t.written in seen:
            raise LexiconError(f"{path.name}: termo repetido '{t.written}'")
        seen.add(t.written)
    return terms


def episode_terms(raw: dict, engine: str, where: str = "[lexicon]") -> list[Term]:
    """``[lexicon]`` do episódio: ``"grafia" = "texto"`` (atalho para o motor da voz) ou tabela completa."""
    out = []
    for written, val in raw.items():
        if isinstance(val, str):
            out.append(Term(written=written, tts={engine: val}, status="candidata", origin="episódio"))
        elif isinstance(val, dict):
            out.append(_term({"written": written, **val}, "episódio", f"{where} '{written}'"))
        else:
            raise LexiconError(f"{where} '{written}': use texto ou tabela")
    return out


def build(episode_raw: dict | None, engine: str, series_path: Path = SERIES_PATH) -> Lexicon:
    """Léxico efetivo de um episódio: termos do episódio substituem os da série com a mesma grafia."""
    ep = episode_terms(episode_raw or {}, engine)
    own = {t.written for t in ep}
    return Lexicon([t for t in load_series(series_path) if t.written not in own] + ep)


# ---------------------------------------------------------------------- termos técnicos
_TECH = re.compile(r"(?<![\w-])(?:[A-Z][A-Za-z0-9]*[A-Z0-9][A-Za-z0-9]*(?:-[A-Z0-9]+)?|[A-Za-z]+\d+[A-Za-z0-9]*"
                   r"|[a-z]+_[a-z_0-9]+)(?![\w-])")


def technical_tokens(text: str) -> list[str]:
    """Candidatos a termo técnico: siglas, nomes com dígitos (x5, RV32I, L0) e identificadores_com_sublinhado."""
    return [m.group(0) for m in _TECH.finditer(text)]
