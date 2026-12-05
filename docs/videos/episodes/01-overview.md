# EP 01 — RAIN-V: quatro instruções por ciclo

> Duração-alvo: 90 s · Formato: 1920×1080, 30 fps · Narração pt-BR complementar e trilha original ([01-overview-narration.md](01-overview-narration.md); textos da tela inalterados)
> Status: implementado (G1 e G2 em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md); **G3 aprovado** em [AUDIT_G3_EP01.md](../../AUDIT_G3_EP01.md), 2026-12-04; implementação em `videos/src/rainv/scenes/ep01_overview.py`; **G4 PENDENTE DE REVISÃO** em [AUDIT_G4_EP01.md](../../AUDIT_G4_EP01.md)) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)
> Especificação visual (regiões, tipografia, sequência, aceitação): [01-overview-visual.md](01-overview-visual.md)

## A. Objetivo didático

Ao final, o espectador consegue:

1. Dizer que o RAIN-V é uma CPU **RISC-V (RV32I)** **superescalar 4-wide
   in-order**: até 4 instruções por ciclo em cada estágio, sempre em ordem.
2. Nomear os estágios **Fetch → Fila → Decode/Issue → Execute →
   Memory/Writeback** e a função de cada um em uma frase.
3. Explicar que "superescalar" **não** significa "fora de ordem": quando uma
   instrução precisa esperar, as seguintes também esperam.
4. Entender IPC como "instruções concluídas por ciclo" e que ele depende do
   programa.

## B. Pré-requisitos

- Instrução assembly, registrador, ciclo de clock.
- Nenhum episódio anterior.

## C. Conceitos técnicos

Processador escalar × superescalar; pipeline; lanes; ordem de programa
(in-order); aposentadoria; IPC. Verilog: apenas a ideia de que cada bloco
do diagrama é um módulo (`central_processing_unit` instancia os demais).

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/central_processing_unit.v` | 1–26 | — | descrição dos estágios e da política in-order |
| `src/central_processing_unit.v` | 293–294 | `retire_valid`, `retire_pc`, `mem_valid` | aposentadoria = saída de MEM/WB |
| `src/front_end.v` | 82, 141–153 | `advance_words(3'd4)`, `DECODE` | 4 por ciclo no fetch e 4 decoders |
| `src/execution_unit.v` | 47–65 | `LANE[0..3]` | 4 lanes idênticas |
| `src/issue_unit.v` | 24–31 | `consumed` | emissão em prefixo (in-order) |
| `tests/central_processing_unit_tb.v` | 31 | `at(3, 4'b1111, ...)` | 4 aposentadorias no ciclo 3 |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Objetivo:** identidade da série.
- **Visual:** `SeriesIntro`: três gotas ciano caem e formam o "V"; título.
- **Movimento/transições:** padrão da série ([visual-style.md §8](../visual-style.md#8-abertura-e-encerramento-padrão)).
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 01 · Quatro instruções por ciclo"
- **Verilog:** nenhum.
- **Sinais/valores:** nenhum.
- **Relação com o RTL:** —
- **Notas Manim:** componente `SeriesIntro(1, "Quatro instruções por ciclo")`.

### Cena 2 — Uma instrução por vez (00:04–00:14, 10 s)
- **Objetivo:** estabelecer o limite de uma CPU escalar.
- **Visual:** à esquerda, lista assembly com 4 linhas (`addi x1, x0, 1` …
  `addi x4, x0, 4`). À direita, um único bloco "CPU" com uma faixa. Tokens
  entram um por vez; um contador genérico "ciclos: N" (sob o bloco) conta
  1, 2, 3, 4.
- **Movimento/transições:** cada token atravessa o bloco em 1,5 s; o
  contador tica a cada token.
- **Texto na tela (exato):**
  > "Uma CPU escalar conclui no máximo 1 instrução por ciclo."
  > Rótulos: "CPU" · contador "ciclos: 0" … "ciclos: 4" · selo "ilustrativo"
- **Verilog:** nenhum.
- **Sinais/valores:** instruções de 0x00–0x0C de T1.
- **Relação com o RTL:** contraste conceitual (o RAIN-V não é escalar).
- **Notas Manim:** `InstrToken` em modo **neutro** (`addi x1`, sem cor de
  estágio: a CPU genérica não tem estágios); fundo `BG`. Cena
  ilustrativa: selo "ilustrativo" (26 px) e contador genérico, não o
  `ClockIndicator` usado nas cenas de traço. A legenda entra com o 3º token
  (7,5 s); sequência completa em [01-overview-visual.md](01-overview-visual.md), Cena 2.

### Cena 3 — Quatro lanes (00:14–00:26, 12 s)
- **Objetivo:** apresentar o paralelismo 4-wide e a noção de lane.
- **Visual:** o bloco "CPU" se divide em 4 faixas rotuladas L0–L3 (de cima
  para baixo). Os mesmos 4 tokens se reposicionam, um por faixa, e
  atravessam **juntos**; o contador avança só 1 ciclo.
- **Movimento/transições:** `Transform` do bloco único em `LaneStack(4)`;
  tokens deslizam juntos em 1,5 s.
- **Texto na tela (exato):**
  > "O RAIN-V é superescalar 4-wide: até 4 instruções por ciclo."
  > "L0 é sempre a mais antiga."
  > Rótulos: "L0", "L1", "L2", "L3" · contador "ciclos: 0" → "ciclos: 1" · selo "ilustrativo"
- **Verilog:** nenhum.
- **Sinais/valores:** L0 = `addi x1`, L1 = `addi x2`, L2 = `addi x3`, L3 = `addi x4`.
- **Relação com o RTL:** convenção de lanes (lane 0 = mais antiga) em todo o RTL.
- **Notas Manim:** a segunda legenda entra 5 s depois da primeira (16,1 s
  e 21,1 s). Legenda 1 encurtada no G3 (13 → 10 palavras; "lado a lado"
  é mostrado pelas lanes). O contador volta a "ciclos: 0" antes da divisão.

### Cena 4 — O pipeline (00:26–00:44, 18 s)
- **Objetivo:** apresentar os estágios e suas cores (mapa persistente da série).
- **Visual:** construção da esquerda para a direita de 4 `StageBlock`s com
  4 lanes finas e da **Fila** (coluna estreita de 8 células, sem lanes —
  não é estágio): **Fetch** (ciano) → **Fila** (azul) →
  **Decode/Issue** (violeta) → **Execute** (laranja) → **Memory/Writeback**
  (verde). Sob cada bloco, uma legenda curta aparece quando o bloco acende.
- **Movimento/transições:** cada bloco entra com `FadeIn` + escala em 0,5 s,
  intervalo de 3 s entre blocos; ao final as legendas saem e uma **cópia**
  do conjunto encolhe para virar o `PipelineMiniMap` no canto superior
  esquerdo (1 s); o diagrama permanece para a cena 5.
- **Texto na tela (exato):** (uma legenda por bloco, sob o bloco)
  > Fetch: "busca 4 instruções"
  > Fila: "guarda até 8"
  > Decode/Issue: "decodifica e decide quem pode ir"
  > Execute: "calcula e resolve desvios"
  > Memory/Writeback: "acessa memória e grava registradores"
  > Rótulos dos blocos: "Fetch", "Fila", "Decode/Issue", "Execute", "Memory/Writeback" · lanes "L0"…"L3" · mini-mapa "Fetch", "Fila", "Decode/Issue", "Execute", "Mem/WB"
- **Verilog:** nenhum (código só a partir da cena 5).
- **Sinais/valores:** nenhum.
- **Relação com o RTL:** `front_end` (Fetch + fila + decoders),
  bloco ID/IS de `central_processing_unit.v`, `execution_unit`,
  `memory_subsystem_4wide` + `writeback_unit`.
- **Notas Manim:** este é o diagrama-base reutilizado em todos os episódios
  (`PipelineView`); geometria e quebras de linha das legendas em
  [01-overview-visual.md §0.1](01-overview-visual.md#01-vista-do-pipeline-cenas-4-e-5).

### Cena 5 — Quatro aposentadorias no mesmo ciclo (00:44–01:02, 18 s)
- **Objetivo:** mostrar o grupo independente atravessando o pipeline e
  concluindo junto.
- **Visual:** diagrama da cena 4 em tamanho cheio + `ClockIndicator`. Os 4
  tokens `addi` percorrem: ciclo 0 Fetch → ciclo 1 Decode/Issue → ciclo 2
  Execute (cada token mostra o resultado 1, 2, 3, 4) → ciclo 3
  Memory/Writeback. No ciclo 3 um `BitMask` `retire_valid = 1111` acende;
  na borda que **encerra** o ciclo 3 (relógio → 4) um `RegisterFile`
  reduzido (x1–x4, antes 0) recebe 1, 2, 3, 4 simultaneamente. As demais
  instruções de T1 presentes em cada ciclo aparecem como fantasmas
  (contorno, sem texto). Na faixa inferior direita, `VerilogPanel` com 2 linhas.
- **Movimento/transições:** ticks em 46,4 / 49,4 / 52,4 / 57,9 s (o ciclo 0
  dura 1,8 s; os ciclos 1–3 têm pausas explicativas); no tick que encerra o
  ciclo 3, as 4 células do banco piscam em verde juntas.
- **Texto na tela (exato):**
  > "Ciclo 3: as quatro instruções terminam juntas."
  > "Terminar = aposentar: o resultado vira estado da CPU."
  > Rótulos: "ciclo 0" … "ciclo 4" · "Janela" · "x1" "x2" "x3" "x4" · `retire_valid` · "L3…L0" · `central_processing_unit.v:293-294`
- **Verilog:** `central_processing_unit.v:293-294`
  ```verilog
  assign retire_valid = mem_valid;
  assign retire_pc = mem_pc;
  ```
- **Sinais/valores:** T1 ciclos 0–3 (e o estado do ciclo 4 após o último
  tick); `retire_valid = 1111`, `retire_pc = {0x0C, 0x08, 0x04, 0x00}`;
  x1=1, x2=2, x3=3, x4=4 (antes: 0, reset em `register_bank.v:35-37`).
  Fantasmas por ciclo: tabela em [01-overview-visual.md](01-overview-visual.md), Cena 5.
- **Relação com o RTL:** cronograma verificado em
  `tests/central_processing_unit_tb.v`, linha 31.
- **Notas Manim:** no RTL, a janela de Decode/Issue **é** a cabeça da fila:
  os tokens entram na Fila na borda que encerra o ciclo 0 e, no ciclo 1,
  são decodificados ali mesmo. Mostrar o token entrando na Fila e, no
  ciclo 1, o contorno da janela envolvendo-o enquanto Decode/Issue acende.

### Cena 6 — Em ordem, sempre (01:02–01:14, 12 s)
- **Objetivo:** diferenciar superescalar in-order de out-of-order.
- **Visual:** bloco Decode/Issue em destaque com a janela do ciclo 2 de T1:
  L0 `add x5,x1,x2`, L1 `add x6,x5,x3`, L2 `add x7,x6,x4`, L3 `beq x0,x0,0x24`.
  Seta de dependência L0→L1 (x5). L0 recebe ✓ (vai sair); L1 recebe
  cadeado vermelho; L2 e L3 ficam esmaecidas com o rótulo "esperam". No
  tick que encerra o ciclo 2, L0 vai para Execute e as demais sobem uma
  lane, em ordem (janela do ciclo 3).
- **Movimento/transições:** seta de dependência desenhada (0,8 s);
  ✓, cadeado com tremor e "esperam" (grupo de 1,3 s); tick: L0 sai (0,7 s).
  Nenhum token se move antes do tick (regra de passagem do clock).
- **Texto na tela (exato):**
  > "Se uma instrução precisa esperar, as seguintes esperam também."
  > "Sem ultrapassagens: isso é execução em ordem (in-order)."
  > Rótulos: "Janela" · "L0"…"L3" · "esperam" · "ciclo 2" → "ciclo 3"
- **Verilog:** nenhum (detalhado no EP03).
- **Sinais/valores:** `issue_valid = 0001` (mostrar só como "1 de 4 sai");
  `raw_group = 0110` (só a dependência L0→L1 é desenhada); ciclo 3:
  janela 14 18 1C 20, Execute L0 = 10.
- **Relação com o RTL:** `issue_unit.v` 24–31 (cadeia `consumed`).
- **Notas Manim:** usar `BitMask` apenas no EP03; aqui só ícones. O relógio
  salta de 4 (fim da cena 5) para 2 sem tique (convenção M8).

### Cena 7 — IPC depende do programa (01:14–01:25, 11 s)
- **Objetivo:** introduzir IPC com números de origem identificada.
- **Visual:** duas barras horizontais: `independent` 3,73 e `raw_chain`
  0,99, com eixo de 0 a 4 e linha tracejada em 4 ("máximo teórico"). Nota
  de rodapé com a origem.
- **Movimento/transições:** barras crescem em 1 s cada.
- **Texto na tela (exato):**
  > "IPC = instruções concluídas por ciclo. O máximo do RAIN-V é 4."
  > "Instruções independentes: 3,73 · Cadeia de dependências: 0,99"
  > Rodapé (26 px): "Simulação RTL dos programas de teste do repositório (scripts/benchmark_cpu.sh)."
  > Rótulos: `independent`, `raw_chain`, "3,73", "0,99", eixo "0" "1" "2" "3" "4", "máximo teórico"
- **Verilog:** nenhum.
- **Sinais/valores:** independent: 194 instr. / 52 ciclos; raw_chain: 131
  instr. / 132 ciclos (T4).
- **Relação com o RTL:** contadores `perf_retired`, `perf_cycles`.
- **Notas Manim:** números com vírgula decimal (pt-BR).

### Cena 8 — Encerramento (01:25–01:30, 5 s)
- **Objetivo:** fechar e apontar o próximo episódio.
- **Visual:** `SeriesOutro`; mini-mapa com todos os estágios acesos.
- **Texto na tela (exato):**
  > "4 lanes · 4 estágios · sempre em ordem"
  > "Próximo: Fetch — buscar 4 e prever o caminho"
- **Verilog:** nenhum.
- **Sinais/valores:** nenhum.
- **Relação com o RTL:** —
- **Notas Manim:** `SeriesOutro`.

Soma: 4 + 10 + 12 + 18 + 18 + 12 + 11 + 5 = **90 s**.

## F. Exemplo de execução

T1 (programa canônico), ciclos 0–3 — [reference-traces.md §1.1](../reference-traces.md#11-tabela-ciclo-a-ciclo):

| Ciclo | Fetch | Decode/Issue | Execute | Memory/Writeback |
| --- | --- | --- | --- | --- |
| 0 | 0x00–0x0C | — | — | — |
| 1 | 0x10–0x1C | 0x00–0x0C, `issue_valid = 1111` | — | — |
| 2 | 0x20–0x2C | 0x10 … | 0x00–0x0C → 1, 2, 3, 4 | — |
| 3 | parado (menos de 4 vagas na fila) | 0x14 … | 0x10 | 0x00–0x0C, `retire_valid = 1111` |

Estado após o ciclo 3: x1=1, x2=2, x3=3, x4=4.

## G. Critérios de validação

- [ ] As 4 instruções da cena 5 aposentam no **ciclo 3** (não 4, não 5) —
      `tests/central_processing_unit_tb.v:31`.
- [ ] Os estágios são exatamente 4 + fila; MEM e WB aparecem como **um**
      bloco ([pipeline.md §2](../../architecture/pipeline.md#2-estágios-e-fronteiras)).
- [ ] Nenhuma menção a out-of-order como característica do RAIN-V.
- [ ] Na cena 6, somente L0 sai — `issue_valid = 0001` no ciclo 2 de T1.
- [ ] IPCs = 3,73 e 0,99, com o rodapé de origem.
- [ ] L0 em cima em todos os quadros.
- [ ] O banco x1–x4 muda só no tick que encerra o ciclo 3 (relógio → 4);
      `retire_valid = 1111` só com o relógio em 3 — `register_bank.v:34-42`.
- [ ] Cada fantasma da cena 5 corresponde a uma instrução do traço no
      ciclo mostrado — `videos/data/t1_canonical.json`.

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 **ilustrativa** (CPU escalar genérica; contador genérico, selo "ilustrativo") · 3 **ilustrativa** (4 lanes; selo) · 4 estrutural · 5 traço T1 c0–3 · 6 traço T1 c2 · 7 dados T4 (simulação RTL) · 8 encerramento.
- **Cria:** `SeriesIntro`, `SeriesOutro`, `PipelineMiniMap`, `PipelineView`,
  `StageBlock`, `LaneStack`, `InstructionQueue` (coluna compacta, sem
  ponteiros), `InstrToken` (modos neutro, lane, célula, completo,
  fantasma), `ValueTag`, `BitMask`, `RegisterFile` (versão mínima),
  `ClockIndicator`, `CycleCounter` (contador genérico), `IllustrativeSeal`,
  `VerilogPanel` (versão mínima), `TracePlayer` (leitura de
  `videos/data/t1_canonical.json`).
- **Reutilizado por:** todos os episódios (diagrama da cena 4 é a base
  visual da série).
- **Risco:** cena 4 com 5 legendas — só a legenda do bloco recém-aceso em
  opacidade total (as anteriores a 30%; todas saem em 41 s).
- **Especificação visual G3:** [01-overview-visual.md](01-overview-visual.md)
  (regiões, geometria, tipografia, sequência com tempos absolutos,
  estados inicial/final e critérios de aceitação por cena).
