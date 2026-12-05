"""Links relativos (arquivo e âncora) dos Markdown do repositório (docs/ e videos/)."""

import re
import unicodedata

import pytest

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")


def slug(heading: str) -> str:
    """Âncora no estilo do GitHub."""
    h = re.sub(r"[`*]", "", heading.strip()).lower()
    h = "".join(c for c in h if c.isalnum() or c in " -_" or unicodedata.category(c) == "Mn")
    return h.replace(" ", "-")


def anchors(path):
    text = path.read_text(encoding="utf-8")
    text = re.sub(r"```.*?```", "", text, flags=re.S)
    seen, out = {}, set()
    for m in re.finditer(r"^#{1,6} (.+)$", text, re.M):
        s = slug(m.group(1))
        n = seen.get(s, 0)
        out.add(s if n == 0 else f"{s}-{n}")
        seen[s] = n + 1
    return out


def markdown_files(repo):
    files = list((repo / "docs").rglob("*.md")) + [p for p in (repo / "videos").rglob("*.md") if ".venv" not in p.parts]
    return sorted(files)


def test_relative_links_resolve(repo_dir):
    broken = []
    for f in markdown_files(repo_dir):
        text = re.sub(r"```.*?```", "", f.read_text(encoding="utf-8"), flags=re.S)
        for target in LINK.findall(text):
            if re.match(r"[a-z]+:", target):
                continue  # http(s), mailto
            path, _, anchor = target.partition("#")
            dest = (f.parent / path).resolve() if path else f
            if not dest.exists():
                broken.append(f"{f.relative_to(repo_dir)}: {target} (arquivo)")
            elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
                broken.append(f"{f.relative_to(repo_dir)}: {target} (âncora)")
    assert not broken, "\n".join(broken)


@pytest.mark.parametrize("heading,expected", [
    ("3. Biblioteca de componentes (proposta)", "3-biblioteca-de-componentes-proposta"),
    ("1.1 Tabela ciclo a ciclo", "11-tabela-ciclo-a-ciclo"),
    ("§7.1 Convenções M1–M10", "71-convenções-m1m10"),
])
def test_slug(heading, expected):
    assert slug(heading) == expected
