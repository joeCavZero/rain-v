"""Resolução das fontes da identidade visual (visual-style.md §3).

Regra G3: a substituição de fonte nunca é silenciosa. ``resolve_fonts()``
informa qual família será usada e se é a oficial ou o fallback
documentado; o render final deve registrar esse resultado.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from rainv import theme


_GENERIC_ALIASES = frozenset({"sans-serif", "serif", "monospace"})


@dataclass(frozen=True)
class FontChoice:
    role: str  # "sans" ou "mono"
    preferred: str
    used: str | None  # None = nem a oficial nem o fallback estão instalados
    is_fallback: bool


@lru_cache(maxsize=1)
def available_families() -> frozenset[str]:
    """Famílias visíveis para o Pango (o mesmo motor de texto do Manim)."""
    import manimpango

    return frozenset(manimpango.list_fonts())


def _choose(role: str, preferred: str, fallback: str) -> FontChoice:
    fams = available_families()
    if preferred in fams:
        return FontChoice(role, preferred, preferred, False)
    # "sans-serif" é um alias do fontconfig (não aparece na lista), sempre resolvível.
    if fallback in fams or fallback in _GENERIC_ALIASES:
        return FontChoice(role, preferred, fallback, True)
    return FontChoice(role, preferred, None, True)


def resolve_fonts() -> dict[str, FontChoice]:
    return {
        "sans": _choose("sans", theme.FONT_SANS, theme.FONT_SANS_FALLBACK),
        "mono": _choose("mono", theme.FONT_MONO, theme.FONT_MONO_FALLBACK),
    }


def font_family(role: str) -> str:
    """Família a usar em ``Text(font=...)``; erro se nada estiver instalado."""
    choice = resolve_fonts()[role]
    if choice.used is None:
        raise RuntimeError(
            f"Fonte '{choice.preferred}' e fallback ausentes; ver videos/README.md (Fontes)."
        )
    return choice.used


def report() -> str:
    lines = []
    for choice in resolve_fonts().values():
        status = "oficial" if not choice.is_fallback else "FALLBACK"
        lines.append(f"{choice.role}: {choice.used or 'AUSENTE'} ({status}; preferida: {choice.preferred})")
    return "\n".join(lines)


if __name__ == "__main__":  # python -m rainv.fonts
    print(report())
