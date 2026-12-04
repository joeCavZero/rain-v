# Guia de produção (Python + Manim)

Como a série é implementada em `./videos`, na raiz do repositório.
**Estado (2026-12-04, revisão G3):** a infraestrutura existe e foi
verificada (ambiente, tema, fontes, formato de traço, traço T1, testes);
componentes visuais e episódios **ainda não** foram implementados. As
partes marcadas *planejado* abaixo são especificação. Detalhes de uso:
[`videos/README.md`](../../videos/README.md).

## 1. Ferramentas

| Ferramenta | Versão | Observação |
| --- | --- | --- |
| Python | CPython 3.12.3 (Ubuntu 24.04.4) | `requires-python = ">=3.12,<3.13"` em `videos/pyproject.toml` |
| Manim Community Edition | **0.22.1** (versão exata, instalada e importada em `videos/.venv`) | **não** usar ManimGL/`manimlib` (3b1b); APIs diferem. Versões de todas as dependências em `videos/requirements.lock` |
| ManimPango / Pango, pycairo / cairo, PyAV | 0.7.1 / 1.52.1, 1.29.2 / 1.18.0, 19.0.2 | texto, desenho, codificação H.264 |
| FFmpeg / ffprobe | 6.1.1 em `/usr/bin` | verificação de duração |
| LaTeX | **não necessário** | usar `Text`/`MarkupText`/`Code`, nunca `Tex`/`MathTex` (evita dependência de LaTeX) |
| Icarus Verilog | 12.0 (o mesmo dos testes) | extração de traços (`videos/tools/extract_trace.py`) |
| Fontes | Inter (instalada) · JetBrains Mono (**ausente**; fallback DejaVu Sans Mono) | ver [visual-style.md §3](visual-style.md#3-tipografia); render final exige JetBrains Mono |
| pytest | 9.2.0 | testes de infraestrutura (`videos/tests/`) |

## 2. Organização de `./videos`

Estrutura real. Itens *planejados* ainda não existem (não se criam
arquivos vazios antecipadamente).

```text
videos/
├── README.md                 instalação, testes, render, regras de dados
├── pyproject.toml            pacote rainv-videos; manim==0.22.1; pytest==9.2.0 (dev)
├── requirements.lock         pip freeze do ambiente verificado
├── manim.cfg                 1920×1080, 30 fps, fundo #0B1020, media_dir=./media
├── src/rainv/                pacote (instalado em modo editável)
│   ├── __init__.py
│   ├── theme.py              paleta, estágios, tipografia, escalas px→Manim, tempos
│   ├── fonts.py              resolução de fontes com relatório (sem troca silenciosa)
│   ├── trace.py              formato rainv-trace v1: validate(), Trace, MISSING
│   ├── components/           planejado — §3
│   ├── scenes/               planejado — um arquivo por episódio (epNN_slug.py)
│   └── utils/                planejado — timing (cronometragem por cena), texto
├── tools/
│   ├── trace_tb.v            testbench de traço (NÃO vai para tests/)
│   ├── extract_trace.py      roda iverilog/vvp e gera data/*.json (--check-tb)
│   ├── check_durations.py    planejado — ffprobe: 87–93 s por episódio
│   └── contact_sheet.py      planejado — 1 quadro por cena a 854×480
├── data/
│   ├── README.md             regras e especificação do formato de traço
│   └── t1_canonical.json     T1, ciclos 0–18 (RTL 2d61cd6)
├── assets/                   planejado — SVG do logotipo para fundo escuro
├── tests/                    testes de infraestrutura (sem render)
├── media/                    saída do Manim (ignorada pelo Git)
└── renders/                  .mp4 finais (ignorados pelo Git)
```

Diferenças em relação à proposta anterior deste guia (decisão G3):
`requirements.txt` → `pyproject.toml` + `requirements.lock`; pacote em
`src/rainv/` (layout *src*, instalado com `pip install -e`); episódios em
`src/rainv/scenes/` em vez de `videos/episodes/`; `rainv.timing` e
`rainv.text` passam para `rainv/utils/`.

## 3. Biblioteca de componentes proposta

Interfaces planejadas; nenhum componente está implementado. Regras comuns:

- Cada componente é uma subclasse de `VGroup`. Métodos que animam
  **retornam** `Animation`s (o episódio decide quando tocar); métodos
  `set_*` mudam o estado sem animar (para montar o estado inicial).
- **Nenhum valor técnico literal dentro de `components/`.** Componentes
  recebem valores; episódios os leem de `data/*.json` (via `TracePlayer`)
  ou da seção F do roteiro.
- Cores, fontes, tamanhos e tempos só via `rainv.theme` e `rainv.fonts`
  (nunca hex soltos). Durações padrão = convenções M1–M10 de
  [visual-style.md §7.1](visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios).
- Lanes sempre indexadas 0–3 com L0 em cima; máscaras recebidas como
  `[L0, L1, L2, L3]` e exibidas com a lane 3 à esquerda.

### 3.1 Componentes centrais (nomes pedidos no G3 → nome adotado)

Os roteiros já usam os nomes da coluna "Adotado"; o G3 os manteve para não
reescrever sete storyboards.

| Pedido no G3 | Adotado | Responsabilidade | Interface mínima |
| --- | --- | --- | --- |
| PipelineStage | `StageBlock(stage, lanes=4, width=2.4, height=3.0)` | um estágio: nome, cor (de `theme.STAGE_COLORS[stage]`), dimensões, lanes | `.set_active(bool)` / `.activate()` / `.deactivate()` → anim; `.dim()`; `.lane_center(i)` → ponto; `.label` |
| InstructionToken | `InstrToken(uid, mnemonic, operands, pc=None, mode="lane", stage=None)` | uma instrução: identificador estável (`uid`, ex.: PC), mnemônico, operandos, cor do estágio, estado | `.move_to_slot(point, stage)` (M2); `.set_mode("neutral"\|"lane"\|"cell"\|"full"\|"ghost")`; `.stall_shake()` (M4); `.kill()` (M5); `.retire_into(target)` (M6); `.highlight_operand(name)` (M9); estado: `fetched/queued/issued/executing/retiring/retired/killed` |
| PipelineDiagram (estágios e conexões) | `PipelineView(stages=theme.STAGES, show_queue=True)` | organiza os 4 `StageBlock`s + `InstructionQueue` + barramentos na geometria de [01-overview-visual.md §0.1](episodes/01-overview-visual.md#01-vista-do-pipeline-cenas-4-e-5) | `.block(stage)`; `.slot(stage, lane)`; `.build_in(order)` → animações de entrada; `.to_minimap()` → anim (cópia) |
| — (grade ciclos × instruções) | `PipelineDiagram(rows, cycles)` | diagrama de pipeline clássico (EP04 mínimo, EP05, EP07); nome mantido do guia anterior | `.fill(row, cycle, stage)`, `.bubble(row, cycle)`, `.kill(row, cycle)` |
| ClockIndicator | `ClockIndicator(cycle=0)` | ciclo do traço na tela (R-TOP, direita) | `.tick()` → anim M7; `.jump_to(c)` → anim M8; `.set(c)` |
| RegisterBank | `RegisterFile(regs, values)` | subconjunto de registradores arquiteturais (horizontal ou tabela) | `.write(reg, value)` → anim (pisca `ST_MEMWB`, só no tick); `.read(reg)` → destaque; `.set(reg, value)` |
| VerilogSnippet | `VerilogPanel(file, first, last, anchor, highlight=None)` | trecho literal de `src/` lido em tempo de render | falha se `anchor` não estiver no trecho; `.highlight(lines)` → anim (faixa 15%, 0,4 s); `.focus(line)` |
| DataFlowArrow | `DataFlowArrow(start, end, kind)` com `kind` ∈ `bus` · `control` · `forward` · `dependency`; especializações `Bus`, `ControlSignal`, `ForwardArrow` | fluxo de dados/sinais com estilo semântico (4 px `TEXT_DIM`; 2 px tracejado colorido; tracejado `SIG_FORWARD`; sólido `SIG_STALL`) | `.draw()` → anim; `.pulse()`; `.send(ValueTag)` → etiqueta percorre a linha |
| LaneGroup | `LaneStack(n=4)` | quatro lanes em ordem fixa (L0 em cima), com rótulos | `.slot(i)` → ponto; `.label(i)`; `.dim_lanes(ids)` |
| TracePlayer | `TracePlayer(trace: rainv.trace.Trace)` | converte o traço validado em estados por ciclo para as animações | `.state(c)` → `{stage: [uid\|None]*4, "queue": [uid…], "issue_valid": […], ...}` (só a partir de campos presentes; `MISSING` gera erro, nunca valor inventado); `.transitions(c)` → movimentos do tick que encerra `c` |

Base já implementada para o `TracePlayer`: `rainv.trace.Trace`
(`.cycle(n)`, `.get(n, "grupo.campo")`, `MISSING` ≠ `None` ≠ 0).

### 3.2 Demais componentes

| Componente | Representa | API mínima | Usado em |
| --- | --- | --- | --- |
| `SeriesIntro(ep, title)` | abertura padrão (gotas → V) | `.play_in(scene)` | todos |
| `SeriesOutro(summary, next_title)` | encerramento | `.play_in(scene)` | todos |
| `PipelineMiniMap(active)` | 5 caixas com rótulo (Fila mais baixa) | `.set_active(stages)` | todos |
| `IllustrativeSeal()` / `CycleCounter(label="ciclos")` | selo "ilustrativo" e contador genérico | `.set(n)` → anim | 01 (cenas 2–3) e cenas ilustrativas |
| `ValueTag(v)` | valor em trânsito ou resultado | — | 01, 03–06 |
| `BitMask(name, bits)` | máscara de 4 bits (L3…L0) | `.set(bits)` com destaque dos bits que mudam | 01 (`retire_valid`), 03–07 |
| `InstructionQueue(depth=8, orientation="column"\|"row", pointers=False)` | fila (coluna compacta na vista do pipeline; linha com ponteiros nos episódios de fila) | `.push(tokens)`, `.pop(n)`, `.flush()`, `.window()` | 01, 02, 03, 04, 07 |
| `ALUShape(op)` | ALU | `.compute(a, b, result)` | 04 |
| `DataMemory(words)` | RAM | `.store(addr, value, mask)`, `.load(addr)` | 06 |
| `CounterFSM()` | contador saturante 2 bits (4 estados) | `.transition(taken)` | 02, 07 |
| `BTBTable(entries)` | BTB parcial | `.lookup(pc)`, `.insert(pc, target, kind)` | 02, 07 |

`VerilogPanel` lê o trecho **do arquivo em `src/`** pelo intervalo de
linhas, e falha (exceção) se o texto lido não contiver a âncora esperada
(ex.: `"assign consumed[0]"`). Assim, se o RTL mudar, o vídeo não mostra
código desatualizado silenciosamente.

| Uso de `VerilogPanel` | Exemplo |
| --- | --- |
| trecho com âncora | `VerilogPanel("central_processing_unit.v", 293, 294, anchor="assign retire_valid = mem_valid;")` |
| âncora + linha destacada diferente | `VerilogPanel("issue_unit.v", 24, 33, anchor="assign consumed[0]", highlight=[25])` |

## 4. Convenções de nomenclatura

| Item | Convenção | Exemplo |
| --- | --- | --- |
| Arquivo de episódio | `src/rainv/scenes/epNN_slug.py` | `ep05_hazards_forwarding.py` |
| Classe da cena principal | `EpNN<Slug>` | `Ep05HazardsForwarding` |
| Sub-cena (método) | `scene_NN_<nome>()`, numeração igual ao roteiro | `scene_05_load_use()` |
| Componente | `PascalCase`, substantivo | `ForwardArrow` |
| Traço | `data/tN_<programa>.json` | `t2_hazards.json` |
| Render final | `renders/rainv-epNN-<slug>-1080p30.mp4` | `rainv-ep05-hazards-forwarding-1080p30.mp4` |

Cada método `scene_NN_*` começa com um comentário
`# Roteiro: episodes/05-hazards-forwarding.md, Cena 5 (00:46–01:06)`.

## 5. Renderização

Comandos executados **dentro de `videos/`** (o Manim lê o `manim.cfg` da
pasta corrente). A série é produzida em **30 fps** (decisão G3; a versão
anterior deste guia previa 60 fps — ver
[AUDIT_G3_EP01.md](../AUDIT_G3_EP01.md), conflito C-01).

| Modo | Comando | Resolução | Uso |
| --- | --- | --- | --- |
| Prévia rápida | `.venv/bin/manim render -ql src/rainv/scenes/ep01_overview.py Ep01Overview` | 854×480, 15 fps | iteração |
| Intermediária | `.venv/bin/manim render -qm ...` | 1280×720, 30 fps | revisão técnica e de legibilidade |
| Final | `.venv/bin/manim render ...` (sem `-q`: usa o `manim.cfg`) | 1920×1080, 30 fps | entrega |
| Quadro estático | `.venv/bin/manim render -s -ql ...` | 854×480 | contact sheet / miniatura |

`-qh` sozinho força 60 fps (preset do Manim); se usado, sempre
`-qh --fps 30`. Copiar o `.mp4` final para `videos/renders/` com o nome
da §4.

## 6. Verificação de duração e legibilidade

- **Duração**: `ffprobe -v error -show_entries format=duration -of csv=p=0 <arquivo>`
  → 87–93 s. `tools/check_durations.py` (planejado) aplica a todos.
- **Cronometragem por cena**: `rainv.utils.timing` (planejado) registra o
  tempo de início de cada `scene_NN_*` e grava `media/<ep>_timing.json`;
  comparar com os tempos do roteiro e da especificação visual (tolerância
  ± 1 s por cena).
- **Legibilidade**: gerar contact sheet (1 quadro no meio de cada cena) em
  **854×480**; todo texto deve ser legível nessa resolução (proxy para
  celular). Verificar tamanho mínimo de fonte (26 px @1080p).
- **Tempo de leitura**: para cada legenda, `duração_em_tela ≥ max(2 s,
  palavras / 3)` (`rainv.theme.count_words`, `min_caption_seconds`).
- **Densidade**: no máximo 3 blocos destacados e 2 linhas de legenda por
  quadro (checar no contact sheet).

## 7. Obtenção de valores a partir da simulação

1. Os valores dos roteiros estão em [reference-traces.md](reference-traces.md).
2. Para o código Manim, `videos/tools/extract_trace.py` roda
   `videos/tools/trace_tb.v` (versão "chave=valor" do esqueleto de
   [technical-validation.md §3](technical-validation.md#3-extração-de-traços))
   e grava `data/*.json` no formato **rainv-trace v1**, especificado em
   [`videos/data/README.md`](../../videos/data/README.md) (lanes indexadas
   `[L0..L3]`; campo ausente ≠ `null` (X/Z) ≠ 0; unidades; proveniência).
3. O JSON registra o commit do RTL (`git log -1 -- src`), se `src/` estava
   alterado, o simulador e a convenção de amostragem.
4. Conferência: `--check-tb` compara T1 com o cronograma do testbench da
   CPU; `videos/tests/test_data.py` compara `t1_canonical.json` com a
   tabela §1.1 de `reference-traces.md`. Ambos passam (2026-12-04).

## 8. Correspondência roteiro ↔ implementação

- Cada cena do roteiro ↔ um método `scene_NN_*`, mesmo número e nome.
- Texto na tela (legendas **e** rótulos): copiado literalmente do roteiro
  para uma constante `CAPTIONS = {"03a": "...", ...}` no topo do arquivo do
  episódio, chave `<cena><letra>`. O revisor faz `diff` entre o roteiro e
  `CAPTIONS`.
- Forma e tempos: da especificação visual G3 do episódio
  (`episodes/NN-slug-visual.md`).
- Mudança de roteiro → primeiro o `.md` (com aprovação técnica), depois o
  código. Nunca o contrário.
- O cabeçalho de cada arquivo de episódio registra a versão (data/commit)
  do roteiro implementado.

## 9. Git

Regras aplicadas ao `.gitignore` da raiz na revisão G3 (as anteriores
`/target`, `/ideas`, `/librelane/runs` foram preservadas):

```gitignore
# Vídeos (saída do Manim e renders finais)
*.mp4
/videos/media/
/videos/renders/

# Python (ambiente virtual e caches da infraestrutura de vídeos)
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
*.egg-info/
/videos/build/
```

- Versionar: código em `videos/`, `pyproject.toml`, `requirements.lock`,
  `manim.cfg`, `data/*.json` gerados e conferidos, assets pequenos
  necessários ao render. Não versionar: `.mp4`, `media/`, `renders/`,
  `.venv/`, caches, arquivos de fonte.

## 10. Ordem de implementação recomendada

1. `rainv.utils` (texto, timing), `SeriesIntro/Outro`, `PipelineMiniMap`.
2. `StageBlock`, `LaneStack`, `InstructionQueue` (coluna), `PipelineView`,
   `InstrToken`, `ValueTag`, `BitMask`, `ClockIndicator`, `CycleCounter`,
   `IllustrativeSeal`, `RegisterFile`, `VerilogPanel`, `TracePlayer`.
3. EP01 (valida a linguagem visual com o mínimo de componentes).
4. `InstructionQueue` (linha + ponteiros), `CounterFSM`, `BTBTable` → EP02.
5. `DataFlowArrow`/`Bus` → EP03; `ALUShape` → EP04.
6. `ForwardArrow`, `PipelineDiagram` → EP05; `DataMemory` → EP06.
7. EP07 (reutiliza tudo; quase nenhum componente novo).
