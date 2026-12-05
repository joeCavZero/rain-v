"""Verificação de pronúncia: termos técnicos → léxico → amostras → relatório.

Procedimento (``produce.py pronunciation NN``), reutilizável em todos os episódios:

1. **localiza** os termos técnicos das falas: termos do léxico e candidatos
   (siglas, nomes com dígitos, identificadores) que o léxico ainda não cobre;
2. **aplica** o léxico (série + episódio) e registra, para cada amostra, o
   texto escrito e o texto enviado ao TTS, com os fonemas do eSpeak;
3. **gera amostras curtas**: o termo isolado, o termo numa frase-veículo
   ("Repita: …") e cada fala do episódio que o contém; variantes em teste
   (``--candidato "RAIN-V=Rêin Fáiv"``) entram lado a lado;
4. monta um **arquivo de demonstração** (todas as amostras, separadas por
   um bipe curto) para a escuta humana;
5. **transcreve** as amostras automaticamente quando há um Python com
   ``faster-whisper`` (``--asr-python``; nada é instalado por este módulo);
6. **sinaliza** termos suspeitos (sem léxico, vogal final epentética em termo
   inglês, transcrição fora do esperado, tradução preferida não usada,
   pronúncia ainda não aprovada).

LIMITE: o agente que roda este procedimento NÃO ouve áudio. Fonemas e
transcrição automática só apontam suspeitas; um arquivo gerado não é uma
pronúncia aprovada. ``status = "aprovada"`` no léxico é decisão humana.
"""

from __future__ import annotations

import json
import re
import subprocess
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from rainv.audio import tts
from rainv.audio.lexicon import Lexicon, Term, technical_tokens
from rainv.production.manifest import VIDEOS

OUT_ROOT = VIDEOS / "renders" / "pronuncia"
ASR_SCRIPT = VIDEOS / "tools" / "asr_transcribe.py"
CARRIER = "Repita: {term}. De novo: {term}."
LISTENING_NOTICE = ("O agente que gerou este relatório NÃO ouve áudio. Fonemas e transcrição automática apenas "
                    "apontam suspeitas; nenhuma pronúncia está aprovada sem a escuta e o aceite do responsável "
                    "humano (status \"aprovada\" no léxico).")
_VOWELS = set("aeiouyɪʊəɐɛɔæʌɑ")


@dataclass
class Sample:
    id: str
    term: str
    kind: str  # termo | frase | fala
    written: str
    tts_text: str
    variant: str = "léxico"  # léxico | candidato
    line: str = ""
    phonemes: str = ""
    file: str = ""
    duration: float = 0.0
    transcript: str = ""
    transcript_en: str = ""
    flags: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------- 1. localizar
def scan(script) -> list[dict]:
    """Por fala: termos do léxico encontrados, tokens técnicos sem léxico e traduções preferidas ignoradas."""
    lex: Lexicon = script.lexicon
    rows = []
    for ln in script.lines:
        hits = lex.matches(ln.text)
        covered = {ln.text[a:b] for a, b, _ in hits}
        unknown = sorted({t for t in technical_tokens(ln.text) if t not in covered and not _is_register(t)})
        rows.append({
            "id": ln.id, "text": ln.text, "spoken": script.spoken(ln),
            "terms": [{"written": ln.text[a:b], "tts": lex.replacement(ln.text, a, b, t, script.voice.engine),
                       "status": t.status, "origin": t.origin} for a, b, t in hits],
            "unknown": unknown,
            "prefer": [{"written": ln.text[a:b], "prefer": t.prefer} for a, b, t in hits if t.prefer],
        })
    return rows


def _is_register(tok: str) -> bool:
    return bool(re.fullmatch(r"x([0-9]|[12][0-9]|3[01])", tok))  # x0…x31: leitura nativa "xis cinco"


def terms_in_script(script) -> list[Term]:
    seen: dict[str, Term] = {}
    for ln in script.lines:
        for _, _, t in script.lexicon.matches(ln.text):
            seen.setdefault(t.written, t)
    return list(seen.values())


# ---------------------------------------------------------------------- 2–3. amostras
def plan_samples(script, terms: list[Term], candidates: dict[str, list[str]] | None = None) -> list[Sample]:
    eng = script.voice.engine
    out: list[Sample] = []
    candidates = candidates or {}
    for term in terms:
        variants = [("léxico", term.for_engine(eng) or term.written)]
        variants += [("candidato", c) for c in candidates.get(term.written, []) if c != variants[0][1]]
        for vi, (vkind, say) in enumerate(variants):
            key = f"{_slug(term.written)}-{vi}"
            carrier = CARRIER.format(term=term.written)
            out.append(Sample(f"{key}-termo", term.written, "termo", term.written, f"{say}.", vkind))
            out.append(Sample(f"{key}-frase", term.written, "frase", carrier, CARRIER.format(term=say), vkind))
            for ln in script.lines:
                if term.pattern.search(ln.text):
                    spoken = _apply_variant(script, ln.text, term, say)
                    out.append(Sample(f"{key}-{ln.id}", term.written, "fala", ln.text, spoken, vkind, ln.id))
    return out


def _apply_variant(script, text: str, term: Term, say: str) -> str:
    """Léxico normal no resto da fala; ``say`` só para o termo em teste."""
    trial = Term(**{**asdict(term), "exceptions": term.exceptions, "tts": {script.voice.engine: say}})
    others = [t for t in script.lexicon.terms if t.written != term.written]
    return Lexicon(others + [trial]).apply(text, script.voice.engine)


def _slug(s: str) -> str:
    s = unicodedata.normalize("NFKD", s)
    return re.sub(r"[^a-z0-9]+", "-", "".join(c for c in s if not unicodedata.combining(c)).lower()).strip("-")


def synthesize(script, samples: list[Sample], outdir: Path, log=print, provider=None) -> None:
    """Amostras com o motor do episódio (cache incluído: amostra repetida não gera nova chamada)."""
    from rainv.audio import cache, providers

    provider = provider or providers.get(script.voice.engine)
    spec = script.spec(script.lines[0]) if script.lines else None
    if spec is not None:  # amostras no ritmo padrão da voz, sem o 'pace' da primeira fala
        if spec.provider == "piper":
            spec.options["length_scale"] = script.voice.length_scale
        else:
            spec.speed = script.voice.speed
    (outdir / "amostras").mkdir(parents=True, exist_ok=True)
    for s in samples:
        s.phonemes = provider.phonemes(s.tts_text, spec) or "—"
        wav = outdir / "amostras" / f"{s.id}.wav"
        s.duration = cache.render(provider, spec, s.tts_text, out=wav).duration
        s.file = str(wav.relative_to(outdir))
        log(f"  {s.id:<28} {s.tts_text!r} → {s.phonemes}")


# ---------------------------------------------------------------------- 4. demonstração
def demo(samples: list[Sample], outdir: Path, extra: list[tuple[str, Path]] = ()) -> Path:
    """Um WAV com todas as amostras (bipe de 880 Hz antes de cada uma) + falas preservadas em ``extra``."""
    parts, sr = [], None
    files = [(s.id, outdir / s.file) for s in samples] + list(extra)
    for _, path in files:
        x, rate = tts.read_wav(path)
        sr = sr or rate
        if rate != sr:
            raise ValueError(f"{path}: taxa {rate} ≠ {sr}")
        t = np.arange(int(0.12 * sr)) / sr
        beep = 0.15 * np.sin(2 * np.pi * 880 * t) * np.hanning(len(t))
        parts += [beep, np.zeros(int(0.35 * sr)), x, np.zeros(int(0.8 * sr))]
    y = np.concatenate(parts)
    out = outdir / "demonstracao.wav"
    from scipy.io import wavfile

    wavfile.write(out, sr, (np.clip(y, -1, 1) * 32767).astype(np.int16))
    (outdir / "demonstracao.txt").write_text(
        "Ordem das amostras em demonstracao.wav (um bipe antes de cada):\n"
        + "\n".join(f"{i + 1:>3}. {name}" for i, (name, _) in enumerate(files)) + "\n", encoding="utf-8")
    return out


# ---------------------------------------------------------------------- 5. transcrição
def transcribe(samples: list[Sample], outdir: Path, asr_python: str | None, log=print) -> str:
    """Transcrição automática (faster-whisper) num Python externo. Retorna o estado para o relatório."""
    if not asr_python:
        return "indisponível (sem --asr-python): transcrição não realizada"
    if not Path(asr_python).is_file():
        return f"indisponível: {asr_python} não existe"
    req = outdir / "asr_entrada.json"
    res_path = outdir / "asr_saida.json"
    req.write_text(json.dumps([{"id": s.id, "file": str(outdir / s.file), "en": True} for s in samples]),
                   encoding="utf-8")
    log("Transcrevendo (faster-whisper)…")
    r = subprocess.run([asr_python, "-I", str(ASR_SCRIPT), str(req), str(res_path)], capture_output=True, text=True,
                       check=False)
    if r.returncode != 0 or not res_path.is_file():
        return f"falhou: {r.stderr.strip()[-300:]}"
    got = json.loads(res_path.read_text(encoding="utf-8"))
    for s in samples:
        rec = got["results"].get(s.id, {})
        s.transcript, s.transcript_en = rec.get("pt", ""), rec.get("en", "")
    return f"faster-whisper {got.get('version', '?')}, modelo {got.get('model', '?')} (sem prompt inicial)"


def _ends_in_consonant(ref: str) -> bool:
    """Pela IPA de referência (ou pela grafia, sem ela): "ˈfaɪv" termina em consoante."""
    ref = ref.strip().rstrip("ː.")
    return bool(ref) and ref[-1].lower() not in _VOWELS


def norm(s: str) -> str:
    """Minúsculas, sem acento nem pontuação; algarismos isolados viram palavras ("5" → "five")."""
    s = unicodedata.normalize("NFKD", s.lower())
    s = re.sub(r"(?<=[a-z])(?=\d)|(?<=\d)(?=[a-z])", " ", s)
    s = re.sub(r"\b5\b", " five ", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^a-z0-9]+", " ", s).split())


# ---------------------------------------------------------------------- 6. sinalização
def flag(samples: list[Sample], terms: list[Term], rows: list[dict], asr_done: bool) -> dict[str, list[str]]:
    by_term: dict[str, list[str]] = {t.written: [] for t in terms}
    tmap = {t.written: t for t in terms}
    for s in samples:
        t = tmap[s.term]
        if s.kind == "termo" and t.lang == "en" and _ends_in_consonant(t.ipa or t.written):
            last = s.phonemes.rstrip(". ").split(" ")[-1] if s.phonemes else ""
            if last.endswith(("ɪ", "i")):
                s.flags.append("vogal final epentética (ex.: 'fáivi')")
        if asr_done and t.asr:
            heard = [norm(s.transcript), norm(s.transcript_en)]
            if not any(re.search(rx, h) for rx in t.asr for h in heard):
                s.flags.append("transcrição fora do esperado")
    for t in terms:
        if t.status != "aprovada" and t.tts:
            by_term[t.written].append(f"status '{t.status}': precisa de escuta humana")
        bad = [s for s in samples if s.term == t.written and s.variant == "léxico" and s.flags]
        if bad:
            by_term[t.written].append(f"{len(bad)} amostra(s) do léxico sinalizada(s)")
    for r in rows:
        for p in r["prefer"]:
            by_term.setdefault(p["written"], []).append(f"fala {r['id']}: tradução preferida \"{p['prefer']}\"")
        for u in r["unknown"]:
            by_term.setdefault(u, []).append(f"fala {r['id']}: termo técnico sem entrada no léxico")
    return {k: v for k, v in by_term.items() if v}


# ---------------------------------------------------------------------- relatório
def run(script, *, only: list[str] | None = None, candidates: dict[str, list[str]] | None = None,
        asr_python: str | None = None, synth: bool = True, outdir: Path | None = None,
        extra_takes: bool = True, log=print) -> dict:
    outdir = outdir or OUT_ROOT / f"ep{script.episode}"
    outdir.mkdir(parents=True, exist_ok=True)
    rows = scan(script)
    terms = terms_in_script(script)
    for written in (candidates or {}):
        if written not in {t.written for t in terms}:
            t = script.lexicon.get(written)
            if t is None:
                raise ValueError(f"'{written}' não está no léxico")
            terms.append(t)
    if only:
        terms = [t for t in terms if t.written in only]
    terms = [t for t in terms if t.tts or t.written in (candidates or {}) or only]
    samples = plan_samples(script, terms, candidates)
    asr_state = "não realizada (--sem-sintese)"
    demo_path = None
    if synth and samples:
        log(f"Gerando {len(samples)} amostra(s) em {outdir}…")
        synthesize(script, samples, outdir, log)
        extra = []
        if extra_takes:  # as falas preservadas que contêm os termos, para comparar com o que vai ao vídeo
            ids = {s.line for s in samples if s.line}
            extra = [(f"fala preservada {ln.id}", script.wav(ln)) for ln in script.lines
                     if ln.id in ids and script.wav(ln).is_file()]
        demo_path = demo(samples, outdir, extra)
        asr_state = transcribe(samples, outdir, asr_python, log)
    flags = flag(samples, terms, rows, asr_state.startswith("faster-whisper"))
    report = {
        "episode": script.episode, "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "aviso": LISTENING_NOTICE, "engine": script.voice.engine, "model": script.voice.model,
        "engine": script.voice.engine, "piper_tts": tts.piper_version() if script.voice.engine == "piper" else None,
        "asr": asr_state,
        "demo": str(demo_path.relative_to(outdir)) if demo_path else None,
        "terms": [{"written": t.written, "pronunciation": t.pronunciation, "lang": t.lang, "ipa": t.ipa,
                   "tts": t.for_engine(script.voice.engine) or "", "status": t.status, "origin": t.origin,
                   "note": t.note} for t in terms],
        "lines": rows, "samples": [asdict(s) for s in samples], "flags": flags,
    }
    (outdir / "relatorio.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    (outdir / "relatorio.md").write_text(markdown(report), encoding="utf-8")
    return report


def markdown(rep: dict) -> str:
    esc = lambda s: str(s).replace("|", "\\|")  # noqa: E731
    out = [f"# Pronúncia — EP{rep['episode']}", "", f"> **{rep['aviso']}**", "",
           f"Gerado em {rep['generated']} · {rep['engine']} {rep['piper_tts']} · voz `{rep['model']}` · "
           f"transcrição: {rep['asr']}", ""]
    if rep["demo"]:
        out += [f"Demonstração para escuta: `{rep['demo']}` (ordem em `demonstracao.txt`).", ""]
    out += ["## Termos", "", "| Escrito | Pronúncia desejada | Idioma | Texto ao TTS | Status |", "| --- | --- | --- | --- | --- |"]
    out += [f"| {esc(t['written'])} | {esc(t['pronunciation'])} | {t['lang']} | {esc(t['tts']) or '(sem troca)'} | "
            f"{t['status']} |" for t in rep["terms"]]
    out += ["", "## Amostras", "", "| Amostra | Variante | Texto escrito | Texto ao TTS | Fonemas | Transcrição pt / en | Sinais |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for s in rep["samples"]:
        out.append(f"| `{s['id']}` | {s['variant']} | {esc(s['written'])} | {esc(s['tts_text'])} | `{esc(s['phonemes'])}` | "
                   f"{esc(s['transcript']) or '—'} / {esc(s['transcript_en']) or '—'} | {esc('; '.join(s['flags'])) or '—'} |")
    out += ["", "## Falas do episódio", "", "| Fala | Texto escrito | Texto ao TTS | Sem léxico |", "| --- | --- | --- | --- |"]
    out += [f"| {r['id']} | {esc(r['text'])} | {esc(r['spoken'])} | {', '.join(r['unknown']) or '—'} |" for r in rep["lines"]]
    out += ["", "## Suspeitas", ""]
    out += [f"- **{k}**: {'; '.join(v)}" for k, v in rep["flags"].items()] or ["- nenhuma sinalizada automaticamente"]
    return "\n".join(out) + "\n"
