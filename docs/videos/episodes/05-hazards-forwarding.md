# EP 05 — Hazards e Forwarding

> Duração-alvo: 90 s · Formato: 1920×1080, 30 fps · Narração pt-BR complementar ([05-hazards-forwarding-narration.md](05-hazards-forwarding-narration.md))
> Status: **implementado** (G1 e G2 em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md); G3 em [AUDIT_G3_EP05.md](../../AUDIT_G3_EP05.md), 2026-12-05; G4 pendente em [AUDIT_G4_EP05.md](../../AUDIT_G4_EP05.md)) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)
> Especificação visual: [05-hazards-forwarding-visual.md](05-hazards-forwarding-visual.md) · Dados: `videos/data/t1_forwarding.json` (T1) e `videos/data/t2_forwarding.json` (T2, programa `hazards`)

## A. Objetivo didático

1. Um valor calculado ainda não está no banco de registradores quando a
   instrução seguinte precisa dele (**hazard RAW**).
2. **Forwarding**: o RAIN-V entrega o valor direto do resultado de
   **Execute** ou de **Memory/Writeback** à instrução que está sendo
   emitida, sem escrever antes no banco.
3. Se duas escritas em voo têm o mesmo registrador, vale a **mais jovem**
   pela ordem de programa — mesmo que ela ainda não tenha o dado, e mesmo
   que a mais antiga esteja numa lane de número maior.
4. Um **load** em Execute só tem o endereço: quem depende dele espera
   **1 ciclo** (**stall load-use**); a espera é da janela de emissão, não
   da CPU inteira.
5. No ciclo seguinte, o banco ainda guarda o valor antigo (7), e o
   forwarding escolhe o novo (0x55).

## B. Pré-requisitos

- EP03 (RAW dentro do grupo, emissão em prefixo, máscaras), EP04 (resultado
  de EX; load calcula endereço em EX).

## C. Conceitos técnicos

Hazards de dados (RAW; por que WAR não ocorre num in-order); bypass /
forwarding; fontes de escrita em voo; prioridade por idade (ordem de
programa); escrita superada; stall; bolha; load-use. Verilog: `generate`
para montar fontes; laços com prioridade (`!hit` para manter a primeira
ocorrência); máscaras de bits.

| Distinção | No RAIN-V | Onde |
| --- | --- | --- |
| **instrução bloqueada** | lane com operando pendente sem cobertura (`pending_block`) | `issue_unit.v:21` |
| **prefixo emitível** | as lanes prontas **antes** da primeira bloqueada; as de trás esperam (em ordem) | `issue_unit.v:24-30` |
| **fila preservada** | a janela não é consumida (`pop_count = 0`): as mesmas 4 instruções no ciclo seguinte; a busca só para com a fila cheia | `front_end.v:16-17, 123`; `central_processing_unit.v:204-212` (`stall`) |
| **bolha** | ID/EX recebe `ex_valid = issue_valid = 0000`; Execute fica vazio no ciclo seguinte, enquanto EX e Mem/WB seguem em passo único | `central_processing_unit.v:17, 215-219` |
| **resultado encaminhado** | `rs*_values` vêm de uma fonte, não do banco; o banco só muda na borda | `forwarding_unit.v:32-45`, `register_bank.v:36-45` |

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/central_processing_unit.v` | 139–150 | `source_write`, `source_rd`, `source_has_data`, `source_data` | 8 fontes: EX (0–3) e MEM/WB (4–7), lane 3 → 0, mais jovem primeiro |
| `src/central_processing_unit.v` | 152–163 | `superseded`, `pending_source`, `forward_source` | escrita superada |
| `src/hazard_detection_unit.v` | 31–46 | `pending_rs1/rs2` | operando depende de escrita em voo |
| `src/forwarding_unit.v` | 32–52 | `hit_rs1/2`, `rs1_values`, `rs*_resolved` | bypass, prioridade e "pronto" |
| `src/issue_unit.v` | 21–39 | `pending_block`, `consumed`, `stall_request` | bloqueio da lane, prefixo, stall |
| `src/register_bank.v` | 34–45 | — | escrita só na borda, sem bypass |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Visual:** logotipo e título; o mini-mapa (**Decode/Issue** e **Execute** acesos) entra quando o logotipo sai.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 05 · Hazards e Forwarding"

### Cena 2 — O valor ainda não chegou (00:04–00:14, 10 s)
- **Objetivo:** mostrar o hazard RAW (T1, ciclos 2–4).
- **Visual:** grade instrução × ciclo com `add x5, x1, x2` (0x10) e
  `add x6, x5, x3` (0x14); colunas dos ciclos 2, 3 e 4. `add x5`:
  Decode/Issue (c2), Execute (c3), Mem/WB (c4) e uma estrela na borda do fim
  do ciclo 4 ("x5 no banco"). `add x6`: Decode/Issue no c2 ("espera · mesmo
  grupo", a dependência dentro do grupo do EP03), emitida no c3 com a marca
  vermelha "precisa de x5"; seta vermelha tracejada do c3 até a estrela.
- **Texto na tela (exato):**
  > "add x6 precisa de x5 no ciclo 3."
  > "O banco só recebe x5 no fim do ciclo 4."
- **Rótulos:** "ciclo", "Decode/Issue", "Execute", "Mem/WB", "espera · mesmo grupo", "x5 no banco", "precisa de x5".
- **Sinais/valores:** T1: `raw_group` = 0110 no c2 (`add x6` na L1); `issue_valid` = 0001 no c2 e no c3; `add x5` em Mem/WB no c4, escrita na borda que encerra o c4.
- **Relação com o RTL:** `register_bank` escreve na borda e não faz bypass (`register_bank.v:7`, comentário, e 36–45).

### Cena 3 — Forwarding de dois lugares (00:14–00:28, 14 s)
- **Objetivo:** mostrar os dois caminhos de forwarding (T1 ciclo 3).
- **Visual:** Decode/Issue | Execute | Memory/Writeback com as 4 lanes (L0
  em cima), cada resultado com o número da sua fonte; à direita, o banco
  (x3, x5). Abaixo, os dois operandos da L0 da janela (`add x6, x5, x3`):
  `rs1 · x5` e `rs2 · x3`, cada um com um mux de entradas "banco" e
  forwarding. Seta amarela de EX L0 (`add x5` = **3**, fonte 3) até o mux de
  rs1; depois, de Mem/WB L2 (`addi x3` = **3**, fonte 5) até o de rs2. O
  valor do banco (0) fica esmaecido e riscado.
- **Texto na tela (exato):**
  > "Forwarding: o valor é desviado direto de onde ele já existe."
  > "x5 = 3 vem de Execute · x3 = 3 vem de Memory/Writeback"
- **Rótulos:** "Decode/Issue", "Execute", "Memory/Writeback", "banco", "rs1 · x5", "rs2 · x3", "fonte", "mesmo ciclo", "programa T1", "programa hazards (T2)".
- **Verilog:** `forwarding_unit.v:35-37`
  ```verilog
  if (uses_rs1[i] && !hit_rs1[i] &&
      (rs1[i*5 +: 5] == source_rd[p*5 +: 5])) begin
      rs1_values[i*32 +: 32] = source_data[p*32 +: 32];
  ```
- **Sinais/valores:** T1 ciclo 3: `forward_source = 11111000`,
  `hit_rs1 = 0001`, `hit_rs2 = 0011`; x5 da fonte 3 (EX L0), x3 da fonte 5 (Mem/WB L2); banco x5 = x3 = 0.
- **Relação com o RTL:** o mux de forwarding fica no estágio
  Decode/Issue; Execute recebe operandos prontos no registrador ID/EX.
- **Notas Manim:** as setas terminam **nos muxes de Decode/Issue** (não em Execute).

### Cena 4 — Oito fontes, a mais jovem vence (00:28–00:40, 12 s)
- **Objetivo:** organização das fontes e prioridade por idade, com o caso real do T2.
- **Visual:** os números das 8 fontes acendem em ordem 0 → 7 (Execute L3 →
  L0, depois Mem/WB L3 → L0); legenda "0 = escrita mais jovem → 7 = mais
  antiga". Troca para o T2, ciclo 5: `lw x5, 0x100(x0)` em EX L0 (fonte 3) e
  `addi x5, x0, 7` em Mem/WB L3 (fonte 4) escrevem o mesmo x5. A fonte 4 é
  riscada: "superada".
- **Texto na tela (exato):**
  > "8 escritas em voo: 4 em Execute, 4 em Memory/Writeback."
  > "Duas escritas no mesmo registrador? Vale a mais jovem."
- **Rótulos:** "0 = escrita mais jovem → 7 = mais antiga", "superada", "q < p: q é mais jovem que p".
- **Verilog:** `central_processing_unit.v:158-160`
  ```verilog
  if (source_write[q] && source_write[p] &&
      (source_rd[q*5 +: 5] == source_rd[p*5 +: 5]))
      superseded[p] = 1'b1;
  ```
- **Sinais/valores:** T2 ciclo 5: `source_write` nas fontes 3 e 4, ambas com rd = x5; `superseded` = fonte 4.
- **Relação com o RTL:** `localparam integer LANE = 3 - g` (linha 140) ordena as fontes da mais jovem para a mais antiga. A lane 3 de Mem/WB é **mais antiga** que a lane 0 de Execute.

### Cena 5 — Load-use: esperar 1 ciclo (00:40–00:54, 14 s)
- **Objetivo:** stall de load-use (T2, ciclo 5 → 6).
- **Visual:** o mesmo diagrama. O resultado do `lw` em EX recebe "endereço"
  e "dado: ?". Os operandos `rs1 · x5` e `rs2 · x5` da L0 (`add x6, x5, x5`):
  as entradas encaminhadas ficam apagadas (nenhuma fonte tem dado: a fonte 4
  está superada e a fonte 3 é o load). As outras lanes da janela esmaecem.
  Cadeado ao lado de `add x6` (L0); coluna `issue_valid` = 0000 e o selo "stall". No tique, o
  `lw` passa a Mem/WB (lê 0x55), o `addi x5` escreve 7 no banco, Execute
  recebe uma bolha e a janela fica igual ("mesma janela").
- **Texto na tela (exato):**
  > "Em Execute, o load só tem o endereço: o dado não existe."
  > "Stall de 1 ciclo: a janela espera; Execute e Mem/WB seguem."
- **Rótulos:** "endereço", "dado: ?", "issue_valid", "L3…L0", "stall", "bolha", "mesma janela".
- **Verilog:** `central_processing_unit.v:162-163` (destaque: 163)
  ```verilog
  wire [7:0] pending_source = source_write & ~superseded;
  wire [7:0] forward_source = pending_source & source_has_data;
  ```
- **Sinais/valores:** T2 ciclo 5: `pending_rs1 = pending_rs2 = 0001`,
  `forward_source = 00000000`, `rs1_resolved = rs2_resolved = 1110`,
  `issue_valid = 0000`, `stall_request = 1`. Ciclo 6: Execute vazio, a mesma janela (0x20–0x2C), x5 = 7 no banco.
- **Relação com o RTL:** fonte superada (152–160) + `pending_source` /
  `forward_source` (162–163; `source_has_data = !ex_mem_read`) + `issue_unit` (`pending_block`, `stall_request`).

### Cena 6 — O 7 fica para trás (00:54–01:08, 14 s)
- **Objetivo:** no ciclo 6, o banco ainda tem o valor antigo; o forwarding escolhe o novo.
- **Visual:** as entradas "banco" dos dois muxes mostram **7** ("valor
  antigo"); setas amarelas de Mem/WB L0 (`lw x5` → **0x55**, fonte 7) até os
  dois muxes; o 7 fica visível, esmaecido e riscado; as
  saídas mostram 0x55. O cadeado abre e `issue_valid` = 0001. No tique,
  `add x6` chega a Execute com 0x55 + 0x55 = 0xAA, e o banco recebe x5 = 0x55
  (só agora).
- **Texto na tela (exato):**
  > "No ciclo 6, o banco ainda tem x5 = 7: valor antigo."
  > "O forwarding entrega 0x55, de Memory/Writeback; o 7 não é usado."
  > "x6 = 0x55 + 0x55 = 0xAA"
- **Rótulos:** "valor antigo", "issue_valid".
- **Verilog:** `forwarding_unit.v:37-38` (destaque: 37)
  ```verilog
  rs1_values[i*32 +: 32] = source_data[p*32 +: 32];
  hit_rs1[i] = 1'b1;
  ```
  (a liberação usa `forwarding_unit.v:51`, `rs1_resolved = ~uses | hit | ~pending`.)
- **Sinais/valores:** T2 ciclo 6: `bank_rs1 = bank_rs2 = 7` (L0),
  `forward_source = 10000000`, `hit_rs1 = hit_rs2 = 0001`, `rs*_values` = 0x55,
  `issue_valid = 0001`. Ciclo 7: `add x6` em EX L0, resultado 0xAA; x5 = 0x55 no banco.
- **Notas Manim:** sem a regra da escrita superada o `add` receberia 7 no ciclo 5 e
  calcularia 14 — **não** mostrar esse cenário como se acontecesse.

### Cena 7 — Só quem depende espera (01:08–01:17, 9 s)
- **Objetivo:** o stall é da lane bloqueada **em diante**; o prefixo pronto sai (T2, ciclo 9).
- **Visual:** salto para o ciclo 9: janela `nop`, `nop`, `add x9, x8, x8`,
  `sw x9, 0x10C(x0)`; `lw x8, 0x104(x0)` em EX L1 (fonte 2, sem dado) e
  `addi x8, x0, 3` em Mem/WB L1 (fonte 6, superada). Cadeado na L2; coluna
  `issue_valid` = 0011; a L3 "espera (em ordem)".
- **Texto na tela (exato):**
  > "Ciclo 9: o prefixo pronto sai; o resto espera, em ordem."
- **Rótulos:** "issue_valid", "espera (em ordem)".
- **Sinais/valores:** T2 ciclo 9: `pending_block = 0100`, `consumed = issue_valid = 0011`, `stall_request = 0`; ciclo 10: `add x9` recebe 0x66 da fonte 6.

### Cena 8 — Resumo (01:17–01:25, 8 s)
- **Objetivo:** consolidar.
- **Visual:** tabela de 3 linhas, entra linha a linha:

  | Situação | Solução | Custo |
  | --- | --- | --- |
  | produtor em Execute ou Mem/WB | forwarding | 0 ciclos |
  | produtor de ALU no mesmo grupo | espera 1 ciclo + forwarding | 1 ciclo |
  | produtor é load em Execute | stall | 1 ciclo |

- **Texto na tela (exato):** (o conteúdo da tabela acima)
- **Rótulos:** "Situação", "Solução", "Custo".
- **Sinais/valores:** linha 1: T1 c3; linha 2: T1 c2 → c3; linha 3: T2 c5 → c6 (e as demais esperas por load do T2, todas de 1 ciclo por load).

### Cena 9 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "Forwarding sempre que possível · stall só quando o dado não existe"
  > "Próximo: Memory e Writeback"

Soma: 4 + 10 + 14 + 12 + 14 + 14 + 9 + 8 + 5 = **90 s**.

## F. Exemplo de execução

**T1, ciclo 3** ([reference-traces §1.2](../reference-traces.md#12-forwarding-detalhado-t1)):
`add x6, x5, x3` recebe x5 = 3 (EX L0, fonte 3) e x3 = 3 (Mem/WB L2,
fonte 5); calcula 6 no ciclo 4.

**T2, ciclos 4–7** ([reference-traces §2.1](../reference-traces.md#21-load-use-com-escrita-superada-ciclos-47)):

| Ciclo | Decode/Issue | Execute | Memory/Writeback | Banco x5 | Decisão |
| --- | --- | --- | --- | --- | --- |
| 4 | `lw x5` | 0x0C–0x18 (inclui `addi x5 = 7`, L3) | 0x04, 0x08 | 0 | emite `lw` |
| 5 | `add x6,x5,x5` | `lw x5` (endereço 0x100) | `addi x5 = 7` (superada) | 0 | stall |
| 6 | `add x6,x5,x5` | bolha | `lw x5` → 0x55 | **7** | emite `add` com 0x55 |
| 7 | `sw x6, 0x108(x0)` … | `add x6` = 0xAA | — | 0x55 | emite com x6 encaminhado |

**T2, ciclo 9:** janela `nop`, `nop`, `add x9, x8, x8`, `sw x9`; `lw x8` em EX L1 →
`issue_valid` = 0011; no ciclo 10, `add x9` recebe 0x66 (fonte 6).

## G. Critérios de validação

- [x] As setas de forwarding terminam no estágio **Decode/Issue**.
- [x] Fontes: 0–3 = Execute L3→L0; 4–7 = Mem/WB L3→L0 (`central_processing_unit.v:140`).
- [x] T1 ciclo 3: x5 de EX, x3 de Mem/WB, ambos = 3.
- [x] T2 ciclo 5: stall (não forwarding do 7); ciclo 6: banco = 7, mux = 0x55; final x6 = 0xAA.
- [x] Load-use custa **1** ciclo; só a lane bloqueada e as seguintes esperam.
- [x] O banco só muda na borda que encerra o ciclo da escrita.
- [x] x0 nunca é fonte de forwarding.
- [x] Não afirmar que existe hazard WAR nem que o RAIN-V renomeia registradores.

(Conferidos por `videos/tests/test_ep05.py`.)

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 traço T1 c2–4 · 3 traço T1 c3 · 4 estrutural (ordem das fontes) + traço T2 c5 · 5 traço T2 c5 → c6 · 6 traço T2 c6 → c7 · 7 traço T2 c9 · 8 resumo · 9 encerramento. Nenhuma cena é ilustrativa.
- **Cria:** `ForwardingDatapath` (estágios + fontes numeradas + banco), `OperandMux` (mux por operando, com entrada do banco e entrada encaminhada), `forward_path` (seta ortogonal da fonte ao mux), `HazardGrid` (instrução × ciclo) e `strike` (risco horizontal de valor descartado) (`videos/src/rainv/components/forwarding.py`).
- **Reutiliza:** `MaskColumn` (EP03), `InstrToken`, `RegisterFile`, `VerilogPanel`, `ClockIndicator`, `CaptionBand`, `PipelineMiniMap`, `lock_icon`, `cross_icon`.
- **Reutilizado por:** EP06 (forwarding do dado do load), EP07.
- **Revisão G3** (2026-12-05): cena 5 original dividida em 5 (stall, c5) e 6 (o 7 contra o 0x55, c6); cena 4 passou de ilustrativa a traço real (T2 c5); nova cena 7 (prefixo emitível, T2 c9); a antiga cena 6 (`raw_chain`, "131 instruções em 132 ciclos") saiu. Detalhes em [AUDIT_G3_EP05.md](../../AUDIT_G3_EP05.md).
