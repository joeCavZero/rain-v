# Guia de produção (Python + Manim)

Como a série é implementada em `./videos`, na raiz do repositório.
**Estado (2026-12-04, implementação do EP01):** infraestrutura,
componentes do EP01, o episódio 01, o manifesto da série e a CLI de
produção existem e estão testados; o EP01 foi renderizado e aguarda a
revisão visual humana (**G4 PENDENTE DE REVISÃO**,
[AUDIT_G4_EP01.md](../AUDIT_G4_EP01.md)). Os episódios 02–07 são só
planejados. Partes marcadas *planejado* abaixo são especificação. Uso:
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
| Fontes | Inter 4.0 (sistema) · JetBrains Mono 2.304 (usuário, `~/.local/share/fonts`) — ambas OFL | ver [visual-style.md §3](visual-style.md#3-tipografia); `produce.py render` recusa o render final com fonte substituta |
| Pillow | 13.0.0 (dependência do Manim) | folha de contato |
| pytest | 9.2.0 | testes de infraestrutura (`videos/tests/`) |

## 2. Organização de `./videos`

Estrutura real (detalhe arquivo a arquivo em
[`videos/README.md`](../../videos/README.md#estrutura)). Itens *planejados*
ainda não existem (não se criam arquivos vazios antecipadamente).

```text
videos/
├── episodes.toml             manifesto: 7 episódios (título, status, G3, G4, módulo/classe)
├── pyproject.toml · requirements.lock · manim.cfg
├── src/rainv/
│   ├── theme.py · layout.py · fonts.py · trace.py
│   ├── components/           componentes reutilizáveis (§3)
│   ├── scenes/               um arquivo por episódio — hoje só ep01_overview.py
│   ├── utils/                timing (Timeline), traces (TracePlayer), rv32, storyboard, text
│   ├── audio/                narração (Piper), trilha original, mixagem, evidências de sincronização
│   └── production/           manifesto, ffprobe/ffmpeg, tempos, folha de contato, relatório
├── tools/
│   ├── produce.py            CLI de produção (§5)
│   ├── check_durations.py · contact_sheet.py · production_report.py · logo_sheet.py
│   ├── trace_tb.v · extract_trace.py · extract_benchmark.py
├── data/                     t1_canonical.json (traço + ROM), t4_benchmark.json (IPC)
├── audio/                    narração (audio.toml + falas WAV preservadas), modelos de voz (ignorados) — §5.1
├── assets/                   planejado — o logotipo do EP01 é vetorial em código (components/brand.py)
├── tests/
├── media/                    saída do Manim + media/timing/ (ignorada pelo Git)
└── renders/                  previews/ e final/ (ignorados pelo Git)
```

Diferenças em relação à proposta anterior deste guia (decisão G3):
`requirements.txt` → `pyproject.toml` + `requirements.lock`; pacote em
`src/rainv/` (layout *src*, instalado com `pip install -e`); episódios em
`src/rainv/scenes/` em vez de `videos/episodes/`; `rainv.timing` e
`rainv.text` passam para `rainv/utils/`.

## 3. Biblioteca de componentes proposta

Os componentes que o EP01 usa estão **implementados** (tabela §3.0); os
demais continuam com a interface planejada das §3.1–3.2, a confirmar
quando o episódio que os usa for implementado. Regras comuns:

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

### 3.0 Implementado (EP01)

| Componente (`rainv.components`) | Interface real | Notas |
| --- | --- | --- |
| `StageBlock(stage, x0, x1)` / `Block(...)` | `.set_active(bool)` (imediato), `.activate()`/`.deactivate()` → anim, `.slot(i, width)`, `.border_flash()`, `.frame`, `.label`, `.lane_stack` | geometria em coordenadas de borda (x0, x1), não largura |
| `InstructionQueue(x0, x1, depth=8)` | `.cell_center(k)`, `.window_outline(n)`, `.set_active/activate/deactivate`, `.cells` | coluna; **não** é subclasse de bloco de estágio |
| `LaneStack(n, x0, x1, y0, y1)` | `.slot(i, width)`, `.centers_y` | L0 em cima |
| `PipelineView()` | `.block(stage)`, `.queue`, `.slot(stage, i, width)`, `.arrows`, `.lane_labels`, `.column_center_x(stage)` | entrada animada pelo episódio (bloco a bloco) |
| `PipelineMiniMap()` | `.boxes`, `.labels`, `.set_lit(stages)` | |
| `DataFlowArrow(start, end, kind)` | `kind` ∈ bus · dependency · forward · control | |
| `InstrToken(text, uid, mode, stage, ghost, dim, highlights)` | `.morph(pos, **mudanças)` (M2), `.appear()` (M1), `.stall_shake()` (M4), `.variant()`, `.text_point()` (M9) | modos neutral · lane · cell · full; `ghost=True` = M10; M5/M6 compostos no episódio |
| `ValueTag(v)` · `BitMask(name, bits)` · `RegisterFile(regs, values)` | `BitMask.set_bits()` (só os bits que mudam), `RegisterFile.write(reg, v)` | |
| `ClockIndicator(c)` · `CycleCounter` · `IllustrativeSeal` | `.tick()` (M7), `.jump_to(c)` (M8), `.set_value(n)` | |
| `VerilogPanel(file, first, last, anchor, highlight)` | `.highlight()`; `read_snippet()` levanta `AnchorError` | lê `src/` em tempo de render |
| `CaptionBand()` | `.add_line(text)`, `.clear()` | ≤ 12 palavras, ≤ 11 u, ≤ 2 linhas |
| `RainVLogo`, `SeriesTitle`, `intro_animations`, `drop(w, h)` | — | logotipo vetorial; cada gota é **um caminho Bézier fechado** (base circular + flancos tangentes; só a ponta é quina). Inspeção: `tools/logo_sheet.py`. **Proposta pendente de aprovação no G4** |
| `rainv.utils.traces.TracePlayer(trace)` | `.state(c)` (`fetch`, `queue`, `exec`, `memwb`, `window`, `uids()`), `.issued(c)`, `.first_blocked_lane(c)`, `.raw_producer(c, lane)`, `.register_writes(c)`, `.instr(uid\|pc)` | modelo conferido contra o traço a cada ciclo (`TraceModelError`) |
| `rainv.utils.timing.Timeline(scene, ep, plan)` | `.at(t)`, `.play(*anims)`, `.wait(s)`, `.scene_block(n)`, `.save()` | quadros exatos; ver §6 |

### 3.0.1 Implementado (EP02)

| Componente | Interface real | Notas |
| --- | --- | --- |
| `fetch.PCRegister(value)` · `fetch.ROMView(rows)` · `fetch.FetchSlots()` | `PCRegister.set_value/set_border/flash`; `ROMView.window_rect(pc)`, `.move_window(win, pc)`, `.row_anchor(pc)`; `FetchSlots.token(lane, text, uid)`, `.appear(tokens)` | vista de busca (PC, ROM com janela de 4 linhas, 4 lanes) |
| `queue.QueueBuffer(head, tail, occupancy)` · `QueueEntry` · `EntryData` | `.fill(entries)`, `.tick(pops, pushes, head, tail, occupancy)`, `.occupied_cells()`, `.window_outline(n)`, `.anatomy(cell, texts, x)` | fila **circular** de 8 células físicas, como no RTL; `tick` recusa push sem 4 vagas, > 4 por ciclo e estado incoerente com o traço. É a forma "linha com ponteiros" de `InstructionQueue` (§3.2) |
| `predictor.CounterFSM(state)` | `.predict()` (só lê o bit 1), `.train(taken)` (arco de `saturate`), `.highlight_arcs(taken)` | 4 estados `00`–`11`; previsão ≠ atualização |
| `predictor.BTBTable(rows, lookup_pcs)` | `.lookup(pc, row)` → (acerto, ícone), `.select(i)`, `.pulse_fields(i)`, `.write_entry(row)` | índice `PC[5:2]`, tag `PC[31:6]`; entrada nunca escrita = "—" |
| `anim.Dim(mob, factor)` · `anim.later(t, anim)` | esmaecer pelas opacidades originais (não preenche retângulos vazados); atraso dentro de um `play` | use `Dim` em vez de `set_opacity` em tabelas e caixas vazadas |
| `rainv.utils.frontend.FrontEndTrace()` | `.slots(c)`, `.entries(c)`, `.pointers(c)`, `.push_pop(c)`, `.counter(c, pc)`, `.btb_row(c, i)`, `.train_events(pc)` | lê `data/t1_frontend.json` (grupos `x_*`); `PROVENANCE` marca observado × derivado |

### 3.0.2 Implementado (EP03)

| Componente | Interface real | Notas |
| --- | --- | --- |
| `decode.DecodeTable(rows, token_x, field_x, label_x)` | `.tokens`, `.cell(lane, f)`, `.text(lane, f)`, `.mark(lane, f)`, `.set_fields(rows)` (troca de ciclo e desfaz as marcas numa animação só), `.anchor(lane, f, side)`, `.values` | uma linha por lane em `layout.lane_y`; "—" = campo que não gera dependência |
| `decode.CompareMatrix(col_x)` | `.boxes[(j, l)]`, `.evaluate(result)` | as 6 comparações `j < l` do `dependency_checker` |
| `decode.MaskColumn(name, bits, x, on_color)` | `.set_bits(bits)`, `.cell_point(lane)`, `.word` | máscara em coluna (bit na altura da lane) com a palavra do RTL no rodapé |
| `decode.PrefixChain(column)` | `.run(ready, consumed)` → (animação, cadeado) | cadeia `consumed[i-1] → consumed[i]` |
| `decode.BinaryFields(fields, meanings, left, y)` · `decode.RegisterReadPorts(x, top)` | `.frames/.bitrows/.names/.meanings`; `.read_arrows(sources)`, `.return_pulses(arrows)`, `.highlight(r)` | campos do tipo R; banco x0…x7 com 8 leituras |
| `InstrToken(mode="decode")` · `QueueBuffer(dest_color=…)` · `VerilogPanel(ligatures=False)` | — | parâmetros novos, padrão inalterado (EP01/EP02 renderizam igual) |
| `rainv.utils.decode_issue.DecodeIssueTrace()` | `.lanes(c)`, `.compare(c)`, `.raw_producer(c, l)`, `.ready(c)`, `.raw_mask(c)`, `.issue_mask(c)`, `.issue_count(c)`, `.ex_pcs(c)`; `bits()`, `prefix()`, `fields()` | lê `data/t1_decode_issue.json`; confere o `issue_unit` em cada ciclo no carregamento |

### 3.0.3 Implementado (EP04)

| Componente | Interface real | Notas |
| --- | --- | --- |
| `execute.alu_shape(w, h)` · `execute.mux_shape(w, h)` | `Polygon` | silhuetas de ALU (chevron) e mux (trapézio) |
| `execute.ExecutionLaneDiagram(labels, dx)` | `.inputs`, `.muxes`, `.alu`, `.result_mux`, `.branch`, `.pulse()` → (ponto, flashes) | anatomia de uma lane (`execution_lane.v`) |
| `execute.ExecuteLanes(headers, …)` | `.fill_tokens/fill_operands/fill_ops/fill_results(lanes)`, `.row(l)`, `.kill(l)` (M5, resultado apagado mas visível), `.tick_out(lanes)` | 4 lanes compactas em `decode.ROW_Y`; resultado "—" sem destino |
| `execute.BranchZoom(...)` | `.compare()`, `.add_target()`, `.contents()` | comparação e somador do alvo |
| `execute.PredictionPanel(names, values, notes)` | `.predicted`, `.actual`, `.divergence`, `.value_box(k)` | previsto tracejado × real sólido × divergência |
| `execute.KillMask(name, bits, x)` | `MaskColumn` + `.write_gates(effective)` | a escrita passa (efetiva) ou termina em barra (anulada) — nada é "desfeito" |
| `execute.LifeCards(items, xs, y)` · `execute.CycleGrid(stages, cycles, col_x, row_y)` | `.reveal(k)`; `.column_frame(c)`, `.cell(c, r, text, kind)`, `.brace(c0, c1, r, text, color)` | estados de uma instrução; estágios × ciclos |
| `rainv.utils.execute.ExecuteTrace()` | `.ex_lanes(c)`, `.prediction(c, l)`, `.kill_mask(c)`, `.effective(c)`, `.penalty(c)`, `.mem_lanes(c)`, `.writes_to(r)`, `.reg(c, r)`; `alu()`, `kill_from()` | lê `data/t1_execute.json`; confere ALU, `wb_sel`, recuperação e escrita em cada ciclo |
| `rainv.utils.forwarding.ForwardingTrace(T1 \| T2)` | `.sources(c)`, `.writers(c, r)`, `.operand(c, l, w)`, `.regfile(c)`, `.bank_writes(c)`, `.dmem(c, a)`, `.load_uses()`, `.superseded_cycles()` | lê `data/t1_forwarding.json` / `t2_forwarding.json`; confere fontes, superação, prioridade, banco e ID/EX em cada ciclo |

Armadilhas encontradas no EP02 (valem para todos os episódios):

- **Nunca nomeie atributos ou métodos de um `VGroup` com nomes do `Mobject`.**
  Exemplos: `depth`, `width`, `height` e `update`. Um `update()` próprio é
  chamado pelo Manim a cada quadro.
- **Fade de troca de cena: um `FadeOut` por objeto.** Em um mesmo `play`,
  um `FadeOut` em grupo e um `FadeOut` de legenda que tenham um membro em
  comum fazem o Manim desmembrar o grupo, e tudo volta à cena.
- **(EP03) JetBrains Mono tem ligaduras de programação** (`!=` → ≠, `<=` → ≤)
  pela feature `calt`, que `Text(disable_ligatures=True)` não desliga. Para
  código como no arquivo, use `VerilogPanel(ligatures=False)` (marcação Pango
  `font_features="calt 0, liga 0"`).
- **(EP03) Não anime o mesmo texto com duas animações no mesmo `play`**
  (p. ex. `CrossFade` e `set_color`): a última vence e o valor novo some.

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
| Render final / prévia | `renders/final/rainv_epNN_final.mp4` · `renders/previews/rainv_epNN_preview.mp4` | `rainv_ep05_final.mp4` |
| Manifesto | entrada `[episodes.NN]` em `videos/episodes.toml` | `[episodes.05]` |

Cada método `scene_NN_*` começa com um comentário
`# Roteiro: episodes/05-hazards-forwarding.md, Cena 5 (00:46–01:06)`.

## 5. Renderização

Sempre por `videos/tools/produce.py` (funciona de qualquer diretório; o
script chama o Manim dentro de `videos/`, onde está o `manim.cfg`). A
série é produzida em **30 fps** (decisão G3, conflito C-01 de
[AUDIT_G3_EP01.md](../AUDIT_G3_EP01.md)).

| Comando | Resultado |
| --- | --- |
| `produce.py list` · `status [NN]` | episódios do manifesto; arquivos gerados; G3/G4 |
| `produce.py doctor` | Python, Manim 0.22.1, FFmpeg, Pillow, fontes oficiais, cenas importáveis, dados válidos — sem instalar nada; ≠ 0 se bloqueado |
| `produce.py preview NN` | 854×480 @ 30 fps → `renders/previews/rainv_epNN_preview.mp4` + validação |
| `produce.py render NN` | 1920×1080 @ 30 fps → `renders/final/rainv_epNN_final.mp4` + validação; recusado com fonte substituta |
| `produce.py validate NN [--preview]` | tempos + MP4 (§6) |
| `produce.py contact-sheet NN [--preview]` | PNG com os quadros dos instantes documentados |
| `produce.py report NN [--preview]` | `_report.md`/`.json` (versões, MP4, validações, G3/G4) — nunca aprova o G4 |
| `produce.py render-all` | renderiza só episódios `implementado` **e** com G3 aprovado; lista os demais com o motivo |
| `produce.py narration NN [--fala ID] [--forcar] [--baixar-voz]` | falas da narração (só as alteradas), encaixe nas janelas, tabela do documento de narração (§5.1) |
| `produce.py audio NN [--preview]` | remixa narração + trilha e junta ao último render, sem renderizar de novo |

Detalhes: o render usa `--disable_caching` (o cache do Manim pula
animações e desalinha a contagem de tempo), `-r W,H --fps 30` (nunca
`-qh`, que força 60 fps), e o MP4 é movido de `media/` para `renders/`.
Código de saída ≠ 0 em qualquer falha; episódio não implementado →
mensagem "não implementado — nada foi renderizado".

### 5.1 Áudio (opcional por episódio)

Um episódio com `audio = "videos/audio/epNN/audio.toml"` no manifesto sai
com narração e trilha. O `audio.toml` é a fonte: cada fala tem `start`
(≥ o evento visual que comenta, registrado em `anchor`) e `end_by` (o
próximo evento que ela não pode atravessar). `produce.py narration NN`
gera só as falas alteradas (Piper, local) e **falha** se alguma não couber.
A correção é simplificar o texto, não acelerar a voz nem mexer nos tempos
das cenas. `render`/`preview` conferem as falas antes de chamar o Manim;
depois mixam (EBU R128, ducking, limitador) e juntam o áudio ao vídeo (AAC
48 kHz). `contact-sheet` gera também `_sync.png` (linha do tempo de
cenas, eventos, falas e ganho da trilha) e `_narration.png` (um quadro por
fala). Detalhes e parâmetros: [`videos/audio/README.md`](../../videos/audio/README.md).

**Motores de TTS (Fase 7).** A voz é escolhida em `[voice]` (`engine`). A
voz da série, escolhida pelo responsável em 2026-12-05, é o **Piper
`pt_BR-cadu-medium`** (voz "R" da
[comparação](narration-voice-comparison.md)); os demais motores são
experimentais:

- `piper`, a voz da série;
- `kokoro`, local;
- `google`, `openai`, `elevenlabs`, `azure`, na nuvem.

Todos passam pelo mesmo léxico (texto por motor), cache por hash, encaixe,
mixagem e validação.

Regras para os motores de nuvem:

- a credencial vem só de variável de ambiente;
- a chamada só acontece com `--permitir-pago`;
- uma credencial ausente gera erro claro, sem nenhuma voz simulada.

Para reduzir a entonação "frase a frase", as falas de uma cena podem formar
um bloco (`block = "B1"`). O bloco é sintetizado de uma vez e cortado nas
pausas, e cada pedaço mantém o `start` e o `end_by` da sua fala.

Antes de trocar de voz:

1. `produce.py voice-samples 01` gera o mesmo trecho em cada candidata;
2. a escolha é humana
   ([comparação](narration-voice-comparison.md));
3. a pronúncia aprovada num motor precisa de nova escuta em outro.

**Pronúncia (convenção permanente):** a marca RAIN-V se pronuncia
**"Rain Five"** em todos os episódios. O léxico da série
(`videos/audio/lexicon.toml`) vale para todo `audio.toml`. Antes de gerar o
render para o G4, rode `produce.py pronunciation NN --asr-python …`: ele gera
amostras, fonemas, transcrição e suspeitas. A tela mostra os nomes dos
estágios; a fala prefere as traduções do léxico ("a busca", "a execução") e
não lê endereços em hexadecimal. O relatório não aprova nada: só a escuta
humana muda um termo para `aprovada`.

## 6. Verificação de duração e legibilidade

- **Tempos exatos**: `rainv.utils.timing.Timeline` posiciona cada evento
  em tempo absoluto do roteiro (`at(t)`), pede ao Manim durações a meio
  quadro das fronteiras (no Manim 0.22.1 uma animação gera
  `len(arange(0, r, 1/fps))` quadros e uma espera estática `int(d·fps)`)
  e grava por cena: início/fim planejado, quadros contados, tempo do
  Manim, fim do conteúdo e eventos atrasados →
  `media/timing/epNN_<W>x<H>.json` (copiado para `renders/`).
- **`tools/check_durations.py`** compara planejado (roteiro) × efetivo
  (quadros) × Manim × MP4 (ffprobe: duração, fps, resolução, quadros
  decodificados) e acusa cena curta/longa/fora de posição, evento
  atrasado, lacuna, sobreposição e total ≠ 90 s (tolerância ± 1 s por
  cena; total exato: 2700 quadros).
- **Legibilidade**: `tools/contact_sheet.py` extrai os quadros logo após
  cada evento da tabela da especificação visual (não em intervalos
  iguais); conferir na prévia 854×480 (proxy para celular). Tamanho
  mínimo de fonte 26 px @1080p.
- **Tempo de leitura**: para cada legenda, `duração_em_tela ≥ max(2 s,
  palavras / 3)` (`rainv.theme.count_words`, `min_caption_seconds`).
- **Densidade**: no máximo 3 blocos destacados e 2 linhas de legenda por
  quadro (`CaptionBand` impõe as 2 linhas; o resto, na folha de contato).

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
5. O traço também grava a ROM (`program`, 64 palavras); o texto das
   instruções na tela vem da desmontagem dessa ROM (`rainv.utils.rv32`),
   não de cópia manual.
6. Dados agregados (IPC do EP01, cena 7): `videos/tools/extract_benchmark.py`
   roda `tests/cpu_program_tb.v` como `scripts/benchmark_cpu.sh` e grava
   `data/t4_benchmark.json`; o episódio calcula `retired / cycles` e
   confere com o texto do roteiro.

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

1. ✅ `rainv.utils` (texto, timing), abertura/encerramento, `PipelineMiniMap`.
2. ✅ `StageBlock`, `LaneStack`, `InstructionQueue` (coluna), `PipelineView`,
   `InstrToken`, `ValueTag`, `BitMask`, `ClockIndicator`, `CycleCounter`,
   `IllustrativeSeal`, `RegisterFile`, `VerilogPanel`, `TracePlayer`.
3. ✅ EP01 implementado e renderizado; **G4 pendente de revisão humana**.
4. ✅ EP02: `QueueBuffer` (fila circular de 8 com `head`/`tail`, em
   `components/queue.py`), `CounterFSM` e `BTBTable` (`components/predictor.py`),
   `PCRegister`/`ROMView`/`FetchSlots` (`components/fetch.py`), `Dim`;
   traço do front-end `data/t1_frontend.json`; **G4 pendente de revisão humana**.
5. ✅ EP03: `DecodeTable`, `CompareMatrix`, `MaskColumn`, `PrefixChain`,
   `BinaryFields`, `RegisterReadPorts` (`components/decode.py`), `DataFlowArrow`
   de dependência; traço `data/t1_decode_issue.json` (tracer `+decode`);
   **G4 pendente de revisão humana**.
5b. ✅ EP04: `ExecutionLaneDiagram`, `ExecuteLanes`, `BranchZoom`, `PredictionPanel`,
   `KillMask`, `LifeCards`, `CycleGrid` (`components/execute.py`); traço
   `data/t1_execute.json` (tracer `+execute`); **G4 pendente de revisão humana**.
5c. ✅ EP05: `HazardGrid`, `ForwardingDatapath`, `OperandMux`, `forward_path`, `strike`
   (`components/forwarding.py`); traços `data/t1_forwarding.json` e `data/t2_forwarding.json`
   (tracer `+forward`); **G4 pendente de revisão humana**.
6. ✅ EP06: `RamBlock`, `MemWBView`, `BypassChain`, `WritebackMux`, `RetireTimeline`
   (`components/memwb.py`); traços `data/t1_memory_writeback.json` e `data/t2_memory_writeback.json`
   (tracer `+memory`); **G4 pendente de revisão humana**.
7. EP07 (reutiliza tudo; quase nenhum componente novo).

### 10.1 Como incluir um novo episódio

1. Revisão G3 do roteiro (`docs/AUDIT_G3_EPNN.md` + especificação visual
   `episodes/NN-slug-visual.md`). Sem G3 aprovado, não há código.
2. Implementar `src/rainv/scenes/epNN_slug.py` (classe `EpNN<Slug>`,
   `CAPTIONS` literal, `Timeline` + `scene_plan("NN")`, dados via
   `TracePlayer`/JSON) e os testes do episódio (modelo: `tests/test_ep01.py`).
3. Em `videos/episodes.toml`: `status = "implementado"`, `g3 = "aprovado"`,
   `module`, `scene_class`, `visual_spec`, `data`.
4. `produce.py preview NN` → revisar → `produce.py render NN` →
   `contact-sheet NN` → `report NN` → `docs/AUDIT_G4_EPNN.md`. O G4 só
   muda no manifesto por decisão humana.
