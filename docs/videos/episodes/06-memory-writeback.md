# EP 06 — Memory e Writeback: o resultado vira estado

> Duração-alvo: 90 s · Formato: 1920×1080, 60 fps · Sem narração
> Status: revisado-técnico (G1 e G2 aprovados em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md), 2026-12-04; G3 formal pendente) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)

## A. Objetivo didático

1. O estágio Memory/Writeback faz até **4 acessos à RAM por ciclo**, em
   qualquer mistura de loads e stores.
2. Loads/stores de byte e meia palavra usam **little-endian** e extensão de
   sinal ou de zero.
3. Dentro de um grupo vale a **ordem de programa**: um load vê o store de
   uma lane mais antiga **no mesmo ciclo**, nunca o de uma mais jovem.
4. O writeback escolhe o resultado (EX ou memória) e faz até **4 escritas
   no banco na mesma borda**; sair deste estágio = **aposentar**, sempre
   em ordem, e o caminho errado nunca chega aqui.

## B. Pré-requisitos

- EP04 (endereço calculado em EX; `kill_mask`), EP05 (forwarding a partir de Mem/WB).

## C. Conceitos técnicos

Load/store unit; alinhamento; little-endian; memória multiporta;
dependência de memória (store→load); writeback; estado arquitetural;
aposentadoria in-order. Verilog: `genvar` aninhado gerando hardware por
lane e por byte; escrita síncrona com byte enable.

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/central_processing_unit.v` | 256–271, 277–294 | `mem_*`, `retire_valid` | EX/MEM, memória, writeback, aposentadoria |
| `src/memory_subsystem_4wide.v` | 44–62, 63–80 | `lsu`, `safe_prefix` | 4 LSUs; bloqueio após falha |
| `src/load_store_unit.v` | 36–38, 43–49, 57–71 | `shifted_word`, `store_mask` | formatação |
| `src/memory_4wide.v` | 54–71, 75–85 | `stage`, `hit` | bypass por lane; escrita na borda |
| `src/writeback_unit.v` | 29–38 | `wb_sel`, `write_enable` | seleção e habilitação |
| `src/register_bank.v` | 39–43 | — | 4 escritas, lane mais jovem vence |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Visual:** `SeriesIntro`; mini-mapa com **Memory/Writeback** aceso.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 06 · Memory e Writeback: o resultado vira estado"
- **Notas Manim:** `SeriesIntro(6, ...)`.

### Cena 2 — Visão do estágio (00:04–00:16, 12 s)
- **Objetivo:** situar os blocos.
- **Visual:** [EX/MEM] → 4 `LSU` (uma por lane) → `DataMemory` com 4 portas
  (4 setas de leitura/escrita) → `writeback` (mux por lane) → `RegisterFile`
  (4 setas de escrita). Contorno verde do estágio.
- **Movimento/transições:** construção da esquerda para a direita (~2 s por bloco).
- **Texto na tela (exato):**
  > "Até 4 loads e stores por ciclo, em qualquer combinação."
  > "Depois, até 4 escritas no banco de registradores."
- **Verilog:** nenhum.
- **Sinais/valores:** —
- **Relação com o RTL:** `memory_subsystem_4wide` (4 `load_store_unit` + `memory_arbiter` 4→4 + `memory_4wide`).
- **Notas Manim:** o `memory_arbiter` é trivial (`grant = request_valid`); não precisa aparecer.

### Cena 3 — Bytes e little-endian (00:16–00:32, 16 s)
- **Objetivo:** formatação de load/store de byte e meia palavra (T3).
- **Visual:** palavra em 0x200 como 4 células de byte com endereços
  0x200…0x203 contendo `78 56 34 12`; acima, "x8 = 0x12345678 →
  sw x8, 0x200(x0)". Em sequência, 4 loads: cada um destaca os bytes lidos
  e mostra o registrador resultante:
  `lb x11, 0x200` → `0x00000078`; `lbu x12, 0x203` → `0x00000012`;
  `lh x13, 0x202` → `0x00001234`; `lhu x14, 0x200` → `0x00005678`.
- **Movimento/transições:** bytes "saem" da memória e se alinham à
  direita do registrador; preenchimento dos bits altos em cinza (zeros).
  ~3 s por load.
- **Texto na tela (exato):**
  > "Little-endian: o byte menos significativo fica no menor endereço."
  > "lb/lh estendem o sinal; lbu/lhu completam com zeros."
- **Verilog:** `load_store_unit.v:36-38, 44-45`
  ```verilog
  shifted_word = raw_word >> (address[1:0] * 8);
  selected_byte = shifted_word[7:0];
  selected_half = shifted_word[15:0];
  // ...
  3'b000: begin format_ok=1; load_result={{24{selected_byte[7]}},selected_byte}; end  // LB
  3'b001: begin format_ok=1; load_result={{16{selected_half[15]}},selected_half}; end // LH
  ```
- **Sinais/valores:** estado final de referência do programa `memory` (T3).
- **Relação com o RTL:** desalinhado → `misaligned`, sem escrita (`load_store_unit.v:51-53`).
- **Notas Manim:** cena de estado final (não é traço ciclo a ciclo): sem
  `ClockIndicator`, e os 4 loads não devem sugerir ciclos consecutivos. Os 4 valores têm bit de sinal 0, então extensão de sinal e de zero dão o mesmo resultado aqui — a legenda explica a regra, sem afirmar que o exemplo mostra a diferença.

### Cena 4 — Store e load no mesmo ciclo (00:32–00:52, 20 s)
- **Objetivo:** ordem de programa dentro do grupo (T2, ciclo 23).
- **Visual:** estágio com L0 `sw x13, 0x110(x0)` (x13 = 0x77) e L1
  `lw x14, 0x110(x0)`. `DataMemory` mostra M[0x110] = `0x00000000`
  (valor antes da borda). Dentro da RAM, a cadeia de leitura da L1:
  "palavra da RAM (0)" → "store da L0 no mesmo endereço? sim → 0x77" →
  saída 0x77. Depois, tique do clock: M[0x110] passa a 0x77 e x14 = 0x77
  no banco. Uma seta amarela sai do writeback de L1 para Decode/Issue
  (rótulo "forwarding para add x15").
- **Movimento/transições:** cadeia acende estágio a estágio (1 s cada);
  tique; escrita na RAM e no banco simultâneas.
- **Texto na tela (exato):**
  > "No mesmo ciclo, o load enxerga o store da lane mais antiga."
  > "Nunca o de uma lane mais jovem: é a ordem do programa."
- **Verilog:** `memory_4wide.v:59-67`
  ```verilog
  for (older=0; older<r; older=older+1) begin: FORWARD
      wire hit = request_valid[older] && write_enable[older] &&
                 address_valid[older] &&
                 (address[older*32 +: 32] == address[r*32 +: 32]);
      for (byte_no=0; byte_no<4; byte_no=byte_no+1) begin: BYTE
          assign stage[(older+1)*32+byte_no*8 +: 8] =
              (hit && byte_enable[older*4+byte_no])
                  ? write_data[older*32+byte_no*8 +: 8]
                  : stage[older*32+byte_no*8 +: 8];
  ```
  Destacar `older<r` e `hit`.
- **Sinais/valores:** T2 ciclo 23: `mem_valid = 0011`, `mem_write = 0001`
  (L0), `mem_read` L1 = 1; `wb_write_enable = 0010`, `rd = 14`, dado 0x77;
  `forward_source` bit 6 (Mem/WB L1) → `add x15` emitido.
- **Relação com o RTL:** a RAM grava na borda (`memory_4wide.v:75-85`),
  mas a leitura combinacional já inclui o bypass.
- **Notas Manim:** M[0x110] antes da borda é 0 porque o testbench zera a
  RAM (`tests/cpu_program_tb.v:67`) e nenhum store anterior do programa
  `hazards` escreve em 0x110. O RTL **não** tem reset da RAM; não afirmar
  na tela que a memória "começa zerada" por hardware.

### Cena 5 — Writeback: 4 escritas numa borda (00:52–01:06, 14 s)
- **Objetivo:** seleção do resultado e escrita no banco.
- **Visual:** mux por lane com entradas "resultado de Execute" e "dado da
  memória", controlado por `wb_sel`; condições de `write_enable` como
  checklist: ✓ válida · ✓ escreve registrador · ✓ sem erro de acesso ·
  ✓ rd ≠ x0. Exemplo T1 ciclo 3: 4 lanes `addi` → x1..x4 = 1..4 escritos
  juntos na borda.
- **Movimento/transições:** checklist item a item (0,5 s); 4 células do
  banco piscam juntas no tique.
- **Texto na tela (exato):**
  > "O writeback escolhe: resultado de Execute ou dado da memória."
  > "Até 4 registradores escritos na mesma borda. x0 nunca muda."
- **Verilog:** `writeback_unit.v:36-38`
  ```verilog
  if (valid_in[i] && reg_write_in[i] && !exception_mask[i]
      && rd_in[i*5 +: 5]!=5'd0)
      write_enable[i]=1;
  ```
- **Sinais/valores:** T1 ciclo 3: `wb_write_enable = 1111`, rd = 1, 2, 3, 4, dados 1, 2, 3, 4.
- **Relação com o RTL:** na CPU, PC+4 e imediato já foram selecionados em
  EX; as entradas `pc_plus4` e `upper_immediate` do writeback recebem
  `mem_result` (`central_processing_unit.v:289`).
- **Notas Manim:** nota de 26 px: "Duas lanes no mesmo registrador: vence a mais jovem."

### Cena 6 — Aposentar (01:06–01:25, 19 s)
- **Objetivo:** aposentadoria in-order e proteção contra o caminho errado.
- **Visual:** linha do tempo horizontal dos ciclos 0–18 de T1; em cada
  ciclo com aposentadoria, pontos verdes empilhados (um por lane) com os
  PCs. O ponto do PC 0x20 aparece como fantasma cinza no ciclo 6 com ✕ e
  some. Ao final, contador "17 instruções aposentadas · 19 ciclos".
- **Movimento/transições:** a linha do tempo é percorrida em 10 s
  (≈ 0,5 s por ciclo); pausa no ciclo 3 (4 pontos) e no ciclo 6 (fantasma).
- **Texto na tela (exato):**
  > "Aposentar = sair de Memory/Writeback. Só então o efeito é definitivo."
  > "Sempre em ordem de programa — e o caminho errado nunca chega aqui."
- **Verilog:** `central_processing_unit.v:293-294`
  ```verilog
  assign retire_valid = mem_valid;
  assign retire_pc = mem_pc;
  ```
- **Sinais/valores:** cronograma de T1: ciclo 3 (00 04 08 0C), 4 (10),
  5 (14), 6 (18 1C), 9 (24 28 2C), 10 (30), 13 (2C), 14 (30 2C), 15 (30),
  18 (34).
- **Relação com o RTL:** sem stall após a emissão + `kill_mask` só em
  lanes mais jovens ⇒ stores e escritas do caminho errado nunca chegam a
  MEM/WB ([memory-writeback.md §3.4](../../architecture/memory-writeback.md#34-banco-de-registradores-e-aposentadoria)).
- **Notas Manim:** reutiliza dados de `t1_canonical.json`.

### Cena 7 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "4 acessos · ordem de programa · 4 escritas · aposentadoria em ordem"
  > "Próximo: um programa completo, ciclo a ciclo"
- **Notas Manim:** `SeriesOutro`.

Soma: 4 + 12 + 16 + 20 + 14 + 19 + 5 = **90 s**.

## F. Exemplo de execução

- **T3** (bytes): ver [reference-traces §3](../reference-traces.md#3-programa-memory-t3--formatação-de-bytes).
- **T2 ciclo 23** (store→load no mesmo grupo): ver [reference-traces §2.2](../reference-traces.md#22-store--load-no-mesmo-grupo-e-load-use-em-cadeia-ciclos-2127).
  Estado final: M[0x110] = 0x77, x14 = 0x77, x15 = 0xEE.
- **T1** (aposentadoria): cronograma da cena 6, verificado por
  `tests/central_processing_unit_tb.v:31-40`.

## G. Critérios de validação

- [ ] RAM com **4 portas**, leitura combinacional, escrita na borda.
- [ ] Bytes de 0x12345678 em 0x200–0x203 = `78 56 34 12`; resultados de
      lb/lbu/lh/lhu conforme T3.
- [ ] Store→load: o load lê **0x77** no mesmo ciclo (L0 store, L1 load).
- [ ] Afirmação "nunca o de uma lane mais jovem" sustentada por `older<r`.
- [ ] Condições de `write_enable` exatamente as 4 do código.
- [ ] Cronograma de aposentadoria idêntico ao testbench; 0x20 nunca aposenta.
- [ ] MEM e WB tratados como **um** estágio.
- [ ] Não mencionar cache, store buffer, exceções precisas ou traps.

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 estrutural · 3 estado final T3 (sem `ClockIndicator`: os 4 loads não são mostrados como ciclos consecutivos) · 4 traço T2 c23 · 5 traço T1 c3 · 6 traço T1 c0–18 · 7 encerramento.
- **Cria:** `DataMemory` (com vista de bytes), `LSU` (bloco simples), linha do tempo de aposentadoria.
- **Reutiliza:** `RegisterFile`, `ForwardArrow`, `ClockIndicator`, `VerilogPanel`.
- **Reutilizado por:** EP07 (linha do tempo de aposentadoria e painel de contadores).
