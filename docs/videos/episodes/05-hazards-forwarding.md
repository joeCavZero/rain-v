# EP 05 — Hazards e Forwarding

> Duração-alvo: 90 s · Formato: 1920×1080, 60 fps · Sem narração
> Status: revisado-técnico (G1 e G2 aprovados em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md), 2026-12-04; G3 formal pendente) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)

## A. Objetivo didático

1. Um valor calculado ainda não está no banco de registradores quando a
   instrução seguinte precisa dele (**hazard RAW**).
2. **Forwarding**: o RAIN-V entrega o valor direto do resultado de
   **Execute** ou de **Memory/Writeback** à instrução sendo emitida.
3. Um **load** em Execute só tem o endereço: quem depende dele espera
   **1 ciclo** (**stall load-use**).
4. Se duas escritas em voo têm o mesmo registrador, vale a **mais jovem** —
   mesmo que ela ainda não tenha o dado.

## B. Pré-requisitos

- EP03 (RAW dentro do grupo, emissão em prefixo), EP04 (resultado de EX;
  load calcula endereço em EX).

## C. Conceitos técnicos

Hazards de dados (RAW; por que WAR não ocorre num in-order); bypass /
forwarding; prioridade por idade; stall; bolha; load-use. Verilog:
`generate` para montar fontes; laços com prioridade (`!hit` para manter a
primeira ocorrência); máscaras de bits.

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/central_processing_unit.v` | 139–150 | `source_write`, `source_rd`, `source_has_data`, `source_data` | 8 fontes: EX (0–3) e MEM/WB (4–7), mais jovem primeiro |
| `src/central_processing_unit.v` | 152–163 | `superseded`, `pending_source`, `forward_source` | escrita superada |
| `src/hazard_detection_unit.v` | 31–46 | `pending_rs1/rs2` | operando depende de escrita em voo |
| `src/forwarding_unit.v` | 32–52 | `hit_rs1/2`, `rs1_values`, `rs*_resolved` | bypass e "pronto" |
| `src/issue_unit.v` | 21–24, 39 | `pending_block`, `stall_request` | bloqueio da lane |
| `src/register_bank.v` | 34–45 | — | escrita só na borda |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Visual:** `SeriesIntro`; mini-mapa com **Decode/Issue** e **Execute** acesos.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 05 · Hazards e Forwarding"
- **Notas Manim:** `SeriesIntro(5, ...)`.

### Cena 2 — O valor ainda não chegou (00:04–00:16, 12 s)
- **Objetivo:** mostrar o hazard RAW entre grupos.
- **Visual:** diagrama de pipeline (linhas = instruções, colunas = ciclos
  2–5) com `add x5,x1,x2` (0x10) e `add x6,x5,x3` (0x14). Para `add x5`:
  Decode/Issue (c2), Execute (c3), Mem/WB (c4) — uma estrela verde na borda
  do fim do ciclo 4 ("x5 gravado no banco"). Para `add x6`: Decode/Issue
  no ciclo 3, com seta vermelha "precisa de x5 agora".
- **Movimento/transições:** colunas preenchidas ciclo a ciclo (1 s cada);
  a seta vermelha aponta para trás no tempo e pisca.
- **Texto na tela (exato):**
  > "add x6 precisa de x5 no ciclo 3."
  > "O banco só recebe x5 no fim do ciclo 4."
- **Verilog:** nenhum.
- **Sinais/valores:** T1: `add x5` aposenta no ciclo 4; `add x6` é emitido no ciclo 3.
- **Relação com o RTL:** `register_bank` escreve na borda e não faz bypass (`register_bank.v:7`, comentário, e 34–45).
- **Notas Manim:** `PipelineDiagram` com cores de estágio.

### Cena 3 — Forwarding de dois lugares (00:16–00:34, 18 s)
- **Objetivo:** mostrar os dois caminhos de forwarding (T1 ciclo 3).
- **Visual:** diagrama horizontal Decode/Issue → [ID/EX] → Execute →
  [EX/MEM] → Mem/WB, com o banco sob Decode/Issue. Em Decode/Issue, token
  `add x6, x5, x3`. Em Execute, L0 `add x5` com resultado **3**. Em
  Mem/WB, L2 `addi x3` com valor **3**. Duas `ForwardArrow`s amarelas
  tracejadas voltam para Decode/Issue: de EX para o operando `rs1 (x5)`,
  de Mem/WB para `rs2 (x3)`. O valor do banco (0 para x5, antigo) aparece
  riscado.
- **Movimento/transições:** seta de EX (0,8 s), pausa 2 s, seta de Mem/WB
  (0,8 s); valores "pousam" nos campos do token.
- **Texto na tela (exato):**
  > "Forwarding: o valor é desviado direto de onde ele já existe."
  > "x5 = 3 vem de Execute · x3 = 3 vem de Memory/Writeback"
- **Verilog:** `forwarding_unit.v:35-39`
  ```verilog
  if (uses_rs1[i] && !hit_rs1[i] &&
      (rs1[i*5 +: 5] == source_rd[p*5 +: 5])) begin
      rs1_values[i*32 +: 32] = source_data[p*32 +: 32];
      hit_rs1[i] = 1'b1;
  end
  ```
- **Sinais/valores:** T1 ciclo 3: `forward_source = 11111000`,
  `hit_rs1 = 0001`, `hit_rs2 = 0011`; x5 da fonte 3 (EX L0), x3 da fonte 5 (Mem/WB L2).
- **Relação com o RTL:** o mux de forwarding fica no estágio
  Decode/Issue; Execute recebe operandos prontos no registrador ID/EX.
- **Notas Manim:** deixar claro que as setas terminam **em Decode/Issue**
  (não em Execute). Rótulo pequeno sob as setas: "mesmo ciclo".

### Cena 4 — Oito fontes, a mais jovem vence (00:34–00:46, 12 s)
- **Objetivo:** organização das fontes e prioridade por idade.
- **Visual:** coluna com 8 caixas numeradas 0–7: "0–3: Execute L3→L0",
  "4–7: Mem/WB L3→L0", com uma seta lateral "mais jovem → mais antiga".
  Exemplo abstrato: duas caixas com `x5` (fonte 2 e fonte 6); a fonte 6 é
  riscada.
- **Movimento/transições:** caixas entram de cima para baixo (0,2 s cada);
  risco na fonte 6 (0,6 s).
- **Texto na tela (exato):**
  > "8 escritas em voo: 4 em Execute, 4 em Memory/Writeback."
  > "Duas escritas no mesmo registrador? Vale a mais jovem."
- **Verilog:** `central_processing_unit.v:158-160`
  ```verilog
  if (source_write[q] && source_write[p] &&
      (source_rd[q*5 +: 5] == source_rd[p*5 +: 5]))
      superseded[p] = 1'b1;
  ```
- **Sinais/valores:** ilustrativo (sem ciclo específico).
- **Relação com o RTL:** `localparam integer LANE = 3 - g` (linha 140) ordena as fontes da mais jovem para a mais antiga.
- **Notas Manim:** usar `q < p` como legenda de 26 px sob o código: "q é mais jovem que p".

### Cena 5 — Load-use: esperar 1 ciclo (00:46–01:06, 20 s)
- **Objetivo:** stall de load-use e a regra da escrita superada (T2, ciclos 4–6).
- **Visual:** mesmo diagrama horizontal da cena 3. Assembly no canto:
  `0x18 addi x5, x0, 7` · `0x1C lw x5, 0x100(x0)` · `0x20 add x6, x5, x5`.
  - **Ciclo 5:** Decode/Issue: `add x6, x5, x5`. Execute: `lw x5` com
    etiqueta "endereço 0x100 · dado: ?". Mem/WB (L3): `addi x5 = 7`.
    A seta de forwarding de Mem/WB (valor 7) começa a ser desenhada e é
    **cortada** com ✕ ("antigo"). O token `add x6` recebe cadeado vermelho;
    `issue_valid = 0000`; ícone "‖ stall".
  - **Ciclo 6:** `lw x5` em Mem/WB lê a RAM: **0x55**; Execute vazio
    (bolha, contorno tracejado). Seta amarela de Mem/WB entrega 0x55 a
    `add x6`; cadeado abre; token desce.
- **Movimento/transições:** ciclo 5 em 10 s, ciclo 6 em 8 s, 2 s de pausa final.
- **Texto na tela (exato):**
  > "Em Execute, o load só tem o endereço. O dado ainda não existe."
  > "O 7 em Memory/Writeback é mais antigo que o load: não serve."
  > "1 ciclo de stall. No ciclo 6, o dado 0x55 chega por forwarding."
- **Verilog:** `central_processing_unit.v:144` e `forwarding_unit.v:51`
  ```verilog
  assign source_has_data[g] = !ex_mem_read[LANE];   // load: dado só em MEM
  // ...
  assign rs1_resolved = (~uses_rs1) | hit_rs1 | (~pending_rs1);
  ```
- **Sinais/valores:** T2 ciclo 5: `pending_rs1 = pending_rs2 = 0001`,
  `forward_source = 00000000`, `rs1_resolved = rs2_resolved = 1110`,
  `issue_valid = 0000`, `stall_request = 1`. Ciclo 6:
  `forward_source = 10000000`, valor 0x55, `issue_valid = 0001`.
  Resultado: x6 = 0xAA.
- **Relação com o RTL:** fonte superada (152–163) + `source_has_data`
  (144) + `issue_unit` (`pending_block`).
- **Notas Manim:** sem a regra da escrita superada o `add` receberia 7 e
  calcularia 14 — **não** mostrar esse cenário como se acontecesse; no
  máximo como legenda condicional de 26 px: "(sem essa regra: 7 + 7 = 14, errado)".

### Cena 6 — O que o forwarding compra (01:06–01:18, 12 s)
- **Objetivo:** dimensionar o efeito com dado de origem identificada.
- **Visual:** dois mini diagramas de pipeline de uma cadeia `addi x1,x1,1`
  ×4: com forwarding, 1 por ciclo; ilustração "sem forwarding" com bolhas
  (rotulada **ilustrativa**). À direita, o número medido.
- **Movimento/transições:** diagramas preenchem em paralelo (0,5 s/ciclo).
- **Texto na tela (exato):**
  > "Com forwarding, cadeias de operações de ALU rodam a 1 por ciclo."
  > "raw_chain: 131 instruções em 132 ciclos"
  > Rodapé (26 px): "Simulação RTL (scripts/test_cpu.sh). Diagrama sem forwarding: ilustrativo."
- **Verilog:** nenhum.
- **Sinais/valores:** T4 `raw_chain`.
- **Relação com o RTL:** RAW no grupo → próxima instrução sai no ciclo seguinte com forwarding de EX.
- **Notas Manim:** não atribuir número de ciclos ao cenário "sem forwarding" (não existe configuração do RTL sem forwarding).

### Cena 7 — Resumo (01:18–01:25, 7 s)
- **Objetivo:** consolidar.
- **Visual:** tabela de 3 linhas, entra linha a linha:

  | Situação | Solução | Custo |
  | --- | --- | --- |
  | produtor em Execute ou Mem/WB | forwarding | 0 ciclos |
  | produtor no mesmo grupo | espera 1 ciclo + forwarding | 1 ciclo |
  | produtor é load em Execute | stall | 1 ciclo |

- **Texto na tela (exato):** (o conteúdo da tabela acima)
- **Verilog:** nenhum.
- **Notas Manim:** 2 s por linha.

### Cena 8 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "Forwarding sempre que possível · stall só quando o dado não existe"
  > "Próximo: Memory e Writeback"
- **Notas Manim:** `SeriesOutro`.

Soma: 4 + 12 + 18 + 12 + 20 + 12 + 7 + 5 = **90 s**.

## F. Exemplo de execução

**T1, ciclo 3** ([reference-traces §1.2](../reference-traces.md#12-forwarding-detalhado-t1)):
`add x6, x5, x3` recebe x5 = 3 (EX L0, fonte 3) e x3 = 3 (Mem/WB L2,
fonte 5); calcula 6 no ciclo 4.

**T2, ciclos 4–7** ([reference-traces §2.1](../reference-traces.md#21-load-use-com-escrita-superada-ciclos-47)):

| Ciclo | Decode/Issue | Execute | Memory/Writeback | Decisão |
| --- | --- | --- | --- | --- |
| 4 | `lw x5` | 0x0C–0x18 (inclui `addi x5 = 7`, L3) | 0x04, 0x08 | emite `lw` |
| 5 | `add x6,x5,x5` | `lw x5` (endereço 0x100) | `addi x5 = 7` (superada) | stall |
| 6 | `add x6,x5,x5` | bolha | `lw x5` → 0x55 | emite `add` com 0x55 |
| 7 | `sw x6, 0x108(x0)` … | `add x6` = 0xAA | — | emite com x6 encaminhado |

## G. Critérios de validação

- [ ] As setas de forwarding terminam no estágio **Decode/Issue**.
- [ ] Fontes: 0–3 = Execute L3→L0; 4–7 = Mem/WB L3→L0 (`central_processing_unit.v:140`).
- [ ] T1 ciclo 3: x5 de EX, x3 de Mem/WB, ambos = 3.
- [ ] T2 ciclo 5: stall (não forwarding do 7); ciclo 6: 0x55; final x6 = 0xAA.
- [ ] Load-use custa **1** ciclo.
- [ ] "131 instruções em 132 ciclos" com rodapé de origem; o cenário sem forwarding marcado como ilustrativo.
- [ ] Não afirmar que existe hazard WAR nem que o RAIN-V renomeia registradores.

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 traço T1 c2–5 · 3 traço T1 c3 · 4 **ilustrativa** (fontes 2 e 6 com x5; selo) · 5 traço T2 c5–6 · 6 dados T4 (`raw_chain`) + diagrama "sem forwarding" **ilustrativo** (selo) · 7 resumo · 8 encerramento.
- **Cria:** `ForwardArrow`, `PipelineDiagram` (completo), ícone de stall.
- **Reutiliza:** `RegisterFile`, `BitMask`, `InstrToken.stall_shake()`, `VerilogPanel`.
- **Reutilizado por:** EP06 (forwarding do dado do load), EP07.
