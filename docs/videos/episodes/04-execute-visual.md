# EP 04 — Especificação visual (G3)

> Roteiro: [04-execution.md](04-execution.md) (G1/G2 aprovados; revisado no G3) ·
> Revisão: [AUDIT_G3_EP04.md](../../AUDIT_G3_EP04.md) · Dados:
> `videos/data/t1_execute.json` (T1, RTL `2d61cd6`, tracer `+frontend +decode +execute`) ·
> Implementação: `videos/src/rainv/scenes/ep04_execute.py`, classe `Ep04Execute` ·
> Narração: [04-execute-narration.md](04-execute-narration.md).
>
> Convenções do EP01, do EP02 e do EP03 ([01-overview-visual.md §0](01-overview-visual.md#0-quadro-regiões-e-unidades)):
> 1 u = 135 px; tamanho da fonte em px; regiões R-TOP/R-MAIN/R-MID/R-CAP de
> [visual-style.md §5](../visual-style.md#5-layout-de-tela); movimento M1–M10
> de [visual-style.md §7.1](../visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios);
> tempo absoluto em segundos. **A lane 0 fica em cima** em todas as vistas.

## 0. Quadro, elementos e dados

### 0.1 Regiões no EP04

| Região | y | Conteúdo no EP04 |
| --- | --- | --- |
| R-TOP | [2,9; 3,5] | mini-mapa (Execute aceso, demais a 30 %) desde o fim da cena 1 (3,7 s, quando o logotipo sai); `ClockIndicator` à direita nas cenas 3, 5, 6 e 7 |
| R-MAIN | [−0,75; 2,85] | diagrama da lane (cena 2); 4 lanes compactas (cenas 3, 5, 6); tabela de tipos de resultado e mux único (cena 4); branch unit ampliada (cena 5); previsto × real, fila e PC (cena 6); cartões, banco e grade de ciclos (cena 7) |
| R-MID | [−2,6; −0,9] | painéis Verilog (cenas 2–7), nota AUIPC (cena 4), rótulos auxiliares |
| R-CAP | [−3,5; −2,75] | até 2 linhas (Inter 36 `TEXT`, centradas, largura ≤ 11 u), na ordem do roteiro |

Natureza das cenas: 3, 5, 6 e 7 são **traço** (T1, ciclos 2 e 5–8); 2 e 4 são estruturais (sem valores);
1 e 8 são abertura e encerramento. Nenhuma cena é ilustrativa (sem selo).

### 0.2 Vista das lanes (cenas 3, 5 e 6)

Todas as linhas ficam nas alturas `layout.lane_y(0…3)` = 2,025 / 1,275 / 0,525 / −0,225, as mesmas do EP03.
Cabeçalhos em y = 2,62 e rodapés em y = −0,725.

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Rótulos "L0"…"L3" | x = −6,4 | mono 26 `TEXT_DIM` |
| `InstrToken` modo `decode` | 2,2 × 0,46 u centrado em x = −5,0 | estágio `ST_EXEC`; o `beq` usa contorno `SIG_BRANCH` |
| Células A e B | 0,62 × 0,46 u em x = −3,05 / −2,4; cabeçalhos "A", "B" | `SURFACE`, borda `GRID` 2 px; valor mono 26 `SIG_DATA` |
| ALU compacta | chevron 0,9 × 0,5 u em x = −1,4 com a operação (mono 26) dentro; cabeçalho "op" | contorno `ST_EXEC` 2 px |
| Resultado | 0,8 × 0,46 u em x = −0,3; cabeçalho "resultado" | valor mono 26 `TEXT`; flash `ST_EXEC` quando aparece; "—" `TEXT_DIM` se não há destino |
| `MaskColumn` `ex_valid` (cena 3) | coluna em x = 1,0, célula 0,42 u; palavra do RTL (lane 3 à esquerda) no rodapé e "L3…L0" Inter 26 abaixo | bit 1: `SIG_OK` 35 % |
| `KillMask` (cena 6) | mesma coluna em x = 1,0; seta de escrita por lane de x = 1,25 a 1,85 | bit 1: `SIG_KILL` 35 %; seta `SIG_OK` (efetiva) ou terminando em barra ⊣ `SIG_KILL` (anulada) |
| Lanes fora de foco (cena 5) | token e células a 50 % | `Dim(…, 0,5)` |

### 0.3 Vistas das cenas 2, 4, 5 (zoom), 6 (direita) e 7

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| `ExecutionLaneDiagram` (cena 2) | todo o diagrama deslocado +0,7 u em x (centrado no quadro; as coordenadas a seguir são antes do deslocamento); título "Uma lane de Execute" (Inter 30) em y = 2,62; entradas rs1 / PC / rs2 / imm em x = −4,3 (y = 2,0 / 1,5 / 0,7 / 0,2); mux A e mux B (trapézios 0,45 × 0,95 u) em x = −3,2; ALU (chevron 1,1 × 1,9 u) em x = −1,3, y = 1,1; mux de resultado (0,45 × 1,3 u) em x = 1,1 com as entradas ALU / PC+4 / imm; "resultado" à direita; branch unit (2,4 × 0,6 u) em x = −1,3, y = −0,35, saídas `taken` e `target` | barramentos `BUS_PX` `TEXT_DIM`; controles (`alu_src_pc`, `alu_src_imm`, `wb_sel`) mono 26 `TEXT_DIM` com linha fina `CONTROL_PX`; ALU `ST_EXEC`; branch unit `SIG_BRANCH`; pulso `SIG_DATA` |
| Tabela de tipos (cena 4) | colunas "Instrução" (x = −6,2, alinhada à esquerda) e "Resultado de EX" (x = −2,6); 4 linhas em y = 1,9 / 1,2 / 0,5 / −0,2 | cabeçalho Inter 30; linhas mono 26 / Inter 26 |
| Mux único (cena 4) | trapézio 0,55 × 1,6 u em x = 4,0, y = 0,85; entradas ALU / PC+4 / imediato em x = 2,8 | entrada usada `ST_EXEC`; as outras `GRID` |
| Nota AUIPC | Inter 26 `TEXT_DIM`, x ≥ 0,6, y = −1,3 | — |
| `BranchZoom` (cena 5) | moldura x ∈ [2,0; 6,6], y ∈ [−0,6; 2,6], título "branch unit · L1"; comparação em y = 1,7 (rs1, rs2 → "=" → `taken = 1`); somador em y = 0,3 (PC, imm → "+" → alvo) | moldura `SIG_BRANCH`; conector rosa da lane 1 até a moldura |
| `PredictionPanel` (cena 6) | rótulos a partir de x = 2,1, caixas em x = 4,0: "Previsto" em y = 2,2 e "Real" em y = 1,15, com valor em caixa e explicação Inter 26 abaixo; "≠" e ✕ à direita, entre as duas linhas | Previsto: tracejado `SIG_BRANCH`; Real: sólido `ST_EXEC`; ≠ e ✕ `SIG_STALL` |
| Fila e PC (cena 6) | "Fila" com 2 tokens `slot` (0x28, 0x2C) em y = −0,15, x = 2,8 / 4,75; "PC" em caixa (0,95 × 0,46 u) em (6,0; 0,55), com o valor observado do ciclo 5 (0x30) trocado por 0x24 | fila `ST_QUEUE`; descartadas: M5; seta rosa Real → PC |
| "0x24 será buscado de novo" | (−5,0; −0,725) | Inter 26 `TEXT_DIM` |
| `LifeCards` (cena 7) | 4 cartões 2,3 × 1,0 u em x = −5,25 / −2,75 / −0,25 / 2,25, y = 1,9, setas entre eles; detalhe "Mem/WB, ciclo 6: válida = 0" abaixo do 4º | cartões `SURFACE`; 4º cartão com "não" em `SIG_STALL` |
| `RegisterFile` (cena 7) | x7, x8, x9, à esquerda em x = 3,8, topo 2,4; "estado final" acima | x8 destacado `SIG_KILL` |
| `CycleGrid` (cena 7) | rótulos Fetch / Decode/Issue / Execute em x = −6,4 (alinhados à esquerda), y = 1,5 / 0,75 / 0,0; "ciclo" e os números dos ciclos acima; seta "3 ciclos depois" do centro da coluna 5 ao da coluna 8; colunas dos ciclos 5–8 em x = −2,6 / −0,6 / 1,4 / 3,4 (células 1,8 × 0,62 u) | conteúdo mono 26; "bolha"/"vazia"/"espera"/"descartadas" Inter 26 `TEXT_DIM`; chaves `SIG_STALL` (bolhas) e `ST_EXEC` (atraso) abaixo |
| Painéis Verilog | alinhados à esquerda em x = −6,4, topo em y = −1,0 (o 2º da cena 5 em x = 2,6) | `VerilogPanel(ligatures=False)` |

### 0.4 Origem de cada valor

| Valor na tela | Origem | Classe |
| --- | --- | --- |
| PCs e textos em Execute | `ex.pc`/`ex.valid`; desmontagem da ROM (`rv32`) | observado / derivado |
| A, B, operação, resultado da ALU | `x_exec.operand_a/b`, `alu_op`, `alu_result` (recalculado e conferido) | observado (conferido) |
| Resultado de EX ("—" sem destino) | `ex.result`; "—" quando `reg_write` = 0 ou rd = x0 | observado |
| `ex_valid` | `ex.valid` | observado |
| `rs1 = 0`, `rs2 = 0`, `taken = 1` | `x_exec.rs1_value/rs2_value`, `ex.taken` | observado |
| PC 0x1C, imm 8, alvo 0x24 | `ex.pc`, `x_exec.immediate`, `x_exec.target` (= pc + imm, conferido) | observado (conferido) |
| Previsto 0x20 | `predicted_taken` = 0 → PC + 4 (`branch_recovery.v:43-44`) | derivado da previsão observada |
| Real 0x24 | `taken` = 1 → alvo | derivado do observado |
| "BTB vazio" | BTB toda inválida no ciclo em que 0x1C foi buscado (`t1_execute.json`, `btb`) | observado |
| `kill_mask` 1100 | `branch.kill_mask` (= `kill_from(lane_mispredict)`, conferido) | observado (conferido) |
| Fila 0x28, 0x2C descartadas | `window.pc` e `issue.valid` = 0011 do ciclo 5; ocupação 0 no ciclo 6 | observado |
| PC ← 0x24 | `pc_load` do ciclo 5 | observado |
| Cartões e "Mem/WB, ciclo 6: válida = 0" | `ex` do ciclo 5; `mem.valid[2]` e `wb.write_enable[2]` do ciclo 6 | observado |
| Banco x7 = 10, x8 = 0, x9 = 9 | `x_regs` do último ciclo | observado |
| Grade dos ciclos 5–8 | `fetch.pc/enable`, `window.pc`/`issue.valid`, `ex.pc`/`ex.valid` | observado |
| "2 ciclos sem instrução", "3 ciclos depois" | `ExecuteTrace.penalty(5)` | derivado do observado |
| Tabela de tipos (cena 4) | `execution_lane.v:69-73`, decoder | estrutural |

Nenhum valor é digitado à mão no código da cena: ciclos, PCs, operandos, máscaras e estados vêm de
`t1_execute.json` (`tests/test_ep04.py` procura literais).

### 0.5 Os quatro estados de uma instrução anulada (cenas 6–7)

| Estado | `addi x8, x0, 99` (L2, ciclo 5) | Como aparece |
| --- | --- | --- |
| presente em Execute | `ex_valid[2]` = 1 | token na lane 2; cartão "Em Execute" |
| anulada | `kill_mask[2]` = 1 | bit 1 em `SIG_KILL`, M5 no token; cartão "Anulada" |
| resultado calculado | `alu_result[2]` = 99 | o 99 continua visível, apagado; cartão "Resultado calculado" |
| escrita efetiva | `ex_effective[2]` = 0 → `mem.valid[2]` = 0 → `write_enable` = 0 | seta de escrita termina em barra; cartão "Escrita em x8: não"; banco x8 = 0 |

## 1. Linha do tempo (absoluta)

| Cena | Início–fim | Natureza | Ciclos |
| --- | --- | --- | --- |
| 1 Abertura | 0,0–4,0 | abertura | — |
| 2 Anatomia de uma lane | 4,0–17,0 | estrutural | — |
| 3 Quatro somas em paralelo | 17,0–30,0 | traço | 2 |
| 4 Nem todo resultado vem da ALU | 30,0–40,0 | estrutural | — |
| 5 A branch unit | 40,0–54,0 | traço | 5 (salto M8 2 → 5) |
| 6 Previsto × real: recuperação | 54,0–72,0 | traço | 5 → 6 (tique) |
| 7 Custo e segurança | 72,0–85,0 | traço | 6 → 7 → 8 (tiques) + estado final |
| 8 Encerramento | 85,0–90,0 | encerramento | — |

### Cena 1 — Abertura (00:00–00:04)

| t | Evento | Duração |
| --- | --- | --- |
| 0,00 | gotas e logotipo (`intro_animations`) | — |
| 0,30 | título "RAIN-V" + subtítulo 01b | 0,4 |
| 3,70 | logotipo e título saem; o mini-mapa (Execute aceso) entra no mesmo instante, para não ficar solto sobre a abertura | 0,3 |

### Cena 2 — Anatomia de uma lane (00:04–00:17)

| t | Evento | Duração |
| --- | --- | --- |
| 4,00 | título "Uma lane de Execute" e as entradas rs1 / PC / rs2 / imm | 0,6 |
| 5,00 | mux A e mux B, com `alu_src_pc` e `alu_src_imm` + legenda 02a | 0,8 |
| 7,00 | ALU e barramentos A, B | 0,8 |
| 9,00 | mux de resultado (ALU / PC+4 / imm, `wb_sel`) e "resultado" | 0,8 |
| 11,00 | branch unit com `taken`, `target` + legenda 02b | 0,8 |
| 12,60 | painel `operand_selection.v:22-23`, destaque das 2 linhas | 0,6 + 0,4 |
| 14,60 | pulso de dados: entradas → mux → ALU → mux de resultado → resultado | 1,4 |
| 16,40 | legendas e painel saem | 0,6 |

### Cena 3 — Quatro somas em paralelo (00:17–00:30) · ciclo 2

| t | Evento | Duração |
| --- | --- | --- |
| 17,00 | o diagrama vira a linha L0 compacta; L1–L3 aparecem; relógio "ciclo 2" | 1,0 |
| 18,20 | 4 tokens (`addi x1…x4`) + legenda 03a | 0,6 |
| 20,00 | A e B das 4 lanes juntos | 0,5 |
| 21,40 | "ADD" nas 4 ALUs | 0,4 |
| 22,80 | os 4 resultados juntos, com flash `ST_EXEC` + legenda 03b | 0,5 |
| 24,20 | coluna `ex_valid` = 1111 e "L3…L0" | 0,5 |
| 25,40 | painel `arithmetic_logic_unit.v:101-103`, destaque da 102 | 0,6 + 0,4 |
| 29,40 | legendas, lanes e painel saem (o relógio fica) | 0,6 |

### Cena 4 — Nem todo resultado vem da ALU (00:30–00:40)

| t | Evento | Duração |
| --- | --- | --- |
| 30,00 | cabeçalhos + mux único; linha 1 (`add, xor, mul…` → ALU) | 0,5 |
| 32,00 | linha 2 (`lw, sw` → endereço, entrada ALU) + legenda 04a | 0,5 |
| 34,00 | linha 3 (`jal, jalr` → PC + 4) + painel `execution_lane.v:70-72` | 0,5 |
| 36,00 | linha 4 (`lui` → imediato) + legenda 04b + destaque da linha 71; nota AUIPC em 36,6 | 0,5 |
| 39,40 | tudo sai (relógio fica) | 0,6 |

### Cena 5 — A branch unit (00:40–00:54) · ciclo 5

| t | Evento | Duração |
| --- | --- | --- |
| 40,00 | salto M8 do relógio 2 → 5; lanes compactas voltam | 0,6 |
| 40,60 | 4 tokens do ciclo 5 (o `beq` em `SIG_BRANCH`) | 0,6 |
| 41,40 | A, B, op e resultados (10, —, 99, 9) | 0,6 |
| 42,80 | L0, L2, L3 a 50 %; conector rosa e moldura "branch unit · L1" + legenda 05a | 0,6 |
| 44,60 | comparação: rs1 = 0, rs2 = 0 → "=" acende → `taken = 1` | 0,6 + 0,6 |
| 46,40 | somador: PC 0x1C + imm 8 → alvo 0x24 | 0,6 + 0,6 |
| 48,20 | legenda 05b | 0,4 |
| 49,40 | painéis `branch_unit.v:32-33` e `branch_unit.v:41` | 0,6 |
| 53,40 | legendas e painéis saem | 0,6 |

### Cena 6 — Previsto × real: recuperação (00:54–01:12) · ciclo 5 → 6

| t | Evento | Duração |
| --- | --- | --- |
| 54,00 | o conteúdo da branch unit sai; as lanes voltam a 100 % | 0,6 |
| 54,60 | "Previsto" 0x20 (tracejado) + "não tomado · BTB vazio" | 0,6 |
| 56,00 | "Real" 0x24 (sólido) + "tomado · calculado em Execute" + legenda 06a | 0,6 |
| 57,40 | "≠" e ✕ | 0,5 |
| 58,80 | painel `branch_recovery.v:48-49`, destaque | 0,6 |
| 60,60 | coluna `kill_mask` (bits 0 0 1 1, palavra 1100, "L3…L0") + legenda 06b | 0,6 |
| 62,00 | M5 em L2 e L3; setas de escrita (passa / barra); painel 48–49 → 70–72 | 0,8 |
| 64,20 | fila: 0x28 e 0x2C com M5, "descartadas" + legenda 06c | 0,6 |
| 65,80 | seta rosa Real → PC; PC ← 0x24 | 0,8 |
| 67,40 | "0x24 será buscado de novo" | 0,4 |
| 69,40 | tique 5 → 6: L0 e L1 saem para a direita ("seguem para Mem/WB"); L2 e L3 FadeOut; colunas vazias | 0,8 |
| 71,40 | tudo sai (relógio fica) | 0,6 |

### Cena 7 — Custo e segurança (01:12–01:25) · ciclos 6 → 8

| t | Evento | Duração |
| --- | --- | --- |
| 72,00 | cartão "Em Execute" (ciclo 5 · lane 2) | 0,5 |
| 72,60 | cartão "Resultado calculado" (99) | 0,5 |
| 73,20 | cartão "Anulada" + legenda 07a | 0,5 |
| 73,80 | cartão "Escrita em x8: não" + "Mem/WB, ciclo 6: válida = 0" | 0,5 |
| 74,80 | banco "estado final" x7 = 10, x8 = 0, x9 = 9 (x8 destacado) | 0,6 |
| 76,00 | painel `central_processing_unit.v:252` | 0,6 |
| 78,20 | cartões, banco e painel saem; grade com colunas 5 e 6 | 0,6 |
| 79,40 | tique 6 → 7, coluna 7 | 0,6 |
| 80,20 | tique 7 → 8, coluna 8 (0x24 chega) | 0,6 |
| 81,00 | chaves "2 ciclos sem instrução em Execute" e "3 ciclos depois" + legenda 07b | 0,6 |
| 84,40 | tudo sai (mini-mapa fica) | 0,6 |

### Cena 8 — Encerramento (01:25–01:30)

| t | Evento | Duração |
| --- | --- | --- |
| 85,00 | mini-mapa cresce 2,4× para o centro; resumo 08a entra em 85,4 | 0,6 / 0,4 |
| 86,50 | "Próximo: Hazards e Forwarding" + pulso no bloco Execute | 0,4 / 0,6 |
| 89,70 | FadeOut final | 0,3 |

## 2. Continuidade

- O mini-mapa nasce na cena 1 e fica em R-TOP até a cena 8. O relógio entra na cena 3 e fica até a cena 7. Na cena 4, que é estrutural, ele continua mostrando o ciclo 2 (como na cena 3 do EP03) e salta para 5 no começo da cena 5.
- Cena 2 → 3: o diagrama se transforma na lane L0 compacta (V-04).
- Cena 4 → 5: salto M8 2 → 5 (V-08).
- Cenas 5 → 6: mesmas lanes, mesma área à direita (a branch unit dá lugar a previsto × real).
- Cena 6 → 7: o tique do fim da cena 6 leva ao ciclo 6, e a cena 7 começa no ciclo 6.
- Transições: um `FadeOut` por objeto (`fade_all_except`), a correção G-10 do EP02.

## 3. Sincronização com a narração

Cada legenda e cada evento novo deixam ≥ 1,5 s de respiro. As falas e seus limites (`end_by`) ficam em
[04-execute-narration.md](04-execute-narration.md) e em `videos/audio/ep04/audio.toml`. Nenhuma fala menciona
um valor antes de ele aparecer na tela.
