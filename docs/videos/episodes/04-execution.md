# EP 04 — Execute: quatro ALUs e a hora da verdade

> Duração-alvo: 90 s · Formato: 1920×1080, 30 fps · Narração pt-BR complementar ([04-execute-narration.md](04-execute-narration.md))
> Status: **implementado** (G1 e G2 em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md); G3 em [AUDIT_G3_EP04.md](../../AUDIT_G3_EP04.md), 2026-12-05; G4 pendente em [AUDIT_G4_EP04.md](../../AUDIT_G4_EP04.md)) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)
> Especificação visual: [04-execute-visual.md](04-execute-visual.md) · Dados: `videos/data/t1_execute.json`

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

Mensagem central: o RAIN-V executa até 4 instruções em paralelo, mas um
desvio resolvido em Execute pode anular as instruções mais jovens do
caminho errado — e elas nunca escrevem no banco.

## B. Pré-requisitos

- EP01, EP02 (previsão no fetch), EP03 (emissão e registrador ID/EX).

## C. Conceitos técnicos

ALU combinacional; multiplexadores de operando; cálculo de endereço;
resolução de desvios; recuperação de previsão errada (flush seletivo);
penalidade de desvio. Verilog: `case` em `always @(*)`, operador
ternário como mux, `generate for` instanciando 4 lanes.

Três informações que o episódio mantém separadas:

| Informação | O que é | Origem |
| --- | --- | --- |
| **previsão** | próximo PC escolhido pelo Fetch quando buscou o desvio (aqui: não tomado → PC + 4) | `ex_predicted_taken`/`ex_predicted_target`, levados desde a fila; observado |
| **resolução** | próximo PC real, calculado pela branch unit em Execute | `ex_lane_taken`/`ex_lane_target`; observado |
| **divergência** | previsão ≠ resolução → `mispredict`, `kill_mask`, flush, PC correto | `branch_recovery.v:43-72`; observado |

E quatro estados de uma instrução do caminho errado: **presente** em
Execute (`ex_valid`), **anulada** (`kill_mask`), com **resultado
calculado** (a ALU calcula mesmo assim) e **sem escrita** no banco
(`ex_effective = 0` → `mem_valid = 0` → `write_enable = 0`).

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/execution_unit.v` | 47–65 | `LANE[i]` | 4 lanes idênticas |
| `src/execution_lane.v` | 36–76 | `operand_a/b`, `alu_result`, `result`, `wb_sel` | anatomia da lane |
| `src/operand_selection.v` | 22–23 | `alu_src_pc`, `alu_src_imm` | muxes de operando |
| `src/arithmetic_logic_unit.v` | 86, 101–103 | `op`, `result` | `case` da ALU |
| `src/branch_unit.v` | 32–33, 35, 41 | `taken`, `target` | condição e alvo |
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

### Cena 2 — Anatomia de uma lane (00:04–00:17, 13 s)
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
- **Rótulos:** "Uma lane de Execute", "rs1", "PC", "rs2", "imm", "alu_src_pc", "alu_src_imm", "ALU", "PC+4", "wb_sel", "resultado", "branch unit", "taken", "target".
- **Verilog:** `operand_selection.v:22-23`
  ```verilog
  assign operand_a = alu_src_pc  ? instruction_pc : rs1_fwd;
  assign operand_b = alu_src_imm ? immediate      : rs2_fwd;
  ```
- **Sinais/valores:** genérico.
- **Relação com o RTL:** `execution_lane.v:36-76`.
- **Notas Manim:** componente `ExecutionLaneDiagram` (composição de
  `ALUShape`, muxes e barramentos).

### Cena 3 — Quatro somas em paralelo (00:17–00:30, 13 s)
- **Objetivo:** paralelismo real: 4 ALUs.
- **Visual:** o diagrama encolhe e é replicado 4 vezes (L0–L3, L0 em
  cima). Ciclo 2 de T1: cada lane recebe `A = 0` (x0) e `B = 1, 2, 3, 4`
  (imediatos); as 4 ALUs mostram "ADD" e produzem 1, 2, 3, 4 ao mesmo
  tempo. Coluna `ex_valid` = 1111.
- **Movimento/transições:** replicação 1 s; valores entram juntos; saídas
  aparecem juntas com flash laranja.
- **Texto na tela (exato):**
  > "Ciclo 2: quatro ALUs somam ao mesmo tempo."
  > "x0 + 1 · x0 + 2 · x0 + 3 · x0 + 4"
- **Rótulos:** "A", "B", "op", "resultado", "ex_valid", "L3…L0".
- **Verilog:** `arithmetic_logic_unit.v:101-103` (dentro do `case (op)`)
  ```verilog
  ALU_ADD: begin
      result = operand_a + operand_b;
  end
  ```
- **Sinais/valores:** `ex_result = {4, 3, 2, 1}` (L3…L0), `ex_valid = 1111`.
- **Relação com o RTL:** `generate for (i = 0; i < 4; ...)` em `execution_unit.v:47`.
- **Notas Manim:** `VerilogPanel("arithmetic_logic_unit.v", 101, 103, anchor="ALU_ADD")`.

### Cena 4 — Nem todo resultado vem da ALU (00:30–00:40, 10 s)
- **Objetivo:** tipos de resultado em EX.
- **Visual:** tabela de 4 linhas que aparece linha a linha; à direita, um
  mux de resultado único (entradas `ALU`, `PC+4`, `imm`) acende a entrada
  usada por cada linha:

  | Instrução | Resultado de EX |
  | --- | --- |
  | `add`, `xor`, `mul`… | ALU |
  | `lw`, `sw` | endereço = rs1 + imm (via ALU) |
  | `jal`, `jalr` | PC + 4 |
  | `lui` | imediato |

- **Movimento/transições:** 2 s por linha.
- **Texto na tela (exato):**
  > "Load e store usam a ALU para calcular o endereço."
  > "JAL guarda PC + 4; LUI guarda o imediato."
- **Rótulos:** "Instrução", "Resultado de EX", "add, xor, mul…", "lw, sw", "jal, jalr", "lui", "endereço = rs1 + imm (via ALU)", "PC + 4", "imediato", "AUIPC: a ALU soma PC + imediato."
- **Verilog:** `execution_lane.v:70-72` (o `case (wb_sel)` das linhas 69–73)
  ```verilog
  WB_PC_PLUS_4: result = instruction_pc + 32'd4;
  WB_IMMEDIATE: result = immediate;
  default:      result = alu_result;
  ```
- **Sinais/valores:** — (estrutural).
- **Relação com o RTL:** load/store: `alu_op = 0` e `alu_src_imm = 1` no decoder.
- **Notas Manim:** nota de rodapé de 26 px: "AUIPC: a ALU soma PC + imediato."

### Cena 5 — A branch unit (00:40–00:54, 14 s)
- **Objetivo:** como o desvio é avaliado (T1 ciclo 5, lane 1).
- **Visual:** EX no ciclo 5 com 4 tokens: L0 `add x7` (6 + 4 = 10), L1
  `beq x0,x0` (rosa), L2 `addi x8,x0,99` (0 + 99), L3 `addi x9,x0,9` (0 + 9).
  O `beq` não escreve registrador: resultado "—". Zoom na branch unit da
  L1: `rs1 = 0`, `rs2 = 0` → comparador "=" → `taken = 1`; somador
  `PC 0x1C + imm 8 = 0x24` → `target = 0x24`.
- **Movimento/transições:** comparador acende (0,6 s), somador (0,6 s).
- **Texto na tela (exato):**
  > "A branch unit compara rs1 e rs2 e calcula o alvo."
  > "beq x0, x0: sempre tomado → alvo 0x1C + 8 = 0x24"
- **Rótulos:** "branch unit · L{lane}", "taken = 1", "alvo".
- **Verilog:** `branch_unit.v:32-33` e `branch_unit.v:41`
  ```verilog
  wire [31:0] target_base = is_jalr ? rs1_value : instruction_pc;
  wire [31:0] target_sum  = target_base + immediate;
  // ...
  BEQ:     taken = equal;
  ```
- **Sinais/valores:** T1 ciclo 5: `ex_lane_taken = 0010`, alvo L1 = 0x24.
- **Relação com o RTL:** `lane_taken`/`lane_target` (`execution_unit.v:83-84`).
- **Notas Manim:** manter L0, L2, L3 visíveis em 50% de opacidade.

### Cena 6 — Previsto × real: recuperação (00:54–01:12, 18 s)
- **Objetivo:** detecção do mispredict e efeitos.
- **Visual:** à direita, painel "Previsto: 0x20 (não tomado, BTB vazio)"
  (contorno tracejado rosa: um palpite do Fetch) vs "Real: 0x24"
  (contorno sólido laranja: calculado em Execute). Entre eles, "≠" e ✕
  vermelho. Então, em sequência:
  1. `kill_mask = 1100` em coluna (bit na altura de cada lane): L2 e L3
     ficam com contorno cinza, ✕ e texto apagado; os resultados 99 e 9
     ficam apagados (calculados, mas sem destino);
  2. a janela da fila à direita (`0x28`, `0x2C`, que estavam sendo
     emitidas) fica cinza com ✕: "descartadas";
  3. seta rosa do `beq` até o PC: `PC ← 0x24`.
  No tique para o ciclo 6, L0 (`add x7`) e L1 (`beq`) seguem para
  Memory/Writeback; os anulados saem (FadeOut).
- **Movimento/transições:** cada efeito ≈ 2 s; os anulados fazem `FadeOut` no tique.
- **Texto na tela (exato):**
  > "Previsto: 0x20. Real: 0x24. A previsão errou."
  > "Anula as lanes mais jovens: kill_mask = 1100"
  > "Esvazia a fila e recomeça a busca em 0x24."
- **Rótulos:** "Previsto", "Real", "não tomado · BTB vazio", "tomado · calculado em Execute", "kill_mask", "Fila", "PC", "descartadas", "0x24 será buscado de novo", "seguem para Mem/WB".
- **Verilog:** `branch_recovery.v:48-49`, depois `branch_recovery.v:70-72`
  ```verilog
  assign lane_mispredict[g] = resolve_valid[g] &&
                              (predicted_next != actual_next[g*32 +: 32]);
  ```
  ```verilog
  assign kill_mask[1] = lane_mispredict[0];
  assign kill_mask[2] = |lane_mispredict[1:0];
  assign kill_mask[3] = |lane_mispredict[2:0];
  ```
- **Sinais/valores:** T1 ciclo 5: `mispredict = 1`, `mispredict_lane = 1`,
  `mispredict_target = 0x24`, `kill_mask = 1100`; grupo emitido no ciclo
  (`issue_valid = 0011`, PCs 0x28 e 0x2C) descartado.
- **Relação com o RTL:** `central_processing_unit.v:217` (`ex_valid <= 0`),
  `:252` (`ex_effective = ex_valid & ~kill_mask`); `branch_control.v:191-196`.
- **Notas Manim:** 0x24 está **no caminho certo** mas é anulado porque foi
  buscado junto do caminho sequencial; legenda auxiliar 26 px: "0x24 será
  buscado de novo".

### Cena 7 — Custo e segurança (01:12–01:25, 13 s)
- **Objetivo:** consequência arquitetural e penalidade.
- **Visual:** (a) a vida de `addi x8, x0, 99` em 4 cartões: "Em Execute"
  (ciclo 5 · lane 2) → "Resultado calculado" (99) → "Anulada" (`kill_mask`)
  → "Escrita em x8" ("não": em Mem/WB, no ciclo 6, a lane chega com
  `valid = 0`); `RegisterFile` com x7, x8, x9 no estado final (x8 = 0
  destacado; x9 = 9 vem da re-execução de 0x24); painel
  `ex_effective = ex_valid & ~kill_mask`. (b) mini diagrama de pipeline
  (Fetch, Decode/Issue, Execute × ciclos 5–8): Execute vazio nos ciclos 6
  e 7 ("bolha") e 0x24 chegando a Execute no ciclo 8.
- **Movimento/transições:** cartões 1 s cada; preenchimento das colunas
  0,6 s por ciclo, com o tique do relógio.
- **Texto na tela (exato):**
  > "x8 nunca é escrito: o caminho errado não chega ao estado."
  > "Custo: a instrução certa chega a Execute 3 ciclos depois."
- **Rótulos:** "Em Execute", "Resultado calculado", "Anulada", "Escrita em x8", "não", "ciclo {c} · lane {lane}", "Mem/WB, ciclo {c}: válida = 0", "estado final", "Fetch", "Decode/Issue", "Execute", "ciclo", "bolha", "vazia", "espera", "descartadas", "2 ciclos sem instrução em Execute", "3 ciclos depois".
- **Verilog:** `central_processing_unit.v:252`
  ```verilog
  wire [3:0] ex_effective = ex_valid & ~kill_mask;
  ```
- **Sinais/valores:** T1: 0x24 em EX no ciclo 8 (estava no ciclo 5, anulada); EX vazio nos ciclos 6 e 7; estado final x8 = 0.
- **Relação com o RTL:** `tests/central_processing_unit_tb.v:76` (`registers[8] !== 0` → falha).
- **Notas Manim:** grade mínima de pipeline (`CycleGrid`).

### Cena 8 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "4 lanes · resultados em paralelo · desvios conferidos em Execute"
  > "Próximo: Hazards e Forwarding"
- **Notas Manim:** `SeriesOutro`.

Soma: 4 + 13 + 13 + 10 + 14 + 18 + 13 + 5 = **90 s**.

## F. Exemplo de execução

T1 ([reference-traces.md §1.1](../reference-traces.md#11-tabela-ciclo-a-ciclo)):

| Ciclo | L0 | L1 | L2 | L3 | Evento |
| --- | --- | --- | --- | --- | --- |
| 2 | `addi x1` → 1 | `addi x2` → 2 | `addi x3` → 3 | `addi x4` → 4 | 4 ALUs em paralelo |
| 5 | `add x7` → 10 | `beq` tomado → 0x24 | `addi x8` → 99 (anulada) | `addi x9` → 9 (anulada) | mispredict L1, `kill_mask = 1100` |
| 6 | bolha | bolha | bolha | bolha | fetch em 0x24 |
| 7 | bolha | bolha | bolha | bolha | emissão de 0x24, 0x28, 0x2C |
| 8 | `addi x9` → 9 | `addi x11` → 3 | `addi x10` → 1 | — | caminho correto |

## G. Critérios de validação

- [x] 4 ALUs (uma por lane), não uma compartilhada — `execution_unit.v:47-65`.
- [x] Resultados 1, 2, 3, 4 no ciclo 2; `add x7` = 10 no ciclo 5.
- [x] Alvo do `beq` = 0x24; previsão = NT (BTB vazio no ciclo 1, quando foi buscado).
- [x] `kill_mask = 1100` (lanes 2 e 3), não `1110` nem `1000`.
- [x] A lane do desvio (L1) e a mais antiga (L0) **não** são anuladas.
- [x] O grupo sendo emitido no mesmo ciclo (0x28, 0x2C) é descartado.
- [x] x8 = 0 no estado final; nenhuma escrita em x8 em nenhum ciclo.
- [x] Penalidade descrita como "chega 3 ciclos depois" (ciclo 5 → 8), com 2 ciclos de Execute vazio (6 e 7).
- [x] Não afirmar que `execution_unit.redirect` é usado na CPU (está desconectado).

(Conferidos por `videos/tests/test_ep04.py`.)

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 estrutural · 3 traço T1 c2 · 4 estrutural (tabela de tipos de resultado) · 5 traço T1 c5 · 6 traço T1 c5 → c6 · 7 traço T1 c5–8 + estado final · 8 encerramento.
- **Cria:** `ALUShape`, `MuxShape`, `ExecutionLaneDiagram`, `ExecuteLanes`, `PredictionPanel` (previsto × real), `KillMask`, `CycleGrid` (`videos/src/rainv/components/execute.py`).
- **Reutiliza:** `MaskColumn` (EP03), `InstrToken`, `RegisterFile`, `VerilogPanel`, `ClockIndicator`, `CaptionBand`, `PipelineMiniMap`.
- **Reutilizado por:** EP06 (endereço vindo de EX), EP07 (mispredicts do `blt` e do `jal`).
- **Revisão G3** (2026-12-05): durações redistribuídas (cenas 2–4 encurtadas, cena 7 de 9 → 13 s para separar "resultado calculado" × "escrita"), mux único na cena 4, fila à direita na cena 6, cartões da vida de `addi x8` e grade de 3 estágios na cena 7. Detalhes em [AUDIT_G3_EP04.md](../../AUDIT_G3_EP04.md).
