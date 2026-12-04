# Execução: quatro lanes, ALU e resolução de desvios

## 1. Propósito

Calcular, em paralelo para até 4 instruções, o resultado de cada uma
(operação aritmética/lógica, endereço de memória, PC+4 ou imediato) e
**resolver desvios**: descobrir se foram tomados, para onde, e se a
previsão feita no fetch estava certa.

## 2. Entradas e saídas principais

`execution_unit` recebe o registrador ID/EX:

| Entrada (por lane) | Saída (por lane) |
| --- | --- |
| `issue_valid` (= `ex_valid`), `instruction_pcs`, `immediates`, `rs1_values`, `rs2_values` (já encaminhados), `alu_ops`, `alu_src_imm`, `uses_rs1`, `wb_sels`, `branch_types` | `results` (resultado ou endereço efetivo), `store_datas` (rs2), `lane_taken` (desvio tomado), `lane_target` (alvo real) |

## 3. Comportamento

### 3.1 Uma lane (`execution_lane.v`)

```text
rs1 ─┐                      ┌──► ALU ──► alu_result ─┐
PC  ─┴► operand_a (mux) ────┤                        ├─► mux wb_sel ─► result
rs2 ─┐                      │                        │   0: ALU
imm ─┴► operand_b (mux) ────┘     PC + 4 ────────────┤   2: PC+4 (JAL/JALR)
                                  immediate ─────────┘   3: imediato (LUI)
rs1, rs2, PC, imm ──► branch_unit ──► taken, target
rs2 ──────────────────────────────► store_data
```

```verilog
// operand_selection.v, 22-23
assign operand_a = alu_src_pc  ? instruction_pc : rs1_fwd;   // AUIPC usa o PC
assign operand_b = alu_src_imm ? immediate      : rs2_fwd;
```

### 3.2 ALU (`arithmetic_logic_unit.v`)

Combinacional, `case (op)`: ADD, SUB, SLL, SLT, SLTU, XOR, SRL, SRA, OR,
AND e os quatro MUL, todos com um único multiplicador 33×33 com sinal.

```verilog
// arithmetic_logic_unit.v, 101-103
ALU_ADD: begin
    result = operand_a + operand_b;
end
```

Cada uma das 4 lanes tem sua própria ALU (inclusive multiplicador).

### 3.3 Branch unit (`branch_unit.v`)

```verilog
// branch_unit.v, 32-33, 41-48, 53
wire [31:0] target_base = is_jalr ? rs1_value : instruction_pc;
wire [31:0] target_sum  = target_base + immediate;
// ...
            BEQ:     taken = equal;
            BNE:     taken = !equal;
            BLT:     taken = less_signed;
            // ... (BGE, BLTU, BGEU)
            JAL:     taken = 1'b1;
            JALR:    taken = 1'b1;
// ...
assign target   = is_jalr ? {target_sum[31:1], 1'b0} : target_sum;
```

`execution_unit` exporta `lane_taken[i]` e `lane_target[i]` **sem**
anulação por desvio mais antigo — quem decide o que anular é a recuperação.
(As saídas `lane_valid`/`redirect` do módulo supõem fetch sempre sequencial
e ficam desconectadas na CPU.)

### 3.4 Recuperação de previsão errada (`branch_recovery.v`)

Para cada lane válida em EX, compara o **próximo PC previsto** com o
**próximo PC real**:

```verilog
// branch_recovery.v, 43-49
wire [31:0] predicted_next = predicted_taken[g] ? predicted_target[g*32 +: 32]
                                                : sequential_pc;     // pc + 4
assign actual_next[g*32 +: 32] = actual_taken[g] ? actual_target[g*32 +: 32]
                                                 : sequential_pc;
assign lane_mispredict[g] = resolve_valid[g] &&
                            (predicted_next != actual_next[g*32 +: 32]);
```

- Cobre erro de **direção** (previu NT, foi T, ou vice-versa) e de
  **destino** (ambos T, alvos diferentes — tipicamente JALR).
- Vence a lane **mais antiga** com erro. `kill_mask` = lanes mais jovens
  que ela (caminho errado); ela própria e as mais antigas são preservadas.
- Efeitos no mesmo ciclo: `PC ← correct_pc`, flush da fila, ID/EX ←
  bolha, `mem_valid <= ex_valid & ~kill_mask`.

## 4. Interação com os demais componentes

- Recebe o registrador ID/EX ([decode-issue.md](decode-issue.md)).
- `ex_result` alimenta, **no mesmo ciclo**, a `forwarding_unit` do estágio
  ID/IS (fontes 0–3) — exceto loads, cujo `result` é só o endereço
  ([hazards-forwarding.md](hazards-forwarding.md)).
- `lane_taken`/`lane_target` voltam ao `front_end` (`resolve_*`), onde
  `branch_recovery` e o treino do preditor/BTB os usam ([fetch.md](fetch.md)).
- Resultados e endereços seguem no registrador EX/MEM para
  [memória e writeback](memory-writeback.md).

## 5. Exemplo concreto (programa canônico, valores de simulação)

**Ciclo 2 — quatro somas em paralelo.** EX contém os 4 `addi`:

| Lane | Instrução | operand_a | operand_b | `alu_op` | result |
| --- | --- | --- | --- | --- | --- |
| 0 | `addi x1, x0, 1` | 0 (x0) | 1 (imm) | ADD | 1 |
| 1 | `addi x2, x0, 2` | 0 | 2 | ADD | 2 |
| 2 | `addi x3, x0, 3` | 0 | 3 | ADD | 3 |
| 3 | `addi x4, x0, 4` | 0 | 4 | ADD | 4 |

**Ciclo 5 — desvio previsto errado.** EX contém:

| Lane | PC | Instrução | result | `lane_taken` | previsto | erro? |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0x18 | `add x7, x6, x4` | 10 (6 + 4) | 0 | NT | não |
| 1 | 0x1C | `beq x0, x0, +8` | — | **1**, alvo 0x24 | NT (BTB vazio) | **sim** |
| 2 | 0x20 | `addi x8, x0, 99` | 99 | 0 | — | anulada |
| 3 | 0x24 | `addi x9, x0, 9` | 9 | 0 | — | anulada |

`mispredict = 1`, `mispredict_lane = 1`, `correct_pc = 0x24`,
`kill_mask = 1100`. A lane 3 (0x24) é anulada **mesmo estando no caminho
certo**, porque foi buscada como parte do caminho sequencial; ela será
buscada de novo a partir de 0x24 no ciclo 6. `x8` nunca é escrito
(continua 0 no estado final).

## 6. Particularidades e limitações

- Não há unidades funcionais especializadas nem latências variáveis: tudo
  completa em 1 ciclo, inclusive MUL (multiplicador combinacional por lane).
- `target_misaligned` existe na `execution_unit` mas não é usado pela CPU:
  alvo desalinhado não gera exceção — e um alvo com bit 1 = 1 trava o
  fetch ([fetch.md §6](fetch.md#6-particularidades-e-limitações)).
- `operand_selection` ainda tem o comentário "enquanto não houver
  forwarding": o forwarding acontece **antes** do registrador ID/EX, então
  aqui `rs*_fwd` é só repasse.

## Referências

- [`src/execution_unit.v`](../../src/execution_unit.v) (47–65, 83–84), [`src/execution_lane.v`](../../src/execution_lane.v) (36–76), [`src/operand_selection.v`](../../src/operand_selection.v), [`src/arithmetic_logic_unit.v`](../../src/arithmetic_logic_unit.v) (73–282), [`src/branch_unit.v`](../../src/branch_unit.v) (30–54).
- [`src/branch_recovery.v`](../../src/branch_recovery.v) (41–73); uso em [`src/branch_control.v`](../../src/branch_control.v) (170–188).
- [`src/central_processing_unit.v`](../../src/central_processing_unit.v) — instância (243–249), `ex_effective` (252).
- Testes: `tests/arithmetic_logic_unit_tb.v`, `tests/operand_selection_tb.v`, `tests/branch_unit_tb.v`, `tests/execution_lane_tb.v`, `tests/execution_unit_tb.v`, `tests/execution_integration_tb.v`, `tests/branch_recovery_tb.v`.
