"""Relatório de produção (JSON + Markdown) de um MP4 renderizado.

Nunca aprova o G4: o estado de G4 é copiado do manifesto (só a revisão
humana o altera) e o relatório sempre diz "G4 PENDENTE DE REVISÃO"
enquanto o manifesto disser ``pendente``.
"""

from __future__ import annotations

import json
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import media
from .durations import DurationReport
from .manifest import REPO, Episode, Preset

G4_TEXT = {"pendente": "G4 PENDENTE DE REVISÃO", "aprovado": "G4 APROVADO (revisão humana)",
           "reprovado": "G4 REPROVADO (revisão humana)"}


def _git(*args: str) -> str | None:
    try:
        res = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True, check=False)
    except FileNotFoundError:
        return None
    return res.stdout.strip() if res.returncode == 0 else None


def environment() -> dict:
    import manim
    from rainv.fonts import resolve_fonts

    fonts = {role: {"preferida": c.preferred, "usada": c.used, "substituta": c.is_fallback}
             for role, c in resolve_fonts().items()}
    ffmpeg = subprocess.run([media.require("ffmpeg"), "-version"], capture_output=True, text=True, check=False)
    return {
        "python": platform.python_version(),
        "manim": manim.__version__,
        "ffmpeg": ffmpeg.stdout.splitlines()[0] if ffmpeg.stdout else None,
        "plataforma": platform.platform(),
        "fontes": fonts,
        "git_commit": _git("rev-parse", "--short", "HEAD"),
        "git_alteracoes_locais": bool(_git("status", "--porcelain")),
    }


def build(ep: Episode, preset: Preset, video: Path, durations: DurationReport, decode_errors: list[str],
          contact_sheet: Path | None, audio: dict | None = None) -> dict:
    """``audio``: o ``_mix.json`` da mixagem (narração, trilha, parâmetros, medições)."""
    info = media.probe(video)
    a_info = media.probe_audio(video)
    data = []
    for d in ep.data:
        p = REPO / d
        data.append({"arquivo": d, "sha256": media.sha256(p) if p.is_file() else None})
    checks = {
        "duracoes": {"ok": durations.ok, "divergencias": durations.problems},
        "decodificacao": {"ok": not decode_errors, "erros": decode_errors[:20]},
    }
    return {
        "episodio": ep.number,
        "titulo": ep.title,
        "preset": preset.name,
        "gerado_em": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "video": {"caminho": str(video.relative_to(REPO)) if video.is_relative_to(REPO) else str(video),
                  "sha256": media.sha256(video), **info.as_dict()},
        "esperado": {"largura": preset.width, "altura": preset.height, "fps": preset.fps,
                     "duracao_s": ep.duration_s, "quadros": round(ep.duration_s * preset.fps)},
        "ambiente": environment(),
        "dados": data,
        "roteiro": ep.storyboard,
        "especificacao_visual": ep.visual_spec,
        "validacoes": checks,
        "validacoes_ok": all(c["ok"] for c in checks.values()),
        "folha_de_contato": str(contact_sheet.relative_to(REPO)) if contact_sheet else None,
        "g3": ep.g3,
        "g4": ep.g4,
        "estado_g4": G4_TEXT[ep.g4],
        "tempos": durations.as_dict(),
        "audio": ({"faixa": a_info.as_dict() if a_info else None, "mixagem": audio} if (audio or a_info) else None),
    }


def to_markdown(r: dict) -> str:
    v, e, amb = r["video"], r["esperado"], r["ambiente"]
    fonts = "; ".join(f"{k}: {f['usada']}{' (SUBSTITUTA)' if f['substituta'] else ''}" for k, f in amb["fontes"].items())
    lines = [
        f"# Relatório de produção — EP{r['episodio']} ({r['preset']})",
        "",
        f"**{r['estado_g4']}** — este relatório é gerado automaticamente e não aprova o G4.",
        "",
        "| Item | Valor |",
        "| --- | --- |",
        f"| Episódio | EP{r['episodio']} — {r['titulo']} |",
        f"| Gerado em (UTC) | {r['gerado_em']} |",
        f"| Arquivo | `{v['caminho']}` |",
        f"| SHA-256 | `{v['sha256']}` |",
        f"| Resolução | {v['width']}×{v['height']} (esperada {e['largura']}×{e['altura']}) |",
        f"| Taxa de quadros | {v['fps']} (esperada {e['fps']}/1) |",
        f"| Duração | {v['duration']:.3f} s (esperada {e['duracao_s']} s) |",
        f"| Quadros | {v['frames']} (esperados {e['quadros']}) |",
        f"| Codec | {v['codec']} / {v['pix_fmt']} · {v['size_bytes'] / 1e6:.1f} MB |",
        f"| Python / Manim | {amb['python']} / Manim Community {amb['manim']} |",
        f"| FFmpeg | {amb['ffmpeg']} |",
        f"| Fontes | {fonts} |",
        f"| Commit | `{amb['git_commit']}`{' (com alterações locais não commitadas)' if amb['git_alteracoes_locais'] else ''} |",
        f"| Roteiro | `{r['roteiro']}` |",
        f"| Especificação visual | `{r['especificacao_visual']}` |",
        f"| Folha de contato | `{r['folha_de_contato']}` |",
        f"| G3 / G4 | {r['g3']} / {r['g4']} |",
        "",
        "## Dados usados",
        "",
    ]
    lines += [f"- `{d['arquivo']}` — sha256 `{d['sha256']}`" for d in r["dados"]] or ["- (nenhum)"]
    a = r.get("audio")
    if a:
        lines += ["", "## Áudio", ""]
        f = a.get("faixa")
        lines.append(f"- Faixa no MP4: {f['codec']} · {f['sample_rate']} Hz · {f['channels']} canais · {f['duration']:.3f} s"
                     if f else "- Faixa no MP4: **ausente**")
        mx = a.get("mixagem")
        if mx:
            v, mu, fin = mx["voice"], mx["music"], mx["final"]
            lines += [
                f"- Narração: {v['engine']} {v.get('piper_tts')} · voz `{v['model']}` (modelo sha256 `{v.get('model_sha256')}`) · "
                f"length_scale {v['length_scale']} · {len(mx['takes'])} falas",
                f"- Trilha: {mu.get('title')} — {mu.get('author')} · licença: {mu.get('license')}",
                f"- Mixagem (WAV) sha256 `{mx['mix_sha256']}`",
                f"- Loudness final {fin['integrated']:.1f} LUFS · LRA {fin['lra']:.1f} LU · pico verdadeiro {fin['true_peak']:.1f} dBTP",
                f"- Trilha sob a fala: {mx['music_under_speech_lufs']:.1f} LUFS · nos respiros: {mx['music_in_gaps_lufs']:.1f} LUFS · "
                f"fala {mx['speech_minus_music_db']:.1f} dB acima da trilha · limitador ≤ {mx['limiter_max_db']:.1f} dB",
                "", "| Fala | Duração (s) | SHA-256 | Texto |", "| --- | --- | --- | --- |",
            ]
            lines += [f"| {i} | {t['duration']:.2f} | `{t['sha256'][:16]}…` | {t['text']} |" for i, t in sorted(mx["takes"].items())]
    lines += ["", "## Validações automáticas", ""]
    for name, c in r["validacoes"].items():
        lines.append(f"- {name}: {'OK' if c['ok'] else 'FALHOU'}")
        for m in c.get("divergencias", []) + c.get("erros", []):
            lines.append(f"  - {m}")
    lines += ["", "## Tempos por cena", "", "| Cena | Planejado (s) | Efetivo (s) | Manim fim (s) | Resultado |",
              "| --- | --- | --- | --- | --- |"]
    for row in r["tempos"]["rows"]:
        eff = f"{row['effective_start']:.2f}–{row['effective_end']:.2f}" if "effective_start" in row else "—"
        lines.append(f"| {row['scene']} | {row['planned_start']:.2f}–{row['planned_end']:.2f} | {eff} | "
                     f"{row.get('manim_end', float('nan')):.4f} | {row.get('result', '—')} |")
    lines += ["", "A revisão visual (G4) é humana: ver `docs/AUDIT_G4_EP" + r["episodio"] + ".md`.", ""]
    return "\n".join(lines)


def write(r: dict, json_path: Path, md_path: Path) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md_path.write_text(to_markdown(r), encoding="utf-8")
