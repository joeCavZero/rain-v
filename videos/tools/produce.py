#!/usr/bin/env python3
"""Produção da série RAIN-V: lista, diagnostica, renderiza e valida episódios.

Uso (de qualquer diretório; use o Python do ambiente ``videos/.venv``):

    python videos/tools/produce.py list
    python videos/tools/produce.py status [NN]
    python videos/tools/produce.py doctor
    python videos/tools/produce.py narration NN [--fala ID ...] [--forcar] [--baixar-voz] [--permitir-pago]
    python videos/tools/produce.py voice-samples NN [--candidata ID ...] [--permitir-pago] [--asr-python PY]
    python videos/tools/produce.py audio NN [--preview]   # remixa e junta ao último render
    python videos/tools/produce.py pronunciation NN [--termo T ...] [--candidato "T=texto" ...] [--asr-python PY]
    python videos/tools/produce.py preview NN        # 854×480 @ 30 fps
    python videos/tools/produce.py render NN         # 1920×1080 @ 30 fps (fontes oficiais obrigatórias)
    python videos/tools/produce.py validate NN [--preview]
    python videos/tools/produce.py contact-sheet NN [--preview]
    python videos/tools/produce.py report NN [--preview]
    python videos/tools/produce.py render-all

Saídas: ``videos/renders/previews/rainv_epNN_preview.mp4`` e
``videos/renders/final/rainv_epNN_final.mp4`` (+ ``.timing.json``,
``_contact.png``, ``_report.json``/``.md``). Episódios com ``audio`` no
manifesto saem com narração e trilha (mixagem em
``videos/renders/audio/rainv_epNN_mix.wav``). Código de saída ≠ 0 em falha.
Nenhuma instalação é feita por este script; o único download possível é o
do modelo de voz do Piper, e só com ``--baixar-voz``. Serviços de TTS pagos só
são chamados com ``--permitir-pago`` e credencial no ambiente.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from rainv.production import durations, manifest  # noqa: E402
from rainv.production.media import MediaError  # noqa: E402

EXIT_OK, EXIT_FAIL, EXIT_USAGE = 0, 1, 2


def _load() -> manifest.Manifest:
    return manifest.load()


def _pipeline():
    # importado só quando necessário: list/status não precisam do Manim
    from rainv.production import pipeline

    return pipeline


def cmd_list(args) -> int:
    m = _load()
    print(f"{'EP':<4} {'status':<13} {'G3':<9} {'G4':<10} {'renderiza?':<10} título")
    for ep in m.episodes.values():
        ok, _ = ep.renderable()
        print(f"{ep.number:<4} {ep.status:<13} {ep.g3:<9} {ep.g4:<10} {'sim' if ok else 'não':<10} {ep.title}")
    return EXIT_OK


def _exists(p: Path) -> str:
    return f"{p.relative_to(manifest.REPO)}" if p.is_file() else "—"


def cmd_status(args) -> int:
    m = _load()
    eps = [m.get(args.episode)] if args.episode else list(m.episodes.values())
    for ep in eps:
        ok, why = ep.renderable()
        print(f"{ep.label} — {ep.title}")
        print(f"  status: {ep.status} · G3: {ep.g3} · G4: {ep.g4}{' (PENDENTE DE REVISÃO)' if ep.g4 == 'pendente' else ''}")
        print(f"  roteiro: {ep.storyboard}")
        if ep.visual_spec:
            print(f"  especificação visual: {ep.visual_spec}")
        print(f"  renderizável: {'sim' if ok else 'não'} — {why}")
        if ok:
            for name, preset in manifest.PRESETS.items():
                print(f"  {name}: mp4 {_exists(ep.output(preset))} · tempos {_exists(ep.output(preset, '.timing.json'))} · "
                      f"folha {_exists(ep.output(preset, '_contact.png'))} · relatório {_exists(ep.output(preset, '_report.md'))}")
        print()
    return EXIT_OK


def cmd_doctor(args) -> int:
    m = _load()
    checks = _pipeline().doctor(m)
    failed = 0
    for c in checks:
        mark = "OK " if c.ok else ("ERRO" if c.blocking else "aviso")
        print(f"[{mark:>4}] {c.name}: {c.detail}")
        failed += (not c.ok) and c.blocking
    print()
    print("Ambiente pronto para produção." if not failed else f"{failed} problema(s) bloqueante(s). Nada foi instalado; "
          "corrija seguindo videos/README.md.")
    return EXIT_OK if not failed else EXIT_FAIL


def _validate_and_print(ep, preset) -> int:
    rep, errors = _pipeline().validate(ep, preset)
    print(durations.render_text(rep))
    if errors:
        print("Erros de decodificação (ffmpeg):")
        for e in errors[:10]:
            print(f"  {e}")
    return EXIT_OK if rep.ok else EXIT_FAIL


def _render(ep, preset_name: str) -> int:
    pl = _pipeline()
    preset = manifest.PRESETS[preset_name]
    pl.render(ep, preset)
    print()
    return _validate_and_print(ep, preset)


def cmd_preview(args) -> int:
    return _render(_load().get(args.episode), "preview")


def cmd_render(args) -> int:
    return _render(_load().get(args.episode), "final")


def cmd_narration(args) -> int:
    ep = _load().get(args.episode)
    res = _pipeline().narration_step(ep, only=args.fala, force=args.forcar, download=args.baixar_voz,
                                     allow_paid=True if args.permitir_pago else None)
    for m in res.messages:
        print(m if res.ok or m == res.messages[0] else f"  ✗ {m}")
    print("Falas encaixadas nas janelas do roteiro." if res.ok else
          "As falas acima não cabem: simplifique o texto em audio.toml (não acelere a voz) e rode de novo.")
    return EXIT_OK if res.ok else EXIT_FAIL


def cmd_pronunciation(args) -> int:
    from rainv.audio import narration, pronunciation

    ep = _load().get(args.episode)
    if not ep.audio:
        print(f"erro: {ep.label} não tem áudio no manifesto", file=sys.stderr)
        return EXIT_FAIL
    cands: dict[str, list[str]] = {}
    for c in args.candidato or []:
        if "=" not in c:
            print(f"erro: --candidato espera \"TERMO=texto\", recebeu {c!r}", file=sys.stderr)
            return EXIT_USAGE
        k, v = c.split("=", 1)
        cands.setdefault(k.strip(), []).append(v.strip())
    script = narration.load(ep.audio_path)
    out = Path(args.saida) if args.saida else None
    rep = pronunciation.run(script, only=args.termo, candidates=cands, asr_python=args.asr_python,
                            synth=not args.sem_sintese, outdir=out)
    base = out or pronunciation.OUT_ROOT / f"ep{ep.number}"
    print(f"\nRelatório: {base / 'relatorio.md'}")
    if rep["demo"]:
        print(f"Demonstração: {base / rep['demo']}")
    print(f"Transcrição: {rep['asr']}")
    print("Suspeitas:" if rep["flags"] else "Suspeitas: nenhuma sinalizada automaticamente")
    for k, v in rep["flags"].items():
        print(f"  - {k}: {'; '.join(v)}")
    print(f"\n{pronunciation.LISTENING_NOTICE}")
    return EXIT_OK


def cmd_voice_samples(args) -> int:
    from rainv.audio import voice_samples

    cfg = voice_samples.load_config(Path(args.config) if args.config else voice_samples.CONFIG)
    if args.episode != cfg.episode:
        print(f"erro: {args.config or 'voice_candidates.toml'} define o trecho do EP{cfg.episode}, "
              f"não do EP{args.episode}", file=sys.stderr)
        return EXIT_USAGE
    out = Path(args.saida) if args.saida else voice_samples.OUT
    rep = voice_samples.run(cfg, allow_paid=True if args.permitir_pago else None, asr_python=args.asr_python,
                            outdir=out, only=args.candidata, refresh=args.nova_tomada)
    missing = [r for r in rep["results"] if not r["generated"]]
    print(f"\nRelatório: {out / 'relatorio.md'}")
    if rep["comparison"]:
        print(f"Para ouvir: {out / rep['comparison']}")
    for r in missing:
        print(f"  pendente {r['id']} ({r['label']}): {r['reason']}")
    print(f"\n{voice_samples.LISTENING_NOTICE}")
    return EXIT_OK


def cmd_audio(args) -> int:
    ep = _load().get(args.episode)
    preset = _preset(args)
    _pipeline().attach_audio(ep, preset)
    print()
    return _validate_and_print(ep, preset)


def _preset(args):
    return manifest.PRESETS["preview" if args.preview else "final"]


def cmd_validate(args) -> int:
    return _validate_and_print(_load().get(args.episode), _preset(args))


def cmd_contact(args) -> int:
    ep = _load().get(args.episode)
    out = _pipeline().contact_sheet(ep, _preset(args))
    print(f"Folha de contato: {out}")
    if ep.audio:
        for p in _pipeline().sync_sheets(ep, _preset(args)):
            print(f"Sincronização:    {p}")
    return EXIT_OK


def cmd_report(args) -> int:
    ep = _load().get(args.episode)
    r, jp, mp = _pipeline().production_report(ep, _preset(args))
    print(f"Relatório: {mp}\n           {jp}")
    print(f"Validações: {'OK' if r['validacoes_ok'] else 'FALHARAM'} · {r['estado_g4']}")
    return EXIT_OK if r["validacoes_ok"] else EXIT_FAIL


def cmd_render_all(args) -> int:
    m = _load()
    pl = _pipeline()
    done, skipped, failed = [], [], []
    for ep in m.episodes.values():
        ok, why = ep.renderable()
        if not ok:
            skipped.append((ep, why))
            continue
        try:
            code = _render(ep, "final")
            if code == EXIT_OK:
                pl.contact_sheet(ep, manifest.PRESETS["final"])
                if ep.audio:
                    pl.sync_sheets(ep, manifest.PRESETS["final"])
                r, _, _ = pl.production_report(ep, manifest.PRESETS["final"])
                code = EXIT_OK if r["validacoes_ok"] else EXIT_FAIL
            (done if code == EXIT_OK else failed).append((ep, "validação falhou" if code else "ok"))
        except (pl.ProductionError, MediaError) as exc:
            failed.append((ep, str(exc).splitlines()[0]))
    print("\nResumo do render-all:")
    for ep, why in done:
        print(f"  ✓ {ep.label} renderizado e validado (G4 continua '{ep.g4}')")
    for ep, why in failed:
        print(f"  ✗ {ep.label} FALHOU: {why}")
    for ep, why in skipped:
        print(f"  – {ep.label} ignorado: {why}")
    return EXIT_FAIL if failed or not done else EXIT_OK


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="produce.py", description="Produção dos episódios RAIN-V (Manim).")
    sub = p.add_subparsers(dest="command", required=True, metavar="comando")

    def ep_cmd(name, func, help_, preview_flag=False):
        s = sub.add_parser(name, help=help_)
        s.add_argument("episode", metavar="NN", help="número do episódio (ex.: 01)")
        if preview_flag:
            s.add_argument("--preview", action="store_true", help="usar o render de prévia (854×480) em vez do final")
        s.set_defaults(func=func)

    sub.add_parser("list", help="lista os episódios do manifesto").set_defaults(func=cmd_list)
    s = sub.add_parser("status", help="estado de produção (arquivos, G3, G4)")
    s.add_argument("episode", nargs="?", metavar="NN")
    s.set_defaults(func=cmd_status)
    sub.add_parser("doctor", help="verifica o ambiente (sem instalar nada)").set_defaults(func=cmd_doctor)
    s = sub.add_parser("narration", help="gera/atualiza as falas da narração (Piper) e confere o encaixe")
    s.add_argument("episode", metavar="NN", help="número do episódio (ex.: 01)")
    s.add_argument("--fala", action="append", metavar="ID", help="regerar só esta fala (pode repetir)")
    s.add_argument("--forcar", action="store_true", help="regerar todas as falas (muda os bytes: o Piper não é determinístico)")
    s.add_argument("--baixar-voz", action="store_true", help="baixar o modelo de voz se faltar (~63 MB)")
    s.add_argument("--permitir-pago", action="store_true",
                   help="autoriza chamar um serviço de TTS pago (a credencial vem do ambiente)")
    s.set_defaults(func=cmd_narration)
    s = sub.add_parser("voice-samples", help="mesmo trecho em cada voz candidata (audio/voice_candidates.toml)")
    s.add_argument("episode", metavar="NN", help="episódio do trecho (ex.: 01)")
    s.add_argument("--candidata", action="append", metavar="ID", help="só esta candidata (pode repetir)")
    s.add_argument("--permitir-pago", action="store_true",
                   help="autoriza chamar serviços de TTS pagos (a credencial vem do ambiente)")
    s.add_argument("--nova-tomada", action="store_true", help="ignora o cache e gera de novo")
    s.add_argument("--asr-python", metavar="PY", help="Python com faster-whisper para a transcrição automática (opcional)")
    s.add_argument("--config", metavar="TOML", help="outro arquivo de candidatas")
    s.add_argument("--saida", metavar="DIR", help="pasta de saída (padrão: videos/renders/voice_comparison)")
    s.set_defaults(func=cmd_voice_samples)
    s = sub.add_parser("pronunciation", help="amostras, fonemas e transcrição dos termos técnicos (para escuta humana)")
    s.add_argument("episode", metavar="NN", help="número do episódio (ex.: 01)")
    s.add_argument("--termo", action="append", metavar="T", help="só este termo do léxico (pode repetir)")
    s.add_argument("--candidato", action="append", metavar="T=texto",
                   help="variante a comparar com o léxico, ex.: \"RAIN-V=Rêin Fáiv\" (pode repetir)")
    s.add_argument("--asr-python", metavar="PY", help="Python com faster-whisper para a transcrição automática (opcional)")
    s.add_argument("--sem-sintese", action="store_true", help="só localizar termos e aplicar o léxico (sem gerar áudio)")
    s.add_argument("--saida", metavar="DIR", help="pasta de saída (padrão: videos/renders/pronuncia/epNN)")
    s.set_defaults(func=cmd_pronunciation)
    ep_cmd("audio", cmd_audio, "mixa narração + trilha e junta ao último render (sem renderizar de novo)", True)
    ep_cmd("preview", cmd_preview, "renderiza a prévia 854×480 @ 30 fps e valida")
    ep_cmd("render", cmd_render, "renderiza o final 1920×1080 @ 30 fps e valida")
    ep_cmd("validate", cmd_validate, "valida tempos e o MP4", True)
    ep_cmd("contact-sheet", cmd_contact, "gera a folha de contato (PNG) e, com áudio, as folhas de sincronização", True)
    ep_cmd("report", cmd_report, "gera o relatório de produção", True)
    sub.add_parser("render-all", help="renderiza todos os episódios implementados com G3 aprovado").set_defaults(func=cmd_render_all)
    return p


def main(argv=None) -> int:
    from rainv.production.pipeline import ProductionError

    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except manifest.ManifestError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        usage = "não existe no manifesto" in str(exc) or "número de episódio inválido" in str(exc)
        return EXIT_USAGE if usage else EXIT_FAIL
    except (ProductionError, MediaError, FileNotFoundError) as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
