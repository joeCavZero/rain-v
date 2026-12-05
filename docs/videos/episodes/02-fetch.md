# EP 02 — Fetch: buscar 4 e prever o caminho

> Duração-alvo: 90 s · Formato: 1920×1080, 30 fps · Narração pt-BR opcional e complementar ([02-fetch-narration.md](02-fetch-narration.md))
> Status: **implementado** (G1 e G2 em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md); G3 em [AUDIT_G3_EP02.md](../../AUDIT_G3_EP02.md), 2026-12-04; G4 pendente em [AUDIT_G4_EP02.md](../../AUDIT_G4_EP02.md)) · RTL: commit `2d61cd6`
> Especificação visual: [02-fetch-visual.md](02-fetch-visual.md) · Dados: `videos/data/t1_frontend.json`

## A. Objetivo didático

1. O PC seleciona **4 palavras consecutivas** da ROM por ciclo; sem desvio
   previsto, o próximo PC é **PC + 16**.
2. As instruções buscadas entram numa **fila de 8 entradas** (com PC e
   previsão); o fetch só busca quando há **4 entradas livres**.
3. O fetch **prevê** desvios antes de executá-los: o **BTB** diz *se é
   desvio e para onde*; o **contador de 2 bits** diz *se costuma ser tomado*.
4. Um desvio previsto tomado **corta o grupo** e o PC salta para o alvo —
   sem bolha quando a previsão acerta.

## B. Pré-requisitos

- EP01 (estágios, lanes).
- Noção de desvio condicional (`blt`) e de laço.

## C. Conceitos técnicos

Program counter; memória de instruções (ROM, Harvard); fetch
superescalar; fila FIFO e backpressure; predição dinâmica de desvios;
Branch Target Buffer; contador saturante de 2 bits (bimodal); treinamento
na resolução. Verilog: registrador com prioridade (`if/else if`), `assign`
combinacional.

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/program_counter.v` | 10–14 | `value`, `redirect`, `enable` | PC: redirect > +16 |
| `src/instruction_fetch.v` | 22–31 | `instructions`, `valid` | 4 leituras combinacionais |
| `src/instruction_queue.v` | 38, 50–57, 73–84 | `can_push`, `occupancy`, `head_*` | fila, janela, backpressure |
| `src/branch_control.v` | 131–156, 191–196, 199–218 | `slot_taken`, `first_taken`, `keep_slots`, `pc_load` | previsão, corte do grupo, próximo PC, treino |
| `src/branch_predictor.v` | 50–59, 64–73, 92–97 | `counters`, `saturate` | contadores de 2 bits, reset em `01` |
| `src/branch_target_buffer.v` | 59–75 | `hit`, `target`, `kind` | consulta com tag completa |
| `src/front_end.v` | 116–123 | `push_data`, `pop_count` | entrada de 97 bits; consumo |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Objetivo / Visual / Movimento:** `SeriesIntro`; mini-mapa com **Fetch** aceso.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 02 · Fetch: buscar 4 e prever o caminho"
  > Rótulos: mini-mapa "Fetch", "Fila", "Decode/Issue", "Execute", "Mem/WB"
- **Verilog / Sinais:** nenhum.
- **Relação com o RTL:** —
- **Notas Manim:** `SeriesIntro(2, ...)`.

### Cena 2 — PC e ROM (00:04–00:16, 12 s)
- **Objetivo:** mostrar a busca de 4 palavras e o PC + 16.
- **Visual:** à esquerda, registrador `PC = 0x00`; ao centro, ROM vertical
  com endereços 0x00…0x34 e o assembly de T1 ao lado. Um retângulo ciano
  envolve 0x00–0x0C; quatro tokens saem da ROM. O PC passa a `0x10` e o
  retângulo desce 4 linhas. Painel de código à direita.
- **Movimento/transições:** retângulo desliza 0,6 s; contador do PC rola
  como odômetro; tique do relógio a cada borda (ciclos 0, 1, 2).
- **Texto na tela (exato):**
  > "A cada ciclo, o PC seleciona 4 instruções consecutivas."
  > "Sem desvio previsto: próximo PC = PC + 16."
  > Rótulos: "PC" · "ROM" · "Fetch" · lanes "L0"…"L3" · "+16" · relógio "ciclo 0" … "ciclo 2"
- **Verilog:** `program_counter.v:10-14`
  ```verilog
  always @(posedge clk) begin
      if (reset) value <= 32'b0;
      else if (redirect) value <= redirect_target;
      else if (enable) value <= value + {27'b0,advance_words,2'b00};
  end
  ```
  Destacar a linha `else if (enable)` nesta cena; `redirect` fica para a cena 6.
- **Sinais/valores:** `fetch_pc` = 0x00, 0x10, 0x20 nos ciclos 0, 1, 2.
- **Relação com o RTL:** `advance_words = 4` (`front_end.v:82`) → +16 bytes.
- **Notas Manim:** `VerilogPanel("src/program_counter.v", 10, 14, anchor="else if (redirect)")`.

### Cena 3 — A fila e o backpressure (00:16–00:30, 14 s)
- **Objetivo:** mostrar que o fetch alimenta uma fila e para quando não há vagas.
- **Visual:** `InstructionQueue(8)` horizontal à direita da ROM. Ciclos 0–3:
  grupos de 4 tokens entram pelo `tail`; Decode/Issue (esmaecido) retira
  pelo `head` (4 no ciclo 1, 1 no ciclo 2, 1 no ciclo 3). Contador de
  ocupação: 0 → 4 → 4 → 7. No ciclo 3, o PC (0x30) fica vermelho com um
  cadeado: só há 1 vaga.
- **Movimento/transições:** push 0,6 s; pop 0,4 s; cadeado com tremor.
- **Texto na tela (exato):**
  > "Cada entrada guarda a instrução, PC e previsão feita no Fetch."
  > "Ciclo 3: só 1 vaga. Um grupo precisa de 4 — Fetch espera."
  > Rótulos: "Fila" · índices "0"…"7" · "head" · "tail" · "ocupação: 0" … "ocupação: 7" · "vagas: 8" … "vagas: 1" · "Decode/Issue" · "instrução" · "PC" · "previsão" · relógio "ciclo 0" … "ciclo 3"
- **Verilog:** `instruction_queue.v:38`
  ```verilog
  assign can_push = (DEPTH - occupancy) >= 4;
  ```
- **Sinais/valores:** ocupação (início do ciclo) 0, 4, 4, 7; `fetch_enable` 1, 1, 1, 0.
- **Relação com o RTL:** `fetch_enable = fetch_ready && !stall && !buffer_flush`
  (`branch_control.v:192`), `fetch_ready = can_push`.
- **Notas Manim:** a entrada de 97 bits pode ser sugerida com 3 faixas no
  token (instr · PC · previsão) só na primeira aparição.

### Cena 4 — O problema dos desvios (00:30–00:42, 12 s)
- **Objetivo:** motivar a predição.
- **Visual:** a ROM destaca `0x30 blt x10, x11, L` (L = 0x2C). Duas setas
  saem de 0x30: uma para 0x34 ("não tomado") e uma curva rosa para 0x2C
  ("tomado"), com "?" no meio. À direita, o mini-pipeline mostra que o
  `blt` só chega a Execute pelo menos 2 ciclos depois de ser buscado.
- **Movimento/transições:** setas desenhadas 0,8 s; "?" pulsa.
- **Texto na tela (exato):**
  > "Depois de 0x30, buscar 0x34 ou voltar para 0x2C?"
  > "O desvio só é resolvido em Execute. O Fetch precisa adivinhar antes."
  > Rótulos: "não tomado" · "tomado" · "?" · "Fetch" · "Fila" · "Decode/Issue" · "Execute" · "ciclo n" · "n + 1" · "n + 2" · "≥ 2 ciclos"
- **Verilog:** nenhum.
- **Sinais/valores:** —
- **Relação com o RTL:** resolução em EX (`resolve_*` vêm do ID/EX, `central_processing_unit.v:102-107`).
- **Notas Manim:** setas na cor `SIG_BRANCH`.

### Cena 5 — BTB e contador de 2 bits (00:42–00:58, 16 s)
- **Objetivo:** explicar as duas tabelas e como combinam.
- **Visual:** dois painéis. Esquerda: `BTBTable` com 16 linhas (mostrar
  índices 11–14, um por slot consultado; G3), colunas `válido · tag · alvo · tipo`; entrada 12 =
  `1 · 0 · 0x2C · condicional`. Direita: `CounterFSM` com 4 estados em
  linha `00 · 01 · 10 · 11` (rótulos "forte NT", "fraco NT", "fraco T",
  "forte T"); estados `10` e `11` sombreados como "prevê tomado". O
  marcador sai de `01` e vai para `10` com a etiqueta "tomado".
  Abaixo, a expressão combinada.
- **Movimento/transições:** consulta: PC 0x30 → índice `PC[5:2] = 12`
  (seta) → linha acende; FSM: transição 0,8 s.
- **Texto na tela (exato):**
  > "BTB: este PC é um desvio? Para onde ele vai?"
  > "Contador de 2 bits: ele costuma ser tomado?"
  > "Previsto tomado = acerto no BTB E (contador ≥ 10 ou salto incondicional)."
  > Rótulos: "BTB" · "16 entradas" · "índice" · "válido" · "tag" · "alvo" · "tipo" · "condicional" · "acerto" · "índice = PC[5:2]" · "tag = PC[31:6]" · "Contador de 2 bits" · "64 contadores" · "índice = PC[7:2]" · "forte NT" · "fraco NT" · "fraco T" · "forte T" · "prevê tomado" · "tomado" · "não tomado" · "contador 12" · "estado após o ciclo 9"
- **Verilog:** `branch_control.v:133-134`
  ```verilog
  assign slot_taken[g] = (ENABLE != 0) && fetch_valid[g] && btb_hit[g] &&
                         ((btb_kind[g*2 +: 2] == KIND_COND) ? bp_taken[g] : 1'b1);
  ```
- **Sinais/valores:** BTB: 16 entradas, índice `PC[5:2]`, tag `PC[31:6]`;
  preditor: 64 contadores, índice `PC[7:2]`, reset em `01`.
- **Relação com o RTL:** `branch_target_buffer.v:59-75`, `branch_predictor.v:50-73`.
- **Notas Manim:** as consultas acontecem para os 4 slots em paralelo —
  mostrar 4 setas finas e só uma acendendo.

### Cena 6 — Seguindo a previsão (00:58–01:14, 16 s)
- **Objetivo:** mostrar o corte do grupo e o salto sem bolha (T1, ciclos 10–12).
- **Visual:** ROM + fila + relógio. Ciclo 10: PC = 0x2C; slots 0x2C, 0x30,
  0x34, 0x38 consultados; slot 1 (0x30) acende rosa; 0x34 e 0x38 ficam
  cinza com ✕ ("não entram"); 0x2C e 0x30 entram na fila; PC ← 0x2C (seta
  rosa de volta). Repetir rapidamente ciclos 11 e 12. No ciclo 12, a
  janela (4 primeiras da fila) mostra `0x30 · 0x2C · 0x30` com contorno azul.
- **Movimento/transições:** ciclo 10 em 6 s, ciclos 11–12 em 3 s cada.
- **Texto na tela (exato):**
  > "O grupo é cortado no primeiro desvio previsto tomado."
  > "O PC salta direto para o alvo: 0x2C."
  > "Ciclo 12: a próxima volta já está na fila — sem bolha."
  > Rótulos: "não entram" · "push" · "L3…L0" · "Janela" · relógio "ciclo 10" … "ciclo 12" · e os da cena 3
- **Verilog:** `branch_control.v:193-196`
  ```verilog
  assign pc_load       = buffer_flush || (fetch_enable && (|first_taken));
  assign pc_load_value = external_redirect ? external_redirect_target :
                         mispredict        ? recovery_target :
                                             predicted_fetch_target;
  ```
  Destacar `fetch_enable && (|first_taken)` e `predicted_fetch_target`.
- **Sinais/valores:** ciclos 10–12: `fetch_pc = 0x2C`, slots empurrados
  `0011`, `fetch_predicted_taken = 0010`; ciclo 12: janela `30 2C 30`.
- **Relação com o RTL:** `keep_slots` (`branch_control.v:144-147`);
  verificado em `tests/central_processing_unit_tb.v:69-72`.
- **Notas Manim:** máscara `0011` com legenda L3…L0 na primeira aparição.

### Cena 7 — Aprender com o resultado (01:14–01:25, 11 s)
- **Objetivo:** mostrar treinamento e que erros existem (gancho para EP04).
- **Visual:** `CounterFSM` sozinho, com linha do tempo embaixo: ciclo 9
  "tomado, previsto NT ✗" (01→10, BTB[12] preenchido); ciclo 13 "tomado,
  previsto T ✓" (10→11); ciclo 14 "não tomado, previsto T ✗" (11→10).
- **Movimento/transições:** cada evento 3 s; ✗ em vermelho, ✓ em verde.
- **Texto na tela (exato):**
  > "Resolvido em Execute, treina o contador; se tomado, também o BTB."
  > "Quando a previsão erra, a CPU corrige o caminho (EP 04)."
  > Rótulos: "fim do ciclo 9" · "fim do ciclo 13" · "fim do ciclo 14" · "real: tomado" · "real: não tomado" · "previsto: tomado" · "previsto: não tomado" · "BTB[12] ← 0x2C" · e os estados da cena 5
- **Verilog:** nenhum.
- **Sinais/valores:** contador 12: `01` (ciclos 0–9) → `10` (10–13) → `11` (14) → `10` (15–18) — [reference-traces §1.3](../reference-traces.md#13-estado-do-preditor-e-do-btb-para-o-blt-pc-0x30).
- **Relação com o RTL:** `branch_control.v:199-218`; `branch_predictor.v:50-59`.
- **Notas Manim:** reutiliza a FSM da cena 5.

### Cena 8 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "PC + 16 · fila de 8 · prever o caminho"
  > "Próximo: Decode e Issue — quem pode ir agora?"
- **Notas Manim:** `SeriesOutro`.

Soma: 4 + 12 + 14 + 12 + 16 + 16 + 11 + 5 = **90 s**.

## F. Exemplo de execução

T1 — [reference-traces.md §1.1 e §1.3](../reference-traces.md#1-programa-canônico-t1).

| Ciclo | `fetch_pc` | Slots que entram na fila | Ocupação | Próximo PC | Motivo |
| --- | --- | --- | --- | --- | --- |
| 0 | 0x00 | 0x00–0x0C | 0 | 0x10 | sequencial |
| 1 | 0x10 | 0x10–0x1C | 4 | 0x20 | sequencial |
| 2 | 0x20 | 0x20–0x2C | 4 | 0x30 | sequencial |
| 3 | 0x30 | nenhum | 7 | 0x30 | < 4 vagas |
| 10 | 0x2C | 0x2C, 0x30 | 0 | 0x2C | 0x30 previsto tomado (contador `10`, BTB[12] = 0x2C) |
| 11 | 0x2C | 0x2C, 0x30 | 2 | 0x2C | idem |
| 12 | 0x2C | 0x2C, 0x30 | 3 | 0x2C | idem; janela = `30 2C 30` |

## G. Critérios de validação

- [ ] PC + 16 por grupo (não + 4) — `front_end.v:82`, `program_counter.v:13`.
- [ ] Fila de **8** entradas; condição de push = **≥ 4 livres** — `instruction_queue.v:38`.
- [ ] Ocupações 0, 4, 4, 7 nos ciclos 0–3 e fetch parado no ciclo 3 (traço T1).
- [ ] Índices: preditor `PC[7:2]`, BTB `PC[5:2]` com tag `PC[31:6]`; para 0x30 ambos = 12.
- [ ] Reset do contador em `01`; previsão = bit 1 do contador.
- [ ] JAL/JALR com hit no BTB previstos tomados sem consultar contador (expressão da cena 5).
- [ ] Ciclo 12: janela `30 2C 30` (`tests/central_processing_unit_tb.v:69-72`).
- [ ] Nenhuma menção a histórico global, gshare, RAS ou "2 níveis".

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 traço T1 c0–2 · 3 traço T1 c0–3 · 4 estrutural (sem ciclos; "pelo menos 2 ciclos" é regra do RTL) · 5 estrutural + estado T1 após c9 (BTB[12], contador) · 6 traço T1 c10–12 · 7 traço T1 §1.3 (c9, c13, c14) · 8 encerramento.
- **Cria:** `InstructionQueue`, `BTBTable`, `CounterFSM`, `ControlSignal`, `BitMask`.
- **Reutiliza:** `StageBlock`, `InstrToken`, `ClockIndicator`, `VerilogPanel`, `PipelineMiniMap`.
- **Reutilizado por:** EP03 (fila/janela), EP04 (recuperação: PC ← alvo correto), EP07 (laço previsto).
- **G3 (2026-12-04):** textos das cenas 3, 6, 7 e 8 revisados (B-14, B-15 e
  fidelidade do treino do BTB); detalhes em [AUDIT_G3_EP02.md](../../AUDIT_G3_EP02.md) §C.
- **Risco:** cena 5 densa — mostrar BTB e FSM em sequência (BTB 0:42–0:50, FSM 0:50–0:58) se o contact sheet ficar carregado.
