# EP 06 — Memory e Writeback: o resultado vira estado

> Duração-alvo: 90 s · Formato: 1920×1080, 30 fps · Narração pt-BR complementar ([06-memory-writeback-narration.md](06-memory-writeback-narration.md))
> Status: **implementado** (G1 e G2 em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md); G3 em [AUDIT_G3_EP06.md](../../AUDIT_G3_EP06.md), 2026-12-05; G4 pendente em [AUDIT_G4_EP06.md](../../AUDIT_G4_EP06.md)) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)
> Especificação visual: [06-memory-writeback-visual.md](06-memory-writeback-visual.md) · Dados: `videos/data/t2_memory_writeback.json` (T2, programa `hazards`) e `videos/data/t1_memory_writeback.json` (T1)

## A. Objetivo didático

1. O endereço de um load ou store já chega pronto de **Execute** (rs1 +
   imediato); Memory e Writeback são **um só estágio**.
2. Um **load** lê a RAM e o dado vai para o registrador; um **store** muda a
   RAM **na borda** e não escreve registrador.
3. A RAM tem **4 portas reais**: nenhum acesso espera por outro (não há
   arbitragem nem stall de memória). Lane inválida não faz pedido.
4. Dentro de um grupo vale a **ordem de programa**: um load vê o store de
   uma lane mais antiga **no mesmo ciclo**, nunca o de uma mais jovem.
5. O writeback escolhe o resultado (Execute ou memória) e só escreve se a
   instrução é válida, escreve registrador, não teve erro de acesso e rd ≠ x0.
6. **Aposentar** = sair válida de Memory/Writeback, em ordem, até 4 por
   ciclo. Aposentar não é escrever: desvios e stores aposentam sem escrever
   registrador; uma instrução anulada nunca chega válida aqui — não há
   "escrever e desfazer".

## B. Pré-requisitos

- EP04 (endereço calculado em EX; `kill_mask`), EP05 (forwarding a partir de Mem/WB).

## C. Conceitos técnicos

Load/store unit; alinhamento; memória multiporta; dependência de memória
(store→load no mesmo ciclo); escrita síncrona com byte enable; writeback;
estado arquitetural; aposentadoria in-order. Verilog: `genvar` aninhado
gerando uma cadeia de leitura por lane; laço de escrita com atribuição
não bloqueante (a lane mais jovem vence por byte).

| Distinção | No RAIN-V | Onde |
| --- | --- | --- |
| **endereço** | o resultado de Execute (`mem_result`) entra como `effective_address` | `central_processing_unit.v:262, 279` |
| **pedido à RAM** | `requests = access_valid & lane_valid & safe_prefix`; lane inválida ou sem load/store não pede | `memory_subsystem_4wide.v:50-51, 63-80` |
| **4 portas, sem arbitragem** | `grant = request_valid`, `stalled_requests = 0`, `issue_allow_mask = 1111` | `memory_arbiter.v:26-28` |
| **bypass store→load** | a porta da lane r começa na palavra da RAM e aplica, em ordem, os stores válidos das lanes `o < r` no mesmo endereço | `memory_4wide.v:54-70` |
| **escrita na RAM** | na borda, lanes 0 → 3 com atribuição não bloqueante: a mais jovem vence por byte | `memory_4wide.v:74-85` |
| **escrita no banco** | `write_enable = valid & reg_write & ~exception & rd ≠ x0`; o dado vem de `wb_sel` | `writeback_unit.v:29-38` |
| **aposentadoria** | `retire_valid = mem_valid`; `perf_retired += popcount(retire_valid)` | `central_processing_unit.v:293-294, 324` |

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/central_processing_unit.v` | 256–271 | `mem_valid`, `mem_result`, `mem_store_data`, `mem_wb_sel` | registrador EX/MEM (`mem_valid <= ex_effective`) |
| `src/central_processing_unit.v` | 277–291 | `effective_address`, `exception_mask` | memória e writeback; PC+4 e imediato já escolhidos em EX (linha 289) |
| `src/central_processing_unit.v` | 293–294, 324 | `retire_valid`, `perf_retired` | aposentadoria e contador |
| `src/memory_subsystem_4wide.v` | 44–62, 63–100 | `lsu`, `safe_prefix`, `requests`, `load_valid` | 4 LSUs; bloqueio após falha; pedidos |
| `src/load_store_unit.v` | 27–85 | `aligned_address`, `store_mask`, `load_result`, `access_valid` | formatação e alinhamento |
| `src/memory_arbiter.v` | 26–28 | `grant`, `stalled_requests` | sem arbitragem |
| `src/memory_4wide.v` | 15, 36–38, 54–70, 74–85 | `address_valid`, `stage`, `hit` | sem reset; bypass por lane; escrita na borda |
| `src/writeback_unit.v` | 29–38 | `wb_sel`, `write_enable` | seleção e habilitação |
| `src/register_bank.v` | 39–43 | — | 4 escritas, lane mais jovem vence |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Visual:** logotipo e título; o mini-mapa (**Memory/Writeback** aceso) entra quando o logotipo sai.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 06 · Memory e Writeback: o resultado vira estado"

### Cena 2 — Entrada em Memory/Writeback (00:04–00:14, 10 s)
- **Objetivo:** situar as colunas do estágio e a origem do endereço (T2, ciclo 6).
- **Visual:** o estágio é montado da esquerda para a direita: moldura
  "Memory/Writeback" com as 4 lanes; a instrução que chegou de Execute
  (`lw x5, 0x100(x0)` na L0; as outras lanes vazias); a coluna "de Execute"
  com **0x100** e a nota "endereço" e a soma "0 + 0x100" (rs1 + imediato,
  calculada em Execute no ciclo 5); "dado do store"; a "RAM de dados"
  (recorte 0x100–0x110, nota "5 de 256 palavras") com uma porta de entrada
  e uma de saída por lane; "lido", "para o banco", "escreve?" e o banco
  (x5 = 7, x8). Selo "programa hazards (T2)" e relógio no ciclo 6.
- **Texto na tela (exato):**
  > "Execute já calculou o endereço: rs1 + imediato."
  > "Memory e Writeback são um só estágio."
- **Rótulos:** "Memory/Writeback", "de Execute", "endereço", "dado do store", "RAM de dados", "5 de 256 palavras", "lido", "para o banco", "escreve?", "banco", "L3…L0", "programa hazards (T2)".
- **Sinais/valores:** T2 c5: `x_exec` L0 `operand_a = 0`, `operand_b = 0x100`, `alu_result = 0x100`; c6: `mem_valid = 0001`, `mem_result` L0 = 0x100.
- **Relação com o RTL:** `.effective_address(mem_result)` (`central_processing_unit.v:279`); o registrador EX/MEM (linhas 256–271) separa Execute de Memory/Writeback; não há registrador entre a RAM e o writeback.

### Cena 3 — Load e store (00:14–00:30, 16 s)
- **Objetivo:** o que um load e um store fazem no estágio (T2, ciclos 6 → 7 e 9 → 10).
- **Visual:** ciclo 6: a porta da L0 acende, a ligação dentro da RAM vai à
  linha 0x100, a porta de saída entrega **0x55** em "lido"; "para o banco"
  0x55 com a fonte "memória"; `escreve?` = 0001. Tique: x5 passa de 7 a
  0x55. Salto (M8) ao ciclo 9: L0 `sw x6, 0x108(x0)` (de Execute 0x108,
  dado do store 0xAA, nota "na borda"), L1 `addi x8, x0, 3` (fonte
  "Execute"), L2 e L3 `nop` (nota "rd = x0"); a porta da L0 vai à linha
  0x108, sem saída; em "para o banco", o store fica "—" (nota "store");
  `escreve?` = 0010. Tique: M[0x108] passa de 0 a 0xAA e x8 recebe 3 na
  mesma borda.
- **Texto na tela (exato):**
  > "Load: a RAM devolve o dado, que vai para o registrador."
  > "Store: a RAM muda na borda; nenhum registrador é escrito."
- **Rótulos:** "memória", "Execute", "na borda", "store", "rd = x0".
- **Sinais/valores:** c6: `request = 0001`, `read_word` L0 = 0x55, `load_result` = 0x55, `wb_sel` = 1, `write_enable = 0001`, x5: 7 → 0x55 (c7). c9: `request = 0001`, `store = 0001`, `byte_mask` = 1111, `store_word` = 0xAA, `write_enable = 0010` (x8 = 3); c10: M[0x108] = 0xAA, x8 = 3.
- **Relação com o RTL:** leitura combinacional; escrita na borda (`memory_4wide.v:15, 75-85`); o store não tem `reg_write` (decoder), então `write_enable` = 0.

### Cena 4 — Quatro portas (00:30–00:40, 10 s)
- **Objetivo:** 4 acessos possíveis por ciclo, sem arbitragem (estrutural) + o pedido real do ciclo 10.
- **Visual:** as 4 portas de entrada e saída acendem em sequência (L0 → L3).
  Painel `memory_arbiter.v:26-28`. Depois, o ciclo 10 (já na tela): só a L1
  (`lw x8, 0x104(x0)`) pede; os `nop` (L0, L2) não pedem; a L3 está vazia.
  Rótulo "observado no programa hazards: até 2 acessos por ciclo".
- **Texto na tela (exato):**
  > "Quatro lanes, quatro portas: nenhum acesso espera por outro."
  > "Lane inválida não faz pedido: não lê nem escreve a RAM."
- **Rótulos:** "observado no programa hazards: até 2 acessos por ciclo".
- **Verilog:** `memory_arbiter.v:26-28`
  ```verilog
  assign grant = request_valid;
  assign stalled_requests = 4'b0000;
  assign issue_allow_mask = 4'b1111;
  ```
- **Sinais/valores:** c10: `mem_valid = 0111`, `request = 0010`, `read_word` L1 = 0x66. Máximo de `request` nos 40 ciclos de T2: 2 (só no ciclo 23).
- **Relação com o RTL:** `raw_requests = access_valid & lane_valid` (`memory_subsystem_4wide.v:63`); a LSU recebe `mem_read & lane_valid` (linhas 50–51). Quatro acessos no mesmo ciclo são **estruturais**: nenhum traço desta série mostra mais de 2.
- **Notas Manim:** não desenhar árbitro como bloco que escolhe; não mostrar fila nem espera.

### Cena 5 — sw e lw no mesmo ciclo, mesmo endereço (00:40–01:00, 20 s)
- **Objetivo:** ordem de programa dentro do grupo (T2, ciclo 23).
- **Visual:** salto (M8) ao ciclo 23: L0 `sw x13, 0x110(x0)` (de Execute
  0x110, dado do store 0x77), L1 `lw x14, 0x110(x0)` (de Execute 0x110);
  L2 e L3 vazias. RAM: 0x100 = 0x55, 0x104 = 0x66, 0x108 = 0xAA, 0x10C =
  0xCC, **0x110 = 0**; nota "zerada pelo banco de testes · o RTL não tem
  reset". As duas portas vão à linha 0x110; o store da L0 recebe "na
  borda". Em R-MID, a cadeia da porta da L1: "palavra da RAM" **0** →
  "store da L0 · mesmo endereço" **0x77** → "lido pela L1" **0x77**; em
  "lido", 0x77. Painel `memory_4wide.v:59-62` (destaque `older<r`). Tique:
  M[0x110] passa a 0x77 e x14 a 0x77, na mesma borda.
- **Texto na tela (exato):**
  > "No mesmo ciclo, o lw vê o sw da lane mais antiga."
  > "Nunca o de uma lane mais jovem: é a ordem do programa."
  > "Na borda: M[0x110] = 0x77 e x14 = 0x77."
- **Rótulos:** "zerada pelo banco de testes · o RTL não tem reset", "palavra da RAM", "store da L0 · mesmo endereço", "lido pela L1".
- **Verilog:** `memory_4wide.v:59-62` (destaque: 59)
  ```verilog
  for (older=0; older<r; older=older+1) begin: FORWARD
      wire hit = request_valid[older] && write_enable[older] &&
                 address_valid[older] &&
                 (address[older*32 +: 32] == address[r*32 +: 32]);
  ```
- **Sinais/valores:** T2 c23: `mem_valid = 0011`; L0 `store` = 1, `store_word` = 0x77, `byte_mask` = 1111, endereço 0x110; L1 `request` = 1, `ram_word` (estágio 0) = 0, `x_bypass` (L1←L0) = 1, `read_word` = 0x77, `load_result` = 0x77; `write_enable = 0010` (x14 = 0x77). c24: M[0x110] = 0x77, x14 = 0x77.
- **Relação com o RTL:** a RAM grava na borda (`memory_4wide.v:75-85`), mas a leitura combinacional já inclui o bypass. Duas stores no mesmo byte: vence a mais jovem (laço 0 → 3 com `<=`) — regra do RTL que **não** ocorre neste traço.
- **Notas Manim:** M[0x110] antes da borda é 0 porque o testbench zera a
  RAM (`tests/cpu_program_tb.v:67`; o tracer faz o mesmo) e nenhum store
  anterior do programa escreve em 0x110. O RTL **não** tem reset da RAM;
  não afirmar que a memória "começa zerada" por hardware. A L3 tem
  `hit` (L3←L0) = 1 no traço, mas está inválida: sem pedido, a porta lê 0
  (`memory_4wide.v:57, 70`) — não mostrar.

### Cena 6 — Writeback (01:00–01:13, 13 s)
- **Objetivo:** seleção do resultado e condições de escrita (T2, ciclo 25).
- **Visual:** tique 24 → 25 (o ciclo 24 tem Mem/WB vazio): L0 `add x15, x14,
  x14` (de Execute 0xEE), L1 `lw x16, 0x110(x0)` (de Execute 0x110; a
  porta lê 0x77 da linha 0x110, já gravada). Em R-MID, um mux por lane com
  entradas "Execute" e "memória": L0 escolhe Execute (0xEE; memória = 0),
  L1 escolhe memória (0x77; Execute = 0x110, o endereço). "para o banco":
  0xEE ("Execute") e 0x77 ("memória"). Painel `writeback_unit.v:36-38`;
  `escreve?` = 0011. Tique: x15 = 0xEE e x16 = 0x77 na mesma borda.
- **Texto na tela (exato):**
  > "O writeback escolhe: resultado de Execute ou dado da memória."
  > "Escreve só se: válida, escreve registrador, sem erro e rd ≠ x0."
- **Rótulos:** "Execute", "memória", "para o banco".
- **Verilog:** `writeback_unit.v:36-38`
  ```verilog
  if (valid_in[i] && reg_write_in[i] && !exception_mask[i]
      && rd_in[i*5 +: 5]!=5'd0)
      write_enable[i]=1;
  ```
- **Sinais/valores:** T2 c25: `wb_sel` L0 = 0, L1 = 1; `load_result` L0 = 0, L1 = 0x77; `mem_result` L0 = 0xEE, L1 = 0x110; `wb.data` = 0xEE, 0x77; `write_enable = 0011`. c26: x15 = 0xEE, x16 = 0x77.
- **Relação com o RTL:** na CPU, PC+4 e imediato já foram selecionados em
  EX; as entradas `pc_plus4` e `upper_immediate` do writeback recebem
  `mem_result` (`central_processing_unit.v:289`). `exception_mask` só
  vale para load/store com erro (linha 287); nenhum ocorre nos traços.

### Cena 7 — Aposentadoria (01:13–01:25, 12 s)
- **Objetivo:** aposentadoria in-order, contagem, e aposentar ≠ escrever (T1).
- **Visual:** troca de programa (selo "programa T1"; o relógio sai). Linha do
  tempo dos ciclos 0–18 × lanes (L0 em cima), percorrida coluna a coluna:
  ● "aposenta e escreve", ○ "aposenta sem escrever", ✕ "anulada em
  Execute" (nos ciclos 6, 10, 15 e 18: lanes anuladas pelo `kill_mask` do
  ciclo anterior, presentes em Mem/WB com `mem_valid = 0`). Sob cada coluna,
  o número de aposentadas no ciclo ("por ciclo"). Ao final, "17 aposentadas
  · 12 escritas · 19 ciclos". Painel `central_processing_unit.v:293-294`.
- **Texto na tela (exato):**
  > "Aposentar = sair válida de Memory/Writeback, sempre em ordem."
  > "Aposentadas ≠ escritas: 17 saíram, só 12 escreveram registrador."
- **Rótulos:** "programa T1", "ciclo", "aposenta e escreve", "aposenta sem escrever", "anulada em Execute", "por ciclo", "17 aposentadas · 12 escritas · 19 ciclos".
- **Verilog:** `central_processing_unit.v:293-294`
  ```verilog
  assign retire_valid = mem_valid;
  assign retire_pc = mem_pc;
  ```
- **Sinais/valores:** cronograma de T1 (ciclo: PCs): 3 (00 04 08 0C), 4 (10),
  5 (14), 6 (18 1C), 9 (24 28 2C), 10 (30), 13 (2C), 14 (30 2C), 15 (30),
  18 (34); sem escrita: `beq` (c6), `blt` (c10, c14, c15), `jal x0` (c18).
  `perf_retired` soma `popcount(retire_valid)` na borda (16 no ciclo 18; 17
  depois da borda que encerra o ciclo 18). Anuladas: c6 L2–L3 (0x20, 0x24),
  c10 L1–L3, c15 L1, c18 L1–L3. No ciclo 6, a L2 (`addi x8, x0, 99`) tem
  `wb.data` = 99, mas `write_enable` = 0: o dado nunca é escrito.
- **Relação com o RTL:** sem stall depois da emissão + `kill_mask` só em
  lanes mais jovens ⇒ stores e escritas do caminho errado nunca chegam
  válidos a MEM/WB ([memory-writeback.md §3.4](../../architecture/memory-writeback.md#34-banco-de-registradores-e-aposentadoria)).

### Cena 8 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "4 portas · ordem de programa · aposentadoria em ordem"
  > "Próximo: um programa completo, ciclo a ciclo"

Soma: 4 + 10 + 16 + 10 + 20 + 13 + 12 + 5 = **90 s**.

## F. Exemplo de execução

**T2, ciclos 21–25** ([reference-traces §2.2](../reference-traces.md#22-store--load-no-mesmo-grupo-e-load-use-em-cadeia-ciclos-2127)):

| Ciclo | Mem/WB | Pedidos | Leitura | Escrita no banco (borda) | RAM depois da borda |
| --- | --- | --- | --- | --- | --- |
| 22 | 0x64 `add x12`, 0x68 `addi x13 = 0x77` | 0000 | — | x12, x13 | M[0x110] = 0 |
| 23 | 0x6C `sw x13, 0x110`, 0x70 `lw x14, 0x110` | 0011 | L1: RAM 0 → bypass L0 → **0x77** | x14 = 0x77 | **M[0x110] = 0x77** |
| 24 | — | 0000 | — | — | — |
| 25 | 0x74 `add x15 = 0xEE`, 0x78 `lw x16, 0x110` | 0010 | L1: RAM **0x77** (sem bypass) | x15 = 0xEE, x16 = 0x77 | — |

**T1** (aposentadoria): cronograma da cena 7, igual ao de
`tests/central_processing_unit_tb.v:31-40`.

## G. Critérios de validação

- [x] RAM com **4 portas**, leitura combinacional, escrita na borda; sem arbitragem nem stall.
- [x] Store→load: o load lê **0x77** no mesmo ciclo (L0 store, L1 load), com a RAM ainda em 0.
- [x] Afirmação "nunca o de uma lane mais jovem" sustentada por `older<r`.
- [x] Condições de `write_enable` exatamente as 4 do código.
- [x] Cronograma de aposentadoria idêntico ao testbench; 0x20 nunca aposenta.
- [x] Aposentadas (17) ≠ escritas (12) no T1; `perf_retired` confere.
- [x] MEM e WB tratados como **um** estágio.
- [x] Não afirmar reset da RAM; "4 acessos" só como capacidade estrutural.
- [x] Não mencionar cache, store buffer, exceções precisas ou traps.

(Conferidos por `videos/tests/test_ep06.py`.)

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 estrutural + traço T2 c5–6 · 3 traço T2 c6 → 7 e c9 → 10 · 4 estrutural + traço T2 c10 · 5 traço T2 c23 → 24 · 6 traço T2 c24 → 25 → 26 · 7 traço T1 c0–18 · 8 encerramento. Nenhuma cena é ilustrativa.
- **Cria:** `MemWBView` (estágio por lane com colunas e portas), `RamBlock` (recorte da RAM; escrita só no tique), `BypassChain` (cadeia de uma porta de leitura), `WritebackMux` (mux por lane) e `RetireTimeline` (ciclo × lane) (`videos/src/rainv/components/memwb.py`).
- **Reutiliza:** `MaskColumn` (EP03), `InstrToken`, `RegisterFile`, `VerilogPanel`, `ClockIndicator`, `CaptionBand`, `PipelineMiniMap`.
- **Reutilizado por:** EP07 (linha do tempo de aposentadoria e contadores).
- **Revisão G3** (2026-12-05): a antiga cena 3 (bytes e little-endian, T3 em estado final) saiu — não há traço ciclo a ciclo do programa `memory` e a estrutura de 8 cenas da Fase 11 não deixa tempo; "4 acessos em qualquer combinação" passou a capacidade estrutural (máximo observado: 2); o exemplo de writeback passou de T1 c3 para T2 c9 e c25 (ALU × memória, store, x0); a seta de forwarding da antiga cena 4 saiu (EP05); a aposentadoria ganhou ○/✕ e a contagem; narração adicionada. Detalhes em [AUDIT_G3_EP06.md](../../AUDIT_G3_EP06.md).
