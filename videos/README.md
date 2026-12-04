# `videos/` — infraestrutura Python/Manim da série RAIN-V

Código que vai produzir os sete vídeos de 90 s descritos em
[`docs/videos/`](../docs/videos/README.md). **Estado (2026-12-04):** só a
infraestrutura existe (tema, fontes, formato de traço, extração do traço
T1 e testes). **Nenhuma cena nem componente visual foi implementado e
nenhum vídeo foi renderizado.**

A especificação é a documentação; este código a segue:

| Pergunta | Onde está a resposta |
| --- | --- |
| O que cada episódio mostra, com que texto e em que tempo | `docs/videos/episodes/NN-*.md` (roteiro/storyboard) |
| Como o EP01 é desenhado (regiões, tipografia, sequência) | [`docs/videos/episodes/01-overview-visual.md`](../docs/videos/episodes/01-overview-visual.md) |
| Cores, fontes, tamanhos, movimento | [`docs/videos/visual-style.md`](../docs/videos/visual-style.md) → `src/rainv/theme.py` |
| Componentes, nomes, render, verificação | [`docs/videos/production-guide.md`](../docs/videos/production-guide.md) |
| Valores da CPU | traços em `data/` e [`docs/videos/reference-traces.md`](../docs/videos/reference-traces.md) |
| Portões de revisão | [`docs/agents/README.md`](../docs/agents/README.md), [`docs/AUDIT_G3_EP01.md`](../docs/AUDIT_G3_EP01.md) |

Mudança de conteúdo começa sempre pelo `.md` (com revisão), nunca pelo código.

## Estrutura

```text
videos/
├── README.md            este arquivo
├── pyproject.toml       pacote rainv-videos; manim==0.22.1, pytest==9.2.0 (dev)
├── requirements.lock    versões exatas instaladas (pip freeze)
├── manim.cfg            1920×1080, 16:9, 30 fps, fundo #0B1020, media_dir=./media
├── src/rainv/
│   ├── __init__.py
│   ├── theme.py         paleta, estágios, tipografia, escalas, tempos (de visual-style.md)
│   ├── fonts.py         resolução Inter / JetBrains Mono (+ fallback declarado)
│   └── trace.py         formato rainv-trace v1: validate(), Trace, MISSING, mask_str()
├── tools/
│   ├── trace_tb.v       testbench de TRAÇO (não é teste do RTL; não vai para tests/)
│   └── extract_trace.py simula src/*.v com Icarus e gera data/*.json
├── data/
│   ├── README.md        regras e especificação do formato de traço
│   └── t1_canonical.json  T1, ciclos 0–18, RTL 2d61cd6 (gerado, conferido)
├── tests/               testes de infraestrutura (sem render)
├── media/               saída do Manim (criada pelo Manim; ignorada pelo Git)
└── renders/             .mp4 finais (ignorados pelo Git)
```

Pastas previstas no [production-guide.md §2](../docs/videos/production-guide.md#2-organização-de-videos)
e **ainda não criadas** (sem arquivos vazios): `src/rainv/components/`,
`src/rainv/scenes/` (um arquivo por episódio), `src/rainv/utils/`,
`assets/`, e as ferramentas `check_durations.py` e `contact_sheet.py`.

## Dependências

| Item | Versão verificada | Observação |
| --- | --- | --- |
| Ubuntu | 24.04.4 LTS | |
| CPython | 3.12.3 | `requires-python = ">=3.12,<3.13"` |
| Manim Community | **0.22.1** (exata) | não confundir com ManimGL/`manimlib` |
| ManimPango / Pango | 0.7.1 / 1.52.1 | texto (`Text`, `MarkupText`) |
| pycairo / cairo | 1.29.2 / 1.18.0 | |
| PyAV | 19.0.2 | codificação (H.264) |
| FFmpeg / ffprobe | 6.1.1 (`/usr/bin`) | verificação de duração |
| Icarus Verilog | 12.0 | só para `tools/extract_trace.py` |
| LaTeX | não necessário | usar `Text`/`MarkupText`/`Code`, nunca `Tex`/`MathTex` |

Pacotes de sistema (Ubuntu/Debian) usados para compilar `pycairo` e
`ManimPango`: `python3-venv python3-dev pkg-config libcairo2-dev libpango1.0-dev ffmpeg`.

### Fontes

| Papel | Fonte oficial | Situação nesta máquina | Fallback documentado |
| --- | --- | --- | --- |
| Texto | **Inter** (OFL) | instalada (`fonts-inter` 4.0) | sans-serif do sistema |
| Código, valores, PCs | **JetBrains Mono** (OFL) | **ausente** | **DejaVu Sans Mono** (instalada) |

- Instalar a oficial (recomendado antes do render final):
  `sudo apt install fonts-jetbrains-mono` (Ubuntu ≥ 22.04) ou instalar os
  `.ttf` da versão OFL em `~/.local/share/fonts` e rodar `fc-cache -f`.
- Arquivos de fonte **não** são versionados neste repositório.
- `python -m rainv.fonts` mostra qual família será usada e se é fallback.
  `tests/test_environment.py::test_mono_font_official` fica **SKIPPED**
  (com o motivo) enquanto a oficial faltar. Prévia com o fallback é
  aceitável; as duas fontes têm avanço de 0,60 em, então a diagramação
  não muda.

## Instalação

```sh
cd videos
python3 -m venv .venv                      # ambiente local, nada global
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.lock # versões exatas verificadas
.venv/bin/pip install -e . --no-deps       # pacote rainv (editável)
.venv/bin/python -c "import manim, rainv; print(manim.__version__)"   # 0.22.1
```

Alternativa sem o lock: `.venv/bin/pip install -e ".[dev]"`.

## Testes

```sh
cd videos
.venv/bin/python -m pytest          # infraestrutura; nenhum render
```

Cobrem: importação do pacote, tema = `visual-style.md` (nenhuma cor sem
origem), conversões px→Manim, regras de leitura, Manim 0.22.1 da
Community, dependências fixadas, FFmpeg/ffprobe, H.264 no PyAV, fontes,
`manim.cfg` lido pelo próprio Manim, `.gitignore`, validação do formato de
traço (ausente ≠ `null` ≠ 0, ordem das lanes) e `data/t1_canonical.json`
contra o testbench da CPU e contra a tabela de `reference-traces.md`.

## Renderização (futura — nada foi renderizado ainda)

Execute **dentro de `videos/`** (o Manim lê o `manim.cfg` da pasta
corrente). Arquivos e classes seguem o
[production-guide.md §4](../docs/videos/production-guide.md#4-convenções-de-nomenclatura).

| Modo | Comando | Saída |
| --- | --- | --- |
| Prévia rápida | `.venv/bin/manim render -ql src/rainv/scenes/ep01_overview.py Ep01Overview` | 854×480, 15 fps |
| Intermediária (revisão) | `.venv/bin/manim render -qm src/rainv/scenes/ep01_overview.py Ep01Overview` | 1280×720, 30 fps |
| Final | `.venv/bin/manim render src/rainv/scenes/ep01_overview.py Ep01Overview` | 1920×1080, 30 fps (padrão do `manim.cfg`) |
| Quadro estático | `.venv/bin/manim render -s -ql ...` | PNG do último quadro |

**Não use `-qh` sozinho:** o preset do Manim força 60 fps. Se precisar,
`-qh --fps 30`. O `.mp4` final é copiado para `renders/` como
`rainv-epNN-<slug>-1080p30.mp4`. Duração: `ffprobe -v error
-show_entries format=duration -of csv=p=0 <arquivo>` → 87–93 s.

## Episódios

Um arquivo por episódio em `src/rainv/scenes/epNN_<slug>.py`, classe
`EpNN<Slug>`, um método `scene_NN_<nome>()` por cena do roteiro, textos em
`CAPTIONS` copiados literalmente do roteiro. Só episódios com status
`aprovado` (G3) podem ser implementados — hoje apenas o **EP01**
([AUDIT_G3_EP01.md](../docs/AUDIT_G3_EP01.md)).

## Dados de simulação

Regras completas em [`data/README.md`](data/README.md). Em resumo: só
traços gerados por `tools/extract_trace.py`, com proveniência (commit do
RTL, simulador, amostragem), validados por `rainv.trace.validate` e
conferidos com uma fonte independente. Nunca editar à mão nem completar
valores. Componentes não contêm valores técnicos literais; episódios leem
o JSON.
