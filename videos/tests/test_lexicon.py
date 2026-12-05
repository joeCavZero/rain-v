"""Léxico de pronúncia da série e procedimento de verificação (sem sintetizar áudio)."""

import re
from pathlib import Path

import pytest

from rainv.audio import lexicon, narration, pronunciation
from rainv.audio.lexicon import Lexicon, LexiconError, Term, TermException


def lex(*terms):
    return Lexicon(list(terms))


def test_series_lexicon_loads_and_fixes_brand():
    terms = {t.written: t for t in lexicon.load_series()}
    brand = terms["RAIN-V"]
    assert brand.pronunciation == "Rain Five" and brand.lang == "en"
    assert brand.tts["piper"] == "Rêin Fáiv"
    assert brand.status != "aprovada"  # só o responsável humano aprova, depois de ouvir
    assert terms["RISC-V"].tts["piper"] != brand.tts["piper"]  # entrada separada
    for t in terms.values():  # todo termo tem pronúncia desejada documentada
        assert t.pronunciation, t.written


def test_whole_terms_only():
    lx = lex(Term("lane", tts={"piper": "lêin"}), Term("lanes", tts={"piper": "lêins"}),
             Term("RAIN-V", tts={"piper": "Rêin Fáiv"}), Term("PC", tts={"piper": "pê cê"}))
    assert lx.apply("uma lane, duas lanes", "piper") == "uma lêin, duas lêins"
    assert lx.apply("planejar planes lanes2", "piper") == "planejar planes lanes2"
    assert lx.apply("RAIN-V2 e RAIN-Vx e o RAIN-V.", "piper") == "RAIN-V2 e RAIN-Vx e o Rêin Fáiv."
    assert lx.apply("fetch_pc, PCs, o PC", "piper") == "fetch_pc, PCs, o pê cê"


def test_no_cascading_replacements():
    """O texto trocado não é reprocessado por termos mais curtos."""
    lx = lex(Term("AB", tts={"piper": "B B"}), Term("B", tts={"piper": "bê"}))
    assert lx.apply("AB B", "piper") == "B B bê"


def test_case_and_engine():
    lx = lex(Term("Fetch", tts={"piper": "fétch"}, case_sensitive=False))
    assert lx.apply("FETCH e fetch", "piper") == "fétch e fétch"
    assert lx.apply("fetch", "outro") == "fetch"  # sem representação para o motor: texto intacto


def test_contextual_exception():
    t = Term("V", tts={"piper": "vê"}, exceptions=[TermException(r"RISC V", {"piper": "Fáiv"}),
                                                     TermException(r"vitamina V")])
    lx = lex(t)
    assert lx.apply("RISC V, vitamina V, letra V", "piper") == "RISC Fáiv, vitamina V, letra vê"


def test_episode_overrides_series(tmp_path):
    series = tmp_path / "lex.toml"
    series.write_text('[[term]]\nwritten = "RAIN-V"\npronunciation = "Rain Five"\ntts = { piper = "A" }\n'
                      '[[term]]\nwritten = "lane"\npronunciation = "lêin"\ntts = { piper = "lêin" }\n', encoding="utf-8")
    lx = lexicon.build({"RAIN-V": "B", "L9": {"pronunciation": "Éle nove", "tts": {"piper": "Éle nove"}}},
                       "piper", series)
    assert lx.apply("RAIN-V lane L9", "piper") == "B lêin Éle nove"
    assert lx.get("RAIN-V").origin == "episódio"


@pytest.mark.parametrize("bad, frag", [
    ('[[term]]\nwritten = "X"\nsom = "y"\n', "campo desconhecido"),
    ('[[term]]\npronunciation = "y"\n', "'written' ausente"),
    ('[[term]]\nwritten = "X"\nstatus = "ok"\n', "status 'ok'"),
    ('[[term]]\nwritten = "X"\nexceptions = [{ context = "(" }]\n', "regex inválida"),
    ('[[term]]\nwritten = "X"\nasr = ["("]\n', "regex inválida"),
    ('[[term]]\nwritten = "X"\n[[term]]\nwritten = "X"\n', "repetido"),
])
def test_series_validation(tmp_path, bad, frag):
    p = tmp_path / "lex.toml"
    p.write_text(bad, encoding="utf-8")
    with pytest.raises(LexiconError, match=re.escape(frag)):
        lexicon.load_series(p)


def test_technical_tokens():
    toks = lexicon.technical_tokens("O RAIN-V lê RV32I; x5, L0, fetch_pc e BTB. Quatro e Ciclo não.")
    assert toks == ["RAIN-V", "RV32I", "x5", "L0", "fetch_pc", "BTB"]


def test_all_episode_lines_use_brand_pronunciation():
    """Toda fala de todo episódio com áudio diz a marca do mesmo jeito."""
    from rainv.production import manifest

    for ep in manifest.load().episodes.values():
        if not ep.audio:
            continue
        s = narration.load(ep.audio_path)
        for ln in s.lines:
            if "RAIN-V" in ln.text:
                assert s.spoken(ln).count("Rêin Fáiv") == ln.text.count("RAIN-V"), (ep.number, ln.id)


# ---- procedimento de verificação -----------------------------------------------------
@pytest.fixture(scope="module")
def ep01():
    return narration.load(narration.script_path("01"))


def test_scan_finds_terms_and_unknowns(ep01):
    rows = {r["id"]: r for r in pronunciation.scan(ep01)}
    assert [t["written"] for t in rows["03a"]["terms"]] == ["RAIN-V", "lanes"]
    assert rows["03a"]["spoken"] == "O Rêin Fáiv é superescalar: tem quatro lêins."
    assert all(not r["unknown"] for r in rows.values())  # todo termo técnico do EP01 está no léxico


def test_plan_samples_records_written_and_tts_text(ep01):
    brand = ep01.lexicon.get("RAIN-V")
    samples = pronunciation.plan_samples(ep01, [brand], {"RAIN-V": ["Rêin vê"]})
    kinds = {(s.variant, s.kind, s.line) for s in samples}
    assert ("léxico", "fala", "01a") in kinds and ("candidato", "fala", "03a") in kinds
    for s in samples:
        assert "RAIN-V" in s.written and "RAIN-V" not in s.tts_text
    cand = [s for s in samples if s.variant == "candidato" and s.line == "03a"][0]
    assert cand.tts_text == "O Rêin vê é superescalar: tem quatro lêins."  # resto do léxico continua aplicado


def test_flags(ep01):
    brand = ep01.lexicon.get("RAIN-V")
    s_ok = pronunciation.Sample("a", "RAIN-V", "termo", "RAIN-V", "x", phonemes="xˈeĩn fˈaiv.",
                                transcript="Rein5.", transcript_en="Reign 5.")
    s_bad = pronunciation.Sample("b", "RAIN-V", "termo", "RAIN-V", "x", phonemes="xˈeĩn fˈaɪvɪ.",
                                 transcript="Reenvê", transcript_en="Re-inv.")
    flags = pronunciation.flag([s_ok, s_bad], [brand], [], asr_done=True)
    assert s_ok.flags == []
    assert any("epentética" in f for f in s_bad.flags) and "transcrição fora do esperado" in s_bad.flags
    assert any("escuta humana" in f for f in flags["RAIN-V"])


def test_notice_says_agent_cannot_listen():
    assert "NÃO ouve" in pronunciation.LISTENING_NOTICE
    md = pronunciation.markdown({"episode": "99", "aviso": pronunciation.LISTENING_NOTICE, "generated": "t",
                                 "engine": "piper", "piper_tts": "1", "model": "m", "asr": "x", "demo": None,
                                 "terms": [], "samples": [], "lines": [], "flags": {}})
    assert "NÃO ouve" in md.splitlines()[2]
