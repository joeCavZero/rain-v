# Guia de produção (Python + Manim)

Como a série será implementada **em etapa futura**, em `./videos` na raiz
do repositório. Nada disto existe ainda; este documento é a especificação.

## 1. Ferramentas

| Ferramenta | Versão | Observação |
| --- | --- | --- |
| Python | 3.12 (disponível no ambiente analisado: 3.12.3) | |
| Manim Community Edition | ⚠ a fixar na criação de `videos/requirements.txt` (não instalado no ambiente analisado) | **não** usar ManimGL (3b1b); APIs diferem |
| FFmpeg / ffprobe | disponível em `/usr/bin` | render e verificação de duração |
| LaTeX | **não necessário** | usar `Text`/`MarkupText`/`Code`, nunca `Tex`/`MathTex` (evita dependência de LaTeX) |
| Icarus Verilog | o mesmo dos testes | extração de traços |
| Fontes | Inter, JetBrains Mono | instalar no sistema; registrar fallback (ver [visual-style.md §3](visual-style.md#3-tipografia)) |

## 2. Organização proposta de `./videos`

```text
videos/
├── README.md                    # como instalar, renderizar e validar
├── requirements.txt             # manim==<versão fixa>
├── manim.cfg                    # configuração padrão (fundo, fps, resolução)
├── rainv/                       # pacote de componentes reutilizáveis
│   ├── __init__.py
│   ├── theme.py                 # paleta, fontes, tamanhos (de visual-style.md)
│   ├── timing.py                # utilitários de cronometragem por cena
│   ├── trace.py                 # leitura de traços JSON (data/)
│   ├── text.py                  # Caption, Title, Label, Mono
│   └── components/
│       ├── series.py            # SeriesIntro, SeriesOutro, PipelineMiniMap
│       ├── stage.py             # StageBlock, LaneStack
│       ├── instruction.py       # InstrToken, BitMask
│       ├── queue.py             # InstructionQueue (8 entradas, head/tail, janela)
│       ├── regfile.py           # RegisterFile
│       ├── alu.py               # ALUShape
│       ├── memory.py            # DataMemory (palavras + bytes)
│       ├── predictor.py         # CounterFSM (2 bits), BTBTable
│       ├── wires.py             # Bus, ControlSignal, ForwardArrow, ValueTag
│       ├── code.py              # VerilogPanel (destaque de linhas)
│       ├── clock.py             # ClockIndicator, CycleCounter
│       └── pipeline_diagram.py  # PipelineDiagram (ciclos × instruções)
├── data/                        # traços extraídos da simulação (versionados)
│   ├── t1_canonical.json
│   ├── t2_hazards.json
│   └── README.md                # commit do RTL, comando de geração
├── tools/
│   ├── trace_tb.v               # testbench de traço (NÃO vai para tests/)
│   ├── extract_trace.py         # roda iverilog/vvp e gera data/*.json
│   ├── check_durations.py       # ffprobe: 90 s ± 3 s por episódio
│   └── contact_sheet.py         # extrai 1 quadro por cena para revisão
├── episodes/
│   ├── ep01_overview.py
│   ├── ep02_fetch.py
│   ├── ep03_decode_issue.py
│   ├── ep04_execution.py
│   ├── ep05_hazards_forwarding.py
│   ├── ep06_memory_writeback.py
│   └── ep07_full_execution.py
├── media/                       # saída do Manim (ignorada pelo Git)
└── renders/                     # .mp4 finais (ignorados pelo Git)
```

## 3. Biblioteca de componentes proposta

Cada componente é uma subclasse de `VGroup` com animações expostas como
métodos que **retornam** `Animation`s (o episódio decide quando tocar).

| Componente | Representa | API mínima | Usado em |
| --- | --- | --- | --- |
| `SeriesIntro(ep, title)` | abertura padrão (gotas → V) | `.play_in(scene)` | todos |
| `SeriesOutro(summary, next_title)` | encerramento | `.play_in(scene)` | todos |
| `PipelineMiniMap(active)` | 5 estágios em miniatura | `.set_active(stage)` | todos |
| `StageBlock(stage, label, lanes=4)` | bloco de estágio | `.activate()`, `.dim()`, `.lane(i)` | 01–07 |
| `LaneStack(n=4)` | faixas L0–L3 | `.slot(i)` | 01, 03, 04, 06, 07 |
| `InstrToken(pc, asm, short)` | instrução | `.move_to_stage(stage)`, `.kill()`, `.stall_shake()` | todos |
| `BitMask(name, bits)` | máscara de 4 bits (L3…L0) | `.set(bits)` com destaque dos bits que mudam | 03–07 |
| `InstructionQueue(depth=8)` | fila circular | `.push(tokens)`, `.pop(n)`, `.flush()`, `.window()` | 02, 03, 04, 07 |
| `RegisterFile(regs)` | banco (subconjunto) | `.write(r, v)`, `.read(r)` | 03, 05, 06 |
| `ALUShape(op)` | ALU | `.compute(a, b, result)` | 04 |
| `DataMemory(words)` | RAM | `.store(addr, value, mask)`, `.load(addr)` | 06 |
| `CounterFSM()` | contador saturante 2 bits (4 estados) | `.transition(taken)` | 02, 07 |
| `BTBTable(entries)` | BTB parcial | `.lookup(pc)`, `.insert(pc, target, kind)` | 02, 07 |
| `Bus(start, end)` / `ValueTag(v)` | barramento e valor em trânsito | `.send(value)` | 03–06 |
| `ControlSignal(name, color)` | linha de controle | `.pulse()` | 02, 04, 05 |
| `ForwardArrow(src, dst, value)` | forwarding | `.draw()` (tracejado amarelo + pulso) | 05, 07 |
| `VerilogPanel(file, first, last, anchor, highlight=None)` | trecho de RTL | `.highlight(lines)`, `.focus(line)`; `anchor` = texto que **deve** existir no trecho (verificação), `highlight` = linhas destacadas (independente da âncora) | 01–07 |
| `ClockIndicator()` / `CycleCounter()` | relógio e ciclo | `.tick()`, `.set(c)` | 02–07 |
| `PipelineDiagram(rows, cycles)` | diagrama de pipeline | `.fill(row, cycle, stage)`, `.bubble()`, `.kill()` | 04 (mínimo), 05, 07 |

Regras:

- **Nenhum valor técnico literal dentro de `components/`.** Componentes
  recebem valores; episódios os leem de `data/*.json` ou da seção F do
  roteiro.
- Cores, fontes e tamanhos só via `rainv.theme` (nunca hex soltos em
  episódios).
- `VerilogPanel` lê o trecho **do arquivo em `src/`** pelo intervalo de
  linhas, e falha (exceção) se o texto lido não contiver uma âncora
  esperada (ex.: `"assign consumed[0]"`). Assim, se o RTL mudar, o vídeo
  não mostra código desatualizado silenciosamente.

## 4. Convenções de nomenclatura

| Item | Convenção | Exemplo |
| --- | --- | --- |
| Arquivo de episódio | `epNN_slug.py` | `ep05_hazards_forwarding.py` |
| Classe da cena principal | `EpNN<Slug>` | `Ep05HazardsForwarding` |
| Sub-cena (método) | `scene_NN_<nome>()`, numeração igual ao roteiro | `scene_05_load_use()` |
| Componente | `PascalCase`, substantivo | `ForwardArrow` |
| Traço | `tN_<programa>.json` | `t2_hazards.json` |
| Render final | `rainv-epNN-<slug>-1080p60.mp4` | `rainv-ep05-hazards-forwarding-1080p60.mp4` |

Cada método `scene_NN_*` começa com um comentário
`# Roteiro: episodes/05-hazards-forwarding.md, Cena 5 (00:46–01:06)`.

## 5. Renderização

| Modo | Comando | Resolução | Uso |
| --- | --- | --- | --- |
| Rascunho | `manim -ql episodes/ep03_decode_issue.py Ep03DecodeIssue` | 854×480, 15 fps | iteração rápida |
| Revisão | `manim -qm ...` | 1280×720, 30 fps | revisão técnica e de legibilidade |
| Final | `manim -qh ...` | 1920×1080, 60 fps | entrega |
| Quadro estático | `manim -s -qh ...` | 1920×1080 | contact sheet / miniatura |

`manim.cfg`: `background_color = #0B1020`, `frame_rate = 60` no final.
Copiar o `.mp4` final para `videos/renders/` com o nome da §4.

## 6. Verificação de duração e legibilidade

- **Duração**: `ffprobe -v error -show_entries format=duration -of csv=p=0 <arquivo>`
  → 87–93 s. `tools/check_durations.py` aplica a todos.
- **Cronometragem por cena**: `rainv.timing` registra o tempo de início de
  cada `scene_NN_*` e grava `media/<ep>_timing.json`; comparar com os tempos
  do roteiro (tolerância ± 1 s por cena).
- **Legibilidade**: gerar contact sheet (1 quadro no meio de cada cena) em
  **854×480**; todo texto deve ser legível nessa resolução (proxy para
  celular). Verificar tamanho mínimo de fonte (26 px @1080p).
- **Tempo de leitura**: para cada legenda, `duração_em_tela ≥ max(2 s,
  palavras / 3)`.
- **Densidade**: no máximo 3 blocos destacados e 2 linhas de legenda por
  quadro (checar no contact sheet).

## 7. Obtenção de valores a partir da simulação

1. Os valores dos roteiros já estão em [reference-traces.md](reference-traces.md).
2. Para o código Manim, gerar `data/*.json` com o procedimento de
   [technical-validation.md §3](technical-validation.md#3-extração-de-traços):
   o tracer imprime, por ciclo, os sinais do glossário de
   [rtl-reference.md §3](../architecture/rtl-reference.md#3-glossário-de-sinais-usados-nos-vídeos);
   `extract_trace.py` converte em JSON (`{"cycle": n, "fetch_pc": ..., "window": [...], ...}`).
3. O JSON registra o hash do commit do RTL e os parâmetros da CPU.
4. Episódios consultam o JSON por ciclo; um teste simples
   (`tools/extract_trace.py --check`) compara o JSON com as tabelas de
   `reference-traces.md` antes do render final.

## 8. Correspondência roteiro ↔ implementação

- Cada cena do roteiro ↔ um método `scene_NN_*`, mesmo número e nome.
- Texto na tela: copiado literalmente do roteiro para uma constante
  `CAPTIONS = {"03a": "...", ...}` no topo do arquivo do episódio, chave
  `<cena><letra>`. O revisor faz `diff` entre o roteiro e `CAPTIONS`.
- Mudança de roteiro → primeiro o `.md` (com aprovação técnica), depois o
  código. Nunca o contrário.
- O cabeçalho de cada arquivo de episódio registra a versão (data/commit)
  do roteiro implementado.

## 9. Git

- O `.gitignore` atual contém apenas `/target`, `/ideas` e
  `/librelane/runs`; **não há regra para `.mp4`** nem para a saída do Manim.
- Alteração necessária (a aplicar na etapa de implementação, **não feita
  agora**):

```gitignore
# Vídeos (saída do Manim e renders finais)
*.mp4
/videos/media/
/videos/renders/
__pycache__/
```

- Versionar: código em `videos/`, `data/*.json`, imagens estáticas
  pequenas usadas como asset. Não versionar: `.mp4`, `media/`, cache.

## 10. Ordem de implementação recomendada

1. `theme.py`, `text.py`, `SeriesIntro/Outro`, `PipelineMiniMap`.
2. `StageBlock`, `InstrToken`, `BitMask`, `ClockIndicator`, `VerilogPanel`.
3. EP01 (valida a linguagem visual com o mínimo de componentes).
4. `InstructionQueue`, `CounterFSM`, `BTBTable` → EP02.
5. `RegisterFile`, `Bus`, `ValueTag` → EP03; `ALUShape` → EP04.
6. `ForwardArrow`, `PipelineDiagram` → EP05; `DataMemory` → EP06.
7. EP07 (reutiliza tudo; quase nenhum componente novo).
