"""Evidências de sincronização áudio × vídeo (PNG), para a revisão G4.

* :func:`timeline_png` — linha do tempo de 0 a N s: cenas, eventos da
  especificação visual, falas (com folga até ``end_by``), curva de ganho da
  trilha (abertura/corpo/ducking/fades) e envoltória da mixagem final.
* :func:`narration_shots` — um quadro do vídeo logo após o início de cada fala,
  rotulado com o texto narrado (para a folha de contato da narração).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from rainv import theme
from rainv.audio.narration import Script
from rainv.production.contact import Shot, _font
from rainv.utils.storyboard import ScenePlan

SCENE_COLORS = [theme.ST_FETCH, theme.ST_QUEUE, theme.ST_ISSUE, theme.ST_EXEC, theme.ST_MEMWB, theme.SIG_BRANCH,
                theme.SIG_FORWARD, theme.BRAND_BLUE]


def narration_shots(script: Script, offset: float = 0.4) -> list[Shot]:
    return [Shot(round(ln.start + offset, 3), ln.scene, f"{ln.id} · «{ln.text}»") for ln in script.lines]


def timeline_png(script: Script, durs: dict[str, float], plan: list[ScenePlan], events: list[float],
                 gain_db: np.ndarray, mix: np.ndarray, sr: int, out: Path, title: str) -> Path:
    from PIL import Image, ImageDraw

    total = plan[-1].end
    W, left, right = 2400, 150, 30
    rows = {"cenas": 60, "eventos": 130, "falas": 170, "ganho": 300, "mix": 470}
    H = 680
    img = Image.new("RGB", (W, H), theme.BG)
    d = ImageDraw.Draw(img)
    f, small, big = _font(18), _font(14), _font(24)
    d.text((left, 14), title, fill=theme.TEXT, font=big)

    def x(t):
        return left + (W - left - right) * t / total

    for name, y in rows.items():
        d.text((12, y + 4), name, fill=theme.TEXT_DIM, font=f)
    for sec in range(0, int(total) + 1, 5):  # grade de 5 s
        d.line([(x(sec), 50), (x(sec), H - 30)], fill=theme.GRID, width=1)
        d.text((x(sec) - 8, H - 26), f"{sec}", fill=theme.TEXT_DIM, font=small)
    for i, p in enumerate(plan):  # cenas
        c = SCENE_COLORS[i % len(SCENE_COLORS)]
        d.rectangle([x(p.start) + 1, rows["cenas"], x(p.end) - 1, rows["cenas"] + 50], outline=c, width=2)
        d.text((x(p.start) + 6, rows["cenas"] + 14), f"{p.number}", fill=c, font=f)
    for t in events:  # eventos da especificação visual
        d.line([(x(t), rows["eventos"]), (x(t), rows["eventos"] + 26)], fill=theme.TEXT_DIM, width=2)
    lane = 0
    for ln in script.lines:  # falas: barra = duração real; traço vermelho = end_by
        dur = durs.get(ln.id)
        if dur is None:
            continue
        y = rows["falas"] + 10 + 48 * lane
        d.rectangle([x(ln.start), y, x(ln.start + dur), y + 34], fill=theme.BRAND_CYAN)
        d.line([(x(ln.end_by), y - 4), (x(ln.end_by), y + 38)], fill=theme.SIG_STALL, width=2)
        d.text((x(ln.start) + 3, y + 8), ln.id, fill=theme.BG, font=small)
        lane = 1 - lane
    # curva de ganho da trilha (dB): faixa 0 a −40
    gy0, gh = rows["ganho"] + 10, 140
    step = max(1, len(gain_db) // (W - left - right))
    g = gain_db[::step]
    ts = np.arange(len(g)) * step / sr
    pts = [(x(t), gy0 + gh * min(1.0, max(0.0, -v / 40))) for t, v in zip(ts, g)]
    d.line(pts, fill=theme.SIG_FORWARD, width=2)
    for db_mark in (0, -10, -20, -30, -40):
        y = gy0 + gh * (-db_mark / 40)
        d.text((left - 46, y - 8), f"{db_mark}", fill=theme.TEXT_DIM, font=small)
    # envoltória da mixagem (pico por coluna)
    my0, mh = rows["mix"] + 60, 55
    mono = np.max(np.abs(mix), axis=1) if mix.ndim == 2 else np.abs(mix)
    cols = W - left - right
    edges = np.linspace(0, len(mono), cols + 1).astype(int)
    for i in range(cols):
        a = float(mono[edges[i]:edges[i + 1]].max()) if edges[i + 1] > edges[i] else 0.0
        d.line([(left + i, my0 - mh * a), (left + i, my0 + mh * a)], fill=theme.ST_MEMWB)
    d.text((left, H - 60), "barra ciano = fala (duração real) · traço vermelho = limite end_by · "
                           "amarelo = ganho da trilha (dB, inclui ducking e fades) · verde = mixagem final",
           fill=theme.TEXT_DIM, font=small)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out)
    return out
