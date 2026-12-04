# Hazards, dependências e Forwarding

## 1. Propósito

Garantir que cada instrução leia o **valor mais recente** de seus
registradores-fonte, mesmo quando o produtor ainda não escreveu o banco, e
**segurar** a instrução quando esse valor ainda não existe.

## 2. Tipos de hazard e como o RAIN-V os trata

| Hazard | Situação | Tratamento | Custo |
| --- | --- | --- | --- |
| RAW dentro do grupo | lane `l` lê o `rd` de uma lane `j < l` da mesma janela | `dependency_checker` → lane `l` e as seguintes esperam | produtor de ALU: a dependente sai no ciclo seguinte, com forwarding de EX; produtor load: +1 ciclo de load-use (sai 2 ciclos depois — programa `hazards`, ciclos 21–23) |
| RAW entre grupos, produtor em EX (não load) | resultado já calculado em EX | forwarding de EX (fontes 0–3) | 0 ciclos |
| RAW entre grupos, produtor em MEM/WB | valor sendo escrito nesta borda | forwarding de MEM/WB (fontes 4–7) | 0 ciclos |
| Load-use | produtor é um load em EX (só tem o endereço) | `rs*_resolved = 0` → lane bloqueada | 1 ciclo de stall |
| WAW | duas escritas no mesmo `rd` | banco e fontes resolvem por idade (mais jovem vence) | 0 |
| WAR | — | impossível: leitura acontece na emissão, sempre antes de qualquer escrita mais jovem (in-order) | — |
| Memória (store → load) | load depois de store no mesmo endereço | mesmo grupo: bypass por lane na RAM; grupos diferentes: o store já gravou quando o load chega a MEM | 0 — ver [memory-writeback.md](memory-writeback.md) |
| Controle | desvio previsto errado | recuperação em EX ([execution.md](execution.md)) | instrução correta chega a EX 3 ciclos depois (2 ciclos de EX vazio) — ver [pipeline.md §4](pipeline.md#4-latências) |

## 3. As 8 fontes em voo

O estágio ID/IS compara a janela com **8 escritas em voo**: as 4 lanes de
EX e as 4 de MEM/WB. A ordem das fontes é da **mais jovem para a mais
antiga** (fonte 0 = EX lane 3 … fonte 3 = EX lane 0, fonte 4 = MEM/WB lane 3
… fonte 7 = MEM/WB lane 0), porque a `forwarding_unit` dá prioridade ao
menor índice.

```verilog
// central_processing_unit.v, 139-150
localparam integer LANE = 3 - g;
assign source_write[g]    = ex_valid[LANE] && ex_reg_write[LANE] && (ex_rd[LANE*5 +: 5] != 5'd0);
assign source_has_data[g] = !ex_mem_read[LANE];          // load: dado só em MEM
assign source_data[g*32 +: 32] = ex_result[LANE*32 +: 32];
assign source_write[g+4]  = wb_write_enable[LANE];
assign source_has_data[g+4] = 1'b1;
assign source_data[(g+4)*32 +: 32] = wb_write_data[LANE*32 +: 32];
```

### 3.1 Fontes "superadas"

Se duas fontes escrevem o mesmo registrador, só a **mais jovem** conta:

```verilog
// central_processing_unit.v, 154-163
if (source_write[q] && source_write[p] &&
    (source_rd[q*5 +: 5] == source_rd[p*5 +: 5]))   // q < p: q é mais jovem
    superseded[p] = 1'b1;
...
wire [7:0] pending_source = source_write & ~superseded;
wire [7:0] forward_source = pending_source & source_has_data;
```

Sem isso, quando a escrita mais jovem é um load em EX (sem dado) e uma
escrita mais antiga do mesmo registrador está em MEM/WB (com dado), o
forwarding entregaria o **valor antigo**. Este caso é testado pelo programa
`hazards` (bloco 1) — exemplo na seção 5.2.

### 3.2 Detecção e resolução

- `hazard_detection_unit` marca `pending_rs1[i]`/`pending_rs2[i]` se a
  lane `i` lê um registrador de **qualquer** fonte pendente (com ou sem dado).
- `forwarding_unit` substitui o valor do banco pelo da fonte de menor
  índice com dado, e calcula:

```verilog
// forwarding_unit.v, 51-52
assign rs1_resolved = (~uses_rs1) | hit_rs1 | (~pending_rs1);
assign rs2_resolved = (~uses_rs2) | hit_rs2 | (~pending_rs2);
```

Operando pendente **sem** cobertura de forwarding → `resolved = 0` → a
`issue_unit` bloqueia a lane (e todas as seguintes).

- `pipeline_control`: `stall_out = stall_request && !redirect` — um
  mispredict no mesmo ciclo vence o stall.
- `x0` nunca é fonte nem destino (testes em todas as camadas).

## 4. Interação com os demais componentes

Fontes 0–3 vêm do resultado **combinacional** de EX no mesmo ciclo; fontes
4–7 vêm da saída do `writeback_unit` (que inclui o dado de load lido da RAM
no mesmo ciclo). O valor escolhido entra em `ex_rs1_value/ex_rs2_value` na
borda — a execução nunca vê o banco diretamente.

## 5. Exemplos concretos (valores de simulação)

### 5.1 Duas fontes de forwarding ao mesmo tempo (programa canônico, ciclo 3)

`add x6, x5, x3` (0x14) é emitido:

| Operando | Produtor | Onde está no ciclo 3 | Fonte | Valor |
| --- | --- | --- | --- | --- |
| x5 | `add x5,x1,x2` (0x10) | EX, lane 0 | 3 | 3 |
| x3 | `addi x3,x0,3` (0x08) | MEM/WB, lane 2 | 5 | 3 |

`forward_source = 11111000` (EX lane 0 + as 4 escritas de MEM/WB);
`fwd_rs1 = 0001`, `fwd_rs2 = 0011`. No ciclo 4, `add x6` calcula 3 + 3 = 6.
No ciclo 4, `add x7, x6, x4` recebe x6 = 6 de EX e x4 = 4 **do banco**
(escrito na borda do fim do ciclo 3).

### 5.2 Load-use com escrita superada (programa `hazards`, ciclos 4–7)

```asm
0x18  addi x5, x0, 7
0x1C  lw   x5, 0x100(x0)     # M[0x100] = 0x55
0x20  add  x6, x5, x5
0x24  sw   x6, 0x108(x0)
```

| Ciclo | Janela (lane 0…) | EX | MEM/WB | Decisão |
| --- | --- | --- | --- | --- |
| 4 | `lw x5` | 0x0C–0x18 (inclui `addi x5 = 7` na lane 3) | 0x04, 0x08 | emite o `lw` (sozinho na janela) |
| 5 | `add x6`, `sw x6`, … | `lw x5` (result = endereço 0x100, **sem dado**) | `addi x5 = 7` (lane 3) | x5 pendente em EX sem dado; a escrita de 7 em MEM/WB é **superada** → `forward_source = 00000000`, `rs*_resolved = 1110`, `issue = 0000`, **stall** |
| 6 | `add x6`, `sw x6`, … | bolha | `lw x5` lê 0x55 | fonte 7 (MEM/WB lane 0) encaminha 0x55 → emite `add x6` (`sw x6` tem RAW no grupo) |
| 7 | `sw x6`, … | `add x6` = 0xAA | — | x6 = 0xAA encaminhado de EX → emite 4 |

Resultado: `x6 = 0xAA`, `M[0x108] = 0xAA` (conferido pelo simulador ISA de
referência). Sem a regra de "superada", o `add` receberia 7 no ciclo 5 e
calcularia 14.

### 5.3 Cadeia RAW pura

`raw_chain` (128 × `addi x1, x1, 1`) roda com IPC 0,99: cada `addi`
espera o anterior sair da janela (RAW no grupo) e recebe o valor por
forwarding de EX no ciclo seguinte — 1 instrução por ciclo, sem bolha.

## 6. Particularidades e limitações

- O caminho combinacional EX → forwarding → issue e RAM → LSU → writeback
  → forwarding → issue limita a frequência (não medida).
- A `hazard_detection_unit` também calcula WAW e máscaras por fonte; na CPU
  essas saídas ficam desconectadas.
- As fontes 0–3 usam `ex_valid`, não `ex_valid & ~kill_mask`: num ciclo de
  mispredict, uma lane de EX que está sendo anulada ainda aparece como
  fonte. Isso é inofensivo porque, nesse mesmo ciclo, tudo o que é emitido
  é descartado (`ex_valid <= 0`, `central_processing_unit.v:217`) e a fila
  é esvaziada. As fontes 4–7 nunca contêm lanes anuladas (`mem_valid =
  ex_valid & ~kill_mask`).
- O cabeçalho de `hazard_detection_unit.v` diz que as fontes vêm do rastro
  `inflight_*` da `pipeline_control`; na CPU integrada elas vêm dos
  registradores ID/EX e EX/MEM (ver [divergências](rtl-reference.md#4-divergências-entre-documentação-comentários-e-rtl)).

## Referências

- [`src/central_processing_unit.v`](../../src/central_processing_unit.v) — fontes (121–150), superadas (152–163), instâncias (167–192), `pipeline_control` (207–212).
- [`src/dependency_checker.v`](../../src/dependency_checker.v), [`src/hazard_detection_unit.v`](../../src/hazard_detection_unit.v) (24–47), [`src/forwarding_unit.v`](../../src/forwarding_unit.v) (27–52), [`src/issue_unit.v`](../../src/issue_unit.v), [`src/pipeline_control.v`](../../src/pipeline_control.v).
- Programas: `prog_hazards` e `prog_raw_chain` em [`scripts/gen_cpu_programs.py`](../../scripts/gen_cpu_programs.py); `inputs/cpu/hazards.hex`.
- Testes: `tests/dependency_checker_tb.v`, `tests/hazard_detection_unit_tb.v`, `tests/forwarding_unit_tb.v`, `tests/issue_unit_tb.v`, `tests/pipeline_control_tb.v`, `tests/dielson_backend_1stage_integration_tb.v`, `tests/cpu_program_tb.v` (`+program=hazards`).
