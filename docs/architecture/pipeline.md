# Pipeline do RAIN-V

## 1. Propósito

Dividir o processamento de cada instrução em estágios separados por
registradores, de modo que até 4 instruções ocupem cada estágio por ciclo.
O RAIN-V tem **quatro estágios lógicos** e **três fronteiras registradas**.

## 2. Estágios e fronteiras

| Estágio | Nome curto (vídeos) | Módulos | Fronteira de saída (registrada) |
| --- | --- | --- | --- |
| IF | **Fetch** | `program_counter`, `instruction_fetch`, `branch_control` (+ preditor, BTB) | `instruction_queue` (entradas de 97 bits: alvo previsto, previsto-tomado, PC, instrução) |
| ID/IS | **Decode/Issue** | 4 × `instruction_decoder`, `dependency_checker`, `register_bank` (leitura), `hazard_detection_unit`, `forwarding_unit`, `issue_unit`, `pipeline_control` | registrador **ID/EX** (`ex_*` em `central_processing_unit.v`, linhas 216–237) |
| EX | **Execute** | `execution_unit` (4 × `execution_lane`), `branch_recovery` (dentro de `branch_control`) | registrador **EX/MEM** (`mem_*`, linhas 256–271) |
| MEM/WB | **Memory/Writeback** | `memory_subsystem_4wide`, `writeback_unit`, `register_bank` (escrita) | banco de registradores e RAM (escritos na borda) |

Observações:

- A fila de instruções faz o papel do registrador IF/ID, mas é uma FIFO de
  8 entradas, não um registrador simples: o fetch continua enquanto houver
  ≥ 4 entradas livres, mesmo que a emissão esteja parada.
- **MEM e WB são um único estágio**: o load lê a RAM combinacionalmente e o
  resultado é escrito no banco na mesma borda em que um store grava a RAM.
- O antigo `pipeline_registers.v` (buffer de 1 grupo) ainda existe no
  repositório com seu teste, mas **não é instanciado** pela CPU.

## 3. Conteúdo dos registradores de pipeline

**ID/EX** (por lane): `ex_valid`, `ex_pc`, `ex_instruction`,
`ex_immediate`, `ex_rs1_value`, `ex_rs2_value` (já com forwarding),
`ex_alu_op`, `ex_rd`, `ex_alu_src_imm`, `ex_uses_rs1`, `ex_reg_write`,
`ex_mem_read`, `ex_mem_write`, `ex_wb_sel`, `ex_branch_type`,
`ex_predicted_taken`, `ex_predicted_target`.

```verilog
// central_processing_unit.v, 216-220
always @(posedge clk) begin
    if (reset || mispredict)
        ex_valid <= 4'b0;          // mispredict descarta o grupo sendo emitido
    else
        ex_valid <= issue_valid;
```

**EX/MEM** (por lane): `mem_valid` (= `ex_valid & ~kill_mask`),
`mem_pc`, `mem_result` (resultado da ALU **ou** endereço efetivo),
`mem_store_data`, `mem_rd`, `mem_reg_write`, `mem_read`, `mem_write`,
`mem_wb_sel`, `mem_funct3`.

## 4. Latências

| Evento | Latência | Fonte |
| --- | --- | --- |
| Instrução independente: busca → aposentadoria | busca no ciclo *t*, emissão em *t+1*, EX em *t+2*, aposenta em *t+3* | `CPU_INTEGRATION.md` §1; programa canônico (ciclos 0→3) |
| Resultado de ALU disponível para dependente | ciclo seguinte à emissão do produtor (forwarding de EX) | `raw_chain`: IPC 0,99 |
| Load → uso | 1 ciclo de stall (dado só existe em MEM/WB) | `hazard_detection_unit` + `source_has_data`; programa `hazards`, ciclo 5 |
| Desvio previsto errado | a instrução correta chega a EX **3 ciclos depois** do desvio (redirect em EX no ciclo *c* → fetch em *c+1* → emissão em *c+2* → EX em *c+3*); EX fica vazio em *c+1* e *c+2* (2 ciclos de bolha), além das lanes mais jovens anuladas no próprio ciclo *c* | programa canônico: mispredicts nos ciclos 5, 9, 14 → alvo em EX nos ciclos 8, 12, 17. `CPU_INTEGRATION.md` §1 diz "3 ciclos de bolha" (divergência D13) |
| Desvio tomado previsto certo | 0 ciclos de bolha | programa canônico ciclos 10–14 |

## 5. Convenção de ciclos (obrigatória nos vídeos)

- Ciclo 0 = primeiro ciclo depois de `reset` cair.
- "No ciclo *c*" = valores combinacionais estáveis durante o ciclo *c*.
- Registradores (PC, fila, ID/EX, EX/MEM, banco, RAM, preditor, BTB) mudam
  na borda de subida que encerra o ciclo *c*; o novo valor é visível no
  ciclo *c+1*.
- "Aposenta no ciclo *c*" = `retire_valid` ativo no ciclo *c* (a instrução
  está em MEM/WB); a escrita no banco acontece na borda ao fim de *c*.

## 6. Exemplo: os primeiros ciclos do programa canônico

Programa (de `tests/central_processing_unit_tb.v`):

```asm
0x00 addi x1,x0,1      0x04 addi x2,x0,2      0x08 addi x3,x0,3      0x0C addi x4,x0,4
0x10 add  x5,x1,x2     0x14 add  x6,x5,x3     0x18 add  x7,x6,x4     0x1C beq  x0,x0,+8 (→0x24)
0x20 addi x8,x0,99     0x24 addi x9,x0,9      0x28 addi x11,x0,3     0x2C L: addi x10,x10,1
0x30 blt  x10,x11,L    0x34 jal  x0,0 (halt)
```

| Ciclo | IF (PC buscado) | Janela | Emitidas | EX | MEM/WB (aposentam) |
| --- | --- | --- | --- | --- | --- |
| 0 | 0x00 (4 entram na fila) | vazia | — | — | — |
| 1 | 0x10 | 00 04 08 0C | 1111 | — | — |
| 2 | 0x20 | 10 14 18 1C | 0001 | 00 04 08 0C | — |
| 3 | 0x30 *(fila com 7: não busca)* | 14 18 1C 20 | 0001 | 10 | **00 04 08 0C** |
| 4 | 0x30 *(fila com 6: não busca)* | 18 1C 20 24 | 1111 | 14 | 10 |
| 5 | flush → PC ← 0x24 | 28 2C | 0011 *(descartadas)* | 18 **1C** 20 24 — mispredict | 14 |

Valores confirmados por simulação (traço completo em
[`../videos/reference-traces.md`](../videos/reference-traces.md)).

## 7. Políticas de controle

| Situação | Efeito | Onde |
| --- | --- | --- |
| RAW sem dado disponível / load-use | `issue_unit` emite o prefixo antes da lane bloqueada; se nada sai, `stall_request = 1` e a janela é retida | `issue_unit.v` 39; `front_end.v` 123 (`pop_count = 0`) |
| Fila com < 4 entradas livres | fetch parado, PC não avança | `instruction_queue.v` 38; `branch_control.v` 192 |
| Mispredict em EX | flush da fila, ID/EX ← bolha, `kill_mask` nas lanes mais jovens do grupo em EX, PC ← alvo correto | `branch_control.v` 191–196; `central_processing_unit.v` 217, 252 |
| Prioridade por ciclo | reset > mispredict > fetch previsto tomado > fetch sequencial. O cabeçalho de `branch_control.v` lista também "stall", mas na CPU a entrada `stall` do `branch_control` é ligada em 0 (`front_end.v:92`): o stall da janela só zera o `pop_count`; o fetch continua enquanto houver ≥ 4 vagas | `branch_control.v` 191–196; `front_end.v` 92, 123 |

Depois da emissão **não existe stall**: o grupo percorre EX e MEM/WB em
lockstep, um estágio por ciclo. Por isso a aposentadoria é automaticamente
em ordem e MEM/WB nunca precisa ser anulado (é sempre mais antigo que o
desvio em EX).

## 8. Limitações e particularidades

- O estágio ID/IS concentra muita lógica combinacional (decode, 8 leituras,
  comparação com 8 fontes em voo, forwarding, issue) e recebe valores de EX
  e da RAM no mesmo ciclo — correto, mas um caminho crítico longo.
- A fila só aceita um grupo quando tem 4 entradas livres (decisão de
  simplicidade): o fetch pode ficar parado com 1–3 vagas livres. No
  programa canônico ele fica parado nos ciclos 3 e 4 (1 e 2 vagas); no
  ciclo 5 o mispredict esvazia a fila.
- `pipeline_control` é instanciado com `INFLIGHT_STAGES = 0`: na CPU só
  serve para `stall_out = stall_request && !redirect`. O rastreamento
  `inflight_*` não é usado (ID/EX e EX/MEM já carregam `rd` e dado).

## Referências

- [`src/central_processing_unit.v`](../../src/central_processing_unit.v) — registradores ID/EX (216–237) e EX/MEM (256–271), `ex_effective` (252), `retire_*` (293–294).
- [`src/front_end.v`](../../src/front_end.v) — `pop_count` (123), fila (126–130).
- [`src/pipeline_control.v`](../../src/pipeline_control.v) — linha 68.
- [`tests/central_processing_unit_tb.v`](../../tests/central_processing_unit_tb.v) — cronograma verificado.
