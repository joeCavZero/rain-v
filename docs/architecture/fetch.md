# Fetch: PC, busca 4-wide, predição e fila de instruções

## 1. Propósito

Manter a fila de instruções abastecida com grupos de até 4 instruções por
ciclo, seguindo **o caminho previsto** do programa: sequencial (PC + 16) ou o
alvo de um desvio previsto tomado.

## 2. Entradas e saídas principais (`front_end`)

| Sinal | Dir. | Significado |
| --- | --- | --- |
| `pc` | out | PC do grupo sendo buscado (exposto como `fetch_pc` na CPU) |
| `issue_count`, `stall` | in | quantas entradas a emissão consumiu; `stall` retém a janela |
| `resolve_*` | in | resultado real dos desvios em EX (vem do registrador ID/EX) |
| `decoded_*` | out | janela de 4 instruções decodificadas, com PC e previsão |
| `branch_mispredict`, `branch_mispredict_target`, `branch_kill_mask` | out | recuperação de previsão errada |
| `fetch_predicted_redirect` | out | o fetch deste ciclo seguiu um alvo previsto |

## 3. Componentes e comportamento

### 3.1 Program counter (`program_counter.v`)

```verilog
always @(posedge clk) begin
    if (reset) value <= 32'b0;
    else if (redirect) value <= redirect_target;              // pc_load
    else if (enable) value <= value + {27'b0,advance_words,2'b00};  // +16
end
```

`redirect` (= `pc_load` do `branch_control`) tem prioridade: é usado tanto
para o alvo previsto quanto para o PC correto após mispredict.

### 3.2 ROM 4-wide (`instruction_fetch.v`)

Leitura **combinacional** de 4 palavras consecutivas: `rom[(pc>>2)+i]`,
`i = 0..3`. `valid[i] = 0` além do fim da ROM ou com PC desalinhado. A ROM é
inicializada com NOPs (`0x00000013`) e carregada por `$readmemh`.

### 3.3 Predição no fetch (`branch_control.v`, `branch_predictor.v`, `branch_target_buffer.v`)

Para cada slot `i` (PC = `fetch_pc + 4i`), no mesmo ciclo:

- **BTB** (16 entradas, mapeamento direto, índice `PC[5:2]`, tag completa
  `PC[31:6]`): diz se o PC é um desvio conhecido (`hit`), seu **alvo** e
  seu **tipo** (`kind`: 0 condicional, 1 JAL, 2 JALR).
- **Preditor bimodal** (64 contadores de 2 bits, índice `PC[7:2]`, sem tag):
  diz a **direção** de desvios condicionais. Estados `00` fortemente NT,
  `01` fracamente NT, `10` fracamente T, `11` fortemente T; previsão =
  bit 1. Reset: todos em `01`.

```verilog
// branch_control.v, 133-134
assign slot_taken[g] = (ENABLE != 0) && fetch_valid[g] && btb_hit[g] &&
                       ((btb_kind[g*2 +: 2] == KIND_COND) ? bp_taken[g] : 1'b1);
```

O **primeiro** slot previsto tomado (`first_taken`, one-hot) encerra o
grupo: os slots seguintes não entram na fila (`keep_slots`) e o próximo PC
é o alvo do BTB (`pc_load = 1`, `pc_load_value = predicted_fetch_target`).
JAL/JALR com hit no BTB são sempre previstos tomados.

### 3.4 Fila de instruções (`instruction_queue.v`)

FIFO circular de 8 entradas × 97 bits. Cada entrada leva
`{alvo previsto, previsto tomado, PC, instrução}` — a previsão viaja com a
instrução até EX, onde será conferida.

- **Push**: até 4 por ciclo, só se `can_push` (≥ 4 entradas livres,
  calculado sobre a ocupação atual, sem depender do pop do mesmo ciclo).
- **Pop**: `pop_count = stall ? 0 : issue_count` (prefixo emitido).
- **Janela** (`head_*`): as 4 entradas mais antigas; podem pertencer a
  grupos de fetch diferentes.
- **Flush**: esvazia a fila (prioridade sobre push/pop) em mispredict.

### 3.5 Prioridade do próximo PC

```verilog
// branch_control.v, 191-196
assign buffer_flush  = external_redirect || mispredict;
assign fetch_enable  = fetch_ready && !stall && !buffer_flush;
assign pc_load       = buffer_flush || (fetch_enable && (|first_taken));
assign pc_load_value = external_redirect ? external_redirect_target :
                       mispredict        ? recovery_target :
                                           predicted_fetch_target;
```

Na CPU, `external_redirect = 0` e o `stall` do `branch_control` é ligado em
0: **o fetch só para por fila cheia ou redirect**.

### 3.6 Treinamento

Na borda em que um desvio é resolvido em EX (lanes não anuladas):
o preditor recebe o resultado real de desvios condicionais (contador
saturante ±1); o BTB grava PC/alvo/tipo de todo desvio **tomado**
(`branch_control.v` 199–218). Com `BRANCH_PREDICTION = 0` nada é treinado e
nada é previsto tomado (estático not-taken).

## 4. Interação com os outros estágios

- Fornece a janela para Decode/Issue ([decode-issue.md](decode-issue.md)).
- Recebe de EX (via ID/EX) os resultados reais de desvio; a
  `branch_recovery` decide se houve erro ([execution.md](execution.md)).
- A previsão (`predicted_taken`, `predicted_target`) é copiada para o
  registrador ID/EX junto com a instrução.

## 5. Exemplo concreto (programa canônico, valores de simulação)

**Fetch sequencial e backpressure.**

| Ciclo | `fetch_pc` | `fetch_enable` | slots empurrados | ocupação da fila |
| --- | --- | --- | --- | --- |
| 0 | 0x00 | 1 | 1111 | 0 |
| 1 | 0x10 | 1 | 1111 | 4 |
| 2 | 0x20 | 1 | 1111 | 4 |
| 3 | 0x30 | **0** (ocupação 7 → só 1 livre) | 0000 | 7 |
| 4 | 0x30 | 0 | 0000 | 6 |

**Fetch seguindo uma previsão.** O `blt x10,x11,L` em 0x30 (alvo 0x2C) é
previsto NT na primeira volta (BTB vazio) e resolvido tomado no ciclo 9:
o preditor vai de `01` para `10` (índice `0x30[7:2] = 12`) e o BTB grava a
entrada 12 (`0x30[5:2]`) com alvo 0x2C, tipo condicional. A partir do ciclo 10:

| Ciclo | `fetch_pc` | slots empurrados | `fetch_predicted_taken` | próximo PC |
| --- | --- | --- | --- | --- |
| 10 | 0x2C | 0011 (0x2C, 0x30) | 0010 (slot 1 = 0x30) | 0x2C (alvo previsto) |
| 11 | 0x2C | 0011 | 0010 | 0x2C |
| 12 | 0x2C | 0011 | 0010 | 0x2C |

No ciclo 12 a janela contém `0x30, 0x2C, 0x30` — instruções de grupos de
fetch diferentes, seguindo o laço sem bolha (verificado pelo testbench).

## 6. Particularidades e limitações

- Preditor bimodal sem histórico global e sem RAS; um desvio que alterna
  T/NT é mal previsto (programa `alternating`).
- Preditor sem tag: PCs com o mesmo `PC[7:2]` compartilham contador
  (aliasing documentado e aceito). O BTB tem tag completa: sem falso hit.
- A ROM 4-wide combinacional é didática; em FPGA/ASIC exigiria replicação
  ou banco de memória.
- JALR para endereço não múltiplo de 4 (bit 1 = 1) não gera exceção e
  **não** é realinhado: com `pc[1:0] != 0` a ROM devolve `valid = 0000`
  (`instruction_fetch.v:26`), nada entra na fila e o PC segue avançando
  +16 sem nunca realinhar — a CPU deixa de aposentar instruções.
  Verificado em simulação nesta auditoria (`addi x1,x0,0x22; jalr x0,0(x1)`:
  `fetch_pc` = 0x22, 0x32, 0x42…, `perf_retired` parado). O
  `CPU_INTEGRATION.md` §13.6 afirma o contrário (divergência D12 em
  [rtl-reference.md](rtl-reference.md#4-divergências-entre-documentação-comentários-e-rtl)).

## Referências

- [`src/front_end.v`](../../src/front_end.v) — PC (80–82), ROM (83–84), `branch_control` (88–107), entradas da fila (116–121), `pop_count` (123), fila (126–130), janela (133–139).
- [`src/program_counter.v`](../../src/program_counter.v), [`src/instruction_fetch.v`](../../src/instruction_fetch.v), [`src/instruction_queue.v`](../../src/instruction_queue.v).
- [`src/branch_control.v`](../../src/branch_control.v) — previsão (131–156), controle de PC (191–196), treino (199–218).
- [`src/branch_predictor.v`](../../src/branch_predictor.v), [`src/branch_target_buffer.v`](../../src/branch_target_buffer.v).
- Testes: `tests/program_counter_tb.v`, `tests/instruction_fetch_tb.v`, `tests/instruction_queue_tb.v`, `tests/front_end_tb.v`, `tests/branch_predictor_tb.v`, `tests/branch_target_buffer_tb.v`, `tests/branch_control_tb.v`, `tests/branch_prediction_integration_tb.v`.
- Contrato detalhado: [`docs/BRANCH_PREDICTION_CONTRACT.md`](../BRANCH_PREDICTION_CONTRACT.md).
