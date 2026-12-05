"""Blocos narrativos: várias falas sintetizadas numa só chamada e cortadas nas pausas.

Sintetizar fala a fala reinicia a entonação em cada frase. Num bloco, o
motor lê as frases em sequência (a prosódia de uma prepara a seguinte); depois
o áudio é cortado nas pausas entre as frases e cada pedaço vira o WAV da sua
fala, posicionado no seu ``start`` como antes. A sincronização, as regras de
encaixe e a mixagem não mudam.

Corte (:func:`split`): procura trechos de silêncio (RMS < ``SILENCE_DB`` por
pelo menos ``MIN_GAP`` s); a posição esperada de cada fronteira vem da duração
de cada fala sintetizada SOZINHA pelo mesmo motor (cacheada), escalada para a
duração do bloco; em ordem, toma a pausa mais próxima. Não dá para confiar no
tamanho da pausa: o Kokoro pausa nos dois-pontos tanto quanto no ponto final
(Fase 7). :func:`check` recusa pedaços que destoam da fala isolada. Sem pausas
suficientes ou com corte suspeito, falha: o bloco precisa ser revisto. O
resultado é conferido por escuta e pela transcrição de cada pedaço.
"""

from __future__ import annotations

import numpy as np

SILENCE_DB = -42.0  # dBFS (RMS em 10 ms)
MIN_GAP = 0.09  # s
RATIO_MIN, RATIO_MAX = 0.7, 1.45  # pedaço / fala isolada (escalada) aceitável


class BlockError(ValueError):
    pass


def join(texts: list[str]) -> str:
    """Texto do bloco: as falas em sequência, cada uma terminada por pontuação."""
    out = []
    for t in texts:
        t = t.strip()
        out.append(t if t[-1:] in ".!?…" else t + ".")
    return " ".join(out)


def silences(x: np.ndarray, sr: int, min_gap: float = MIN_GAP, db: float = SILENCE_DB) -> list[tuple[float, float]]:
    """Trechos silenciosos (início, fim) em segundos, excluindo as pontas do arquivo."""
    hop = max(1, int(0.01 * sr))
    n = len(x) // hop
    if n == 0:
        return []
    rms = np.sqrt(np.mean(np.asarray(x[: n * hop], dtype=np.float64).reshape(n, hop) ** 2, axis=1) + 1e-12)
    quiet = 20 * np.log10(rms) < db
    voiced = np.nonzero(~quiet)[0]
    if len(voiced) == 0:
        return []
    first, last = voiced[0], voiced[-1]
    out, i = [], first
    while i <= last:
        if quiet[i]:
            j = i
            while j <= last and quiet[j]:
                j += 1
            if (j - i) * hop / sr >= min_gap:
                out.append((i * hop / sr, j * hop / sr))
            i = j
        else:
            i += 1
    return out


def split(x: np.ndarray, sr: int, texts: list[str], expected: list[float] | None = None) -> list[np.ndarray]:
    """Corta o áudio do bloco em ``len(texts)`` pedaços, um por fala.

    ``expected``: duração de cada fala sintetizada SOZINHA pelo mesmo motor
    (estimativa muito melhor que a proporção de caracteres); as fronteiras
    esperadas são essas durações acumuladas, escaladas para a duração do
    bloco. Para cada fronteira, em ordem, toma a pausa mais próxima.
    """
    if len(texts) == 1:
        return [x]
    gaps = silences(x, sr)
    need = len(texts) - 1
    if len(gaps) < need:
        raise BlockError(f"bloco com {len(texts)} falas, mas só {len(gaps)} pausa(s) detectada(s)")
    if expected is not None and len(expected) != len(texts):
        raise BlockError("expected precisa de uma duração por fala")
    total = len(x) / sr
    weights = np.asarray(expected if expected is not None else [len(t) for t in texts], dtype=float)
    cum = np.cumsum(weights)
    targets = cum[:-1] / cum[-1] * total
    center = [(a + b) / 2 for a, b in gaps]
    cuts, lo = [], 0
    for k, t_exp in enumerate(targets):
        hi = len(gaps) - (need - k - 1)  # deixa pausas para as fronteiras seguintes
        best = min(range(lo, hi), key=lambda g: (abs(center[g] - t_exp), -(gaps[g][1] - gaps[g][0])))
        cuts.append(best)
        lo = best + 1
    bounds = [0] + [int(center[g] * sr) for g in cuts] + [len(x)]
    pieces = [x[a:b] for a, b in zip(bounds, bounds[1:])]
    if expected is not None:
        check(pieces, sr, expected, texts)
    return pieces


def check(pieces: list[np.ndarray], sr: int, expected: list[float], texts: list[str],
          lo: float = RATIO_MIN, hi: float = RATIO_MAX) -> None:
    """Recusa um corte em que algum pedaço destoa da fala isolada (provável corte na pausa errada)."""
    scale = sum(len(p) for p in pieces) / sr / sum(expected)
    for p, e, t in zip(pieces, expected, texts):
        r = len(p) / sr / (e * scale)
        if not lo <= r <= hi:
            raise BlockError(f"corte suspeito em «{t}»: {len(p) / sr:.2f} s no bloco vs {e:.2f} s isolada "
                             f"(razão {r:.2f} fora de {lo}–{hi}); revise o bloco ou separe a fala")
