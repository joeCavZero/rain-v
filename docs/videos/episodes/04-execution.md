# EP 04 — Execute: quatro ALUs e a hora da verdade

> Duração-alvo: 90 s · Formato: 1920×1080, 60 fps · Sem narração
> Status: revisado-técnico (G1 e G2 aprovados em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md), 2026-12-04; G3 formal pendente) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)

## A. Objetivo didático

1. Cada uma das 4 lanes tem **seleção de operandos → ALU → seleção de
   resultado**, e uma **branch unit**; as 4 trabalham no mesmo ciclo.
2. O "resultado" de EX pode ser: valor da ALU, **endereço** de load/store,
   **PC+4** (JAL/JALR) ou **imediato** (LUI).
3. Em EX o desvio é **resolvido**: compara-se o próximo PC previsto com o
   real; se diferem, há **mispredict**.
4. Na recuperação, as lanes **mais jovens** são anuladas (`kill_mask`), a
   fila é esvaziada e o PC vai para o endereço correto; o caminho errado
   nunca altera o estado.

## B. Pré-requisitos

- EP01, EP02 (previsão no fetch), EP03 (emissão e registrador ID/EX).

## C. Conceitos técnicos

ALU combinacional; multiplexadores de operando; cálculo de endereço;
resolução de desvios; recuperação de previsão errada (flush seletivo);
penalidade de desvio. Verilog: `case` em `always @(*)`, operador
ternário como mux, `generate for` instanciando 4 lanes.

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/execution_unit.v` | 47–65 | `LANE[i]` | 4 lanes idênticas |
| `src/execution_lane.v` | 36–76 | `operand_a/b`, `alu_result`, `result`, `wb_sel` | anatomia da lane |
| `src/operand_selection.v` | 22–23 | `alu_src_pc`, `alu_src_imm` | muxes de operando |
| `src/arithmetic_logic_unit.v` | 86, 101–103 | `op`, `result` | `case` da ALU |
| `src/branch_unit.v` | 32–33, 41, 53 | `taken`, `target` | condição e alvo |
| `src/branch_recovery.v` | 43–49, 69–72 | `lane_mispredict`, `kill_mask` | comparação previsto × real |
| `src/branch_control.v` | 191–196 | `buffer_flush`, `pc_load_value` | flush e PC correto |
| `src/central_processing_unit.v` | 217, 252 | `ex_valid`, `ex_effective` | ID/EX ← bolha; lanes anuladas |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Visual:** `SeriesIntro`; mini-mapa com **Execute** aceso.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 04 · Execute: quatro ALUs e a hora da verdade"
- **Notas Manim:** `SeriesIntro(4, ...)`.

### Cena 2 — Anatomia de uma lane (00:04–00:18, 14 s)
- **Objetivo:** mostrar o datapath de uma lane.
- **Visual:** diagrama da lane (ver [execution.md §3.1](../../architecture/execution.md#31-uma-lane-execution_lanev)):
  entradas `rs1`, `PC`, `rs2`, `imm` à esquerda; mux A (`rs1`/`PC`), mux
  B (`rs2`/`imm`); `ALUShape`; mux de resultado com entradas `ALU`,
  `PC+4`, `imm` controlado por `wb_sel`; abaixo, `branch_unit` com saídas
  `taken`, `target`.
- **Movimento/transições:** construção da esquerda para a direita (≈ 2 s
  por elemento); um "pulso" de dados atravessa o caminho ao final.
- **Texto na tela (exato):**
  > "Cada lane: escolhe operandos → ALU → escolhe o resultado."
  > "Ao lado, a branch unit decide desvios."
- **Verilog:** `operand_selection.v:22-23`
  ```verilog
  assign operand_a = alu_src_pc  ? instruction_pc : rs1_fwd;
  assign operand_b = alu_src_imm ? immediate      : rs2_fwd;
  ```
- **Sinais/valores:** genérico.
- **Relação com o RTL:** `execution_lane.v:36-76`.
- **Notas Manim:** componente `ExecutionLaneDiagram` (composição de
  `ALUShape`, muxes e `Bus`).

### Cena 3 — Quatro somas em paralelo (00:18–00:32, 14 s)
- **Objetivo:** paralelismo real: 4 ALUs.
- **Visual:** o diagrama encolhe e é replicado 4 vezes (L0–L3). Ciclo 2 de
  T1: cada lane recebe `A = 0` (x0) e `B = 1, 2, 3, 4` (imediatos); as 4
  ALUs mostram "ADD" e produzem 1, 2, 3, 4 ao mesmo tempo.
- **Movimento/transições:** replicação 1 s; valores entram juntos; saídas
  aparecem juntas com flash laranja.
- **Texto na tela (exato):**
  > "Ciclo 2: quatro ALUs somam ao mesmo tempo."
  > "x0 + 1 · x0 + 2 · x0 + 3 · x0 + 4"
- **Verilog:** `arithmetic_logic_unit.v:101-103` (dentro do `case (op)`)
  ```verilog
  ALU_ADD: begin
      result = operand_a + operand_b;
  end
  ```
- **Sinais/valores:** `ex_result = {4, 3, 2, 1}` (L3…L0), `ex_valid = 1111`.
- **Relação com o RTL:** `generate for (i = 0; i < 4; ...)` em `execution_unit.v:47`.
- **Notas Manim:** `VerilogPanel("src/arithmetic_logic_unit.v", 101, 103, anchor="ALU_ADD")`;
  pode-se mostrar `case (op)` como linha de contexto esmaecida.

### Cena 4 — Nem todo resultado vem da ALU (00:32–00:44, 12 s)
- **Objetivo:** tipos de resultado em EX.
- **Visual:** tabela de 4 linhas que aparece linha a linha, cada uma com
  um mini-diagrama do caminho ativo na lane:

  | Instrução | Resultado de EX |
  | --- | --- |
  | `add`, `xor`, `mul`… | ALU |
  | `lw`, `sw` | endereço = rs1 + imm (via ALU) |
  | `jal`, `jalr` | PC + 4 |
  | `lui` | imediato |

- **Movimento/transições:** 2,5 s por linha.
- **Texto na tela (exato):**
  > "Load e store usam a ALU para calcular o endereço."
  > "JAL guarda PC + 4; LUI guarda o imediato."
- **Verilog:** `execution_lane.v:69-73`
  ```verilog
  case (wb_sel)
      WB_PC_PLUS_4: result = instruction_pc + 32'd4;
      WB_IMMEDIATE: result = immediate;
      default:      result = alu_result;
  endcase
  ```
- **Sinais/valores:** —
- **Relação com o RTL:** load/store: `alu_op = 0` e `alu_src_imm = 1` no decoder.
- **Notas Manim:** AUIPC (PC + imm, via `alu_src_pc`) pode aparecer como
  nota de rodapé de 26 px: "AUIPC: a ALU soma PC + imediato."

### Cena 5 — A branch unit (00:44–00:58, 14 s)
- **Objetivo:** como o desvio é avaliado (T1 ciclo 5, lane 1).
- **Visual:** EX no ciclo 5 com 4 tokens: L0 `add x7` (= 10), L1 `beq x0,x0`
  (rosa), L2 `addi x8,x0,99`, L3 `addi x9,x0,9`. Zoom na branch unit da L1:
  `rs1 = 0`, `rs2 = 0` → comparador "=" → `taken = 1`; somador
  `PC 0x1C + imm 8 = 0x24` → `target = 0x24`.
- **Movimento/transições:** comparador acende (0,6 s), somador (0,6 s).
- **Texto na tela (exato):**
  > "A branch unit compara rs1 e rs2 e calcula o alvo."
  > "beq x0, x0: sempre tomado → alvo 0x1C + 8 = 0x24"
- **Verilog:** `branch_unit.v:32-33, 41`
  ```verilog
  wire [31:0] target_base = is_jalr ? rs1_value : instruction_pc;
  wire [31:0] target_sum  = target_base + immediate;
  // ...
  BEQ:     taken = equal;
  ```
- **Sinais/valores:** T1 ciclo 5: `ex_lane_taken = 0010`, alvo L1 = 0x24.
- **Relação com o RTL:** `lane_taken`/`lane_target` (`execution_unit.v:83-84`).
- **Notas Manim:** manter L0, L2, L3 visíveis em 50% de opacidade.

### Cena 6 — Previsto × real: recuperação (00:58–01:16, 18 s)
- **Objetivo:** detecção do mispredict e efeitos.
- **Visual:** painel "Previsto: 0x20 (não tomado, BTB vazio)" vs
  "Real: 0x24". Os dois valores colidem e aparece ✗ rosa. Então, em
  sequência:
  1. `kill_mask = 1100`: L2 e L3 ficam cinza com ✕;
  2. a Fila (à esquerda) esvazia — tokens `0x28`, `0x2C` que estavam
     sendo emitidos também ficam cinza;
  3. seta rosa do EX até o PC: `PC ← 0x24`.
  L0 (`add x7`) e L1 (`beq`) seguem para Memory/Writeback.
- **Movimento/transições:** cada efeito 3 s; os anulados fazem `FadeOut` no fim.
- **Texto na tela (exato):**
  > "Previsto: 0x20. Real: 0x24. A previsão errou."
  > "Anula as lanes mais jovens: kill_mask = 1100"
  > "Esvazia a fila e recomeça a busca em 0x24."
- **Verilog:** `branch_recovery.v:43-49`
  ```verilog
  wire [31:0] predicted_next = predicted_taken[g] ? predicted_target[g*32 +: 32]
                                                  : sequential_pc;
  assign actual_next[g*32 +: 32] = actual_taken[g] ? actual_target[g*32 +: 32]
                                                   : sequential_pc;
  assign lane_mispredict[g] = resolve_valid[g] &&
                              (predicted_next != actual_next[g*32 +: 32]);
  ```
- **Sinais/valores:** T1 ciclo 5: `mispredict = 1`, `mispredict_lane = 1`,
  `mispredict_target = 0x24`, `kill_mask = 1100`; grupo emitido no ciclo
  (`issue_valid = 0011`, PCs 0x28 e 0x2C) descartado.
- **Relação com o RTL:** `central_processing_unit.v:217` (`ex_valid <= 0`),
  `:252` (`ex_effective = ex_valid & ~kill_mask`); `branch_control.v:191-196`.
- **Notas Manim:** 0x24 está **no caminho certo** mas é anulado porque foi
  buscado junto do caminho sequencial; legenda auxiliar 26 px: "0x24 será
  buscado de novo".

### Cena 7 — Custo e segurança (01:16–01:25, 9 s)
- **Objetivo:** consequência arquitetural e penalidade.
- **Visual:** mini diagrama de pipeline (ciclos 5–8) mostrando 0x24
  chegando a Execute no ciclo 8; `RegisterFile` com `x8 = 0` destacado.
- **Movimento/transições:** preenchimento das células 0,5 s por ciclo.
- **Texto na tela (exato):**
  > "x8 nunca é escrito: o caminho errado não chega ao estado."
  > "Custo: a instrução certa chega a Execute 3 ciclos depois."
- **Verilog:** nenhum.
- **Sinais/valores:** T1: 0x24 em EX no ciclo 8 (estaria no ciclo 5 sem o erro); estado final x8 = 0.
- **Relação com o RTL:** `tests/central_processing_unit_tb.v:76` (`registers[8] !== 0` → falha).
- **Notas Manim:** reutiliza `PipelineDiagram` (versão mínima).

### Cena 8 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "4 lanes · resultados em paralelo · desvios conferidos em Execute"
  > "Próximo: Hazards e Forwarding"
- **Notas Manim:** `SeriesOutro`.

Soma: 4 + 14 + 14 + 12 + 14 + 18 + 9 + 5 = **90 s**.

## F. Exemplo de execução

T1 ([reference-traces.md §1.1](../reference-traces.md#11-tabela-ciclo-a-ciclo)):

| Ciclo | L0 | L1 | L2 | L3 | Evento |
| --- | --- | --- | --- | --- | --- |
| 2 | `addi x1` → 1 | `addi x2` → 2 | `addi x3` → 3 | `addi x4` → 4 | 4 ALUs em paralelo |
| 5 | `add x7` → 10 | `beq` tomado → 0x24 | `addi x8` → 99 (anulada) | `addi x9` → 9 (anulada) | mispredict L1, `kill_mask = 1100` |
| 6 | bolha | bolha | bolha | bolha | fetch em 0x24 |
| 8 | `addi x9` → 9 | `addi x11` → 3 | `addi x10` → 1 | — | caminho correto |

## G. Critérios de validação

- [ ] 4 ALUs (uma por lane), não uma compartilhada — `execution_unit.v:47-65`.
- [ ] Resultados 1, 2, 3, 4 no ciclo 2; `add x7` = 10 no ciclo 5.
- [ ] Alvo do `beq` = 0x24; previsão = NT (BTB vazio no ciclo 1, quando foi buscado).
- [ ] `kill_mask = 1100` (lanes 2 e 3), não `1110` nem `1000`.
- [ ] A lane do desvio (L1) e a mais antiga (L0) **não** são anuladas.
- [ ] O grupo sendo emitido no mesmo ciclo (0x28, 0x2C) é descartado.
- [ ] x8 = 0 no estado final.
- [ ] Penalidade descrita como "chega 3 ciclos depois" (ciclo 5 → 8), coerente com `CPU_INTEGRATION.md` §1.
- [ ] Não afirmar que `execution_unit.redirect` é usado na CPU (está desconectado).

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 estrutural · 3 traço T1 c2 · 4 estrutural (tabela de tipos de resultado) · 5 traço T1 c5 · 6 traço T1 c5 · 7 traço T1 c5–8 + estado final · 8 encerramento.
- **Cria:** `ALUShape`, `ExecutionLaneDiagram`, painel "previsto × real".
- **Reutiliza:** `InstructionQueue.flush()`, `BitMask`, `InstrToken.kill()`, `PipelineDiagram` mínimo.
- **Reutilizado por:** EP06 (endereço vindo de EX), EP07 (mispredicts do `blt` e do `jal`).
