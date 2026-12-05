"""Logotipo RAIN-V: geometria das gotas (curva contínua, simétrica, sem emendas)."""

import numpy as np
import pytest

from rainv import theme
from rainv.components.brand import RainVLogo, drop


def _curves(shape):
    pts = shape.points
    assert len(pts) % 4 == 0
    return pts.reshape(-1, 4, 3)


def _unit(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-12 else v


@pytest.mark.parametrize("w,h", [(0.33, 0.53), (0.36, 0.57), (1.0, 1.6)])
def test_drop_is_one_closed_path(w, h):
    d = drop(w, h)
    assert len(d.get_subpaths()) == 1  # um só contorno: nada de círculo + triângulo
    c = _curves(d)
    # cada curva começa onde a anterior termina; o caminho fecha na ponta
    assert np.allclose(c[1:, 0], c[:-1, 3], atol=1e-12)
    assert np.allclose(c[0, 0], c[-1, 3], atol=1e-12)
    assert d.width == pytest.approx(w, rel=0.02) and d.height == pytest.approx(h, rel=0.02)


def test_drop_tip_is_the_only_corner():
    """Tangente contínua (G1) em todas as emendas, exceto na ponta."""
    c = _curves(drop(0.33, 0.53))
    tip = c[0, 0]
    corners = []
    for i in range(len(c)):
        nxt = c[(i + 1) % len(c)]
        out_dir = _unit(c[i, 3] - c[i, 2])
        in_dir = _unit(nxt[1] - nxt[0])
        if np.dot(out_dir, in_dir) < 0.9999:
            corners.append(c[i, 3])
    assert len(corners) == 1 and np.allclose(corners[0], tip)
    assert tip[1] == pytest.approx(drop(0.33, 0.53).get_top()[1])  # a ponta é o ponto mais alto
    assert tip[0] == pytest.approx(0.0)


def test_drop_is_symmetric_and_round_at_the_base():
    d = drop(0.33, 0.53)
    pts = np.vstack([d.point_from_proportion(a) for a in np.linspace(0, 1, 400, endpoint=False)])
    mirrored = pts * np.array([-1, 1, 1])
    # cada ponto espelhado está sobre o contorno (distância ao ponto mais próximo)
    dist = np.min(np.linalg.norm(mirrored[:, None, :] - pts[None, :, :], axis=2), axis=1)
    assert dist.max() < 0.004
    # base circular: pontos abaixo do centro do arco estão a ~r do centro
    r = 0.33 / 2
    low = pts[pts[:, 1] < r]
    assert np.allclose(np.linalg.norm(low - np.array([0, r, 0]), axis=1), r, atol=2e-3)


def test_logo_drops_and_traces():
    logo = RainVLogo()
    assert len(logo.drops) == 3 and len(logo.traces) == 3
    tops = [d.get_top()[1] for d in logo.drops]
    assert tops[1] > tops[0] == pytest.approx(tops[2])  # a gota central é a mais alta, como na referência
    assert logo.drops[1].width > logo.drops[0].width
    xs = [d.get_center()[0] for d in logo.drops]
    assert xs[0] == pytest.approx(-xs[2]) and xs[1] == pytest.approx(0.0)
    for d, tr in zip(logo.drops, logo.traces):
        assert d.get_bottom()[1] > tr.get_top()[1]  # gota acima da trilha, sem sobreposição
    colors = {d.get_fill_color().to_hex().upper() for d in logo.drops}
    assert colors == {theme.BRAND_CYAN.upper()}
    assert logo.height < 4.0  # cabe acima do título da cena 1
