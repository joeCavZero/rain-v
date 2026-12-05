# EP 06 — Especificação visual (G3)

> Roteiro: [06-memory-writeback.md](06-memory-writeback.md) (G1/G2 aprovados; revisado no G3) ·
> Revisão: [AUDIT_G3_EP06.md](../../AUDIT_G3_EP06.md) · Dados:
> `videos/data/t2_memory_writeback.json` (T2, programa `hazards`, 40 ciclos) e
> `videos/data/t1_memory_writeback.json` (T1, 19 ciclos), RTL `2d61cd6`, tracer
> `+frontend +decode +execute +forward +memory` ·
> Implementação: `videos/src/rainv/scenes/ep06_memory_writeback.py`, classe `Ep06MemoryWriteback` ·
> Componentes: `videos/src/rainv/components/memwb.py` · Leitura do traço: `videos/src/rainv/utils/memwb.py`
> (`MemWBTrace`) · Narração: [06-memory-writeback-narration.md](06-memory-writeback-narration.md).
>
> Convenções do EP01–EP05 ([01-overview-visual.md §0](01-overview-visual.md#0-quadro-regiões-e-unidades)):
> 1 u = 135 px; tamanho da fonte em px; regiões R-TOP/R-MAIN/R-MID/R-CAP de
> [visual-style.md §5](../visual-style.md#5-layout-de-tela); movimento M1–M10
> de [visual-style.md §7.1](../visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios);
> tempo absoluto em segundos. **A lane 0 fica em cima** em todas as vistas.

## 0. Quadro, elementos e dados

### 0.1 Regiões no EP06

| Região | y | Conteúdo no EP06 |
| --- | --- | --- |
| R-TOP | [2,9; 3,5] | mini-mapa (Mem/WB aceso) desde 3,7 s; nas cenas 2–6, à direita, o selo "programa hazards (T2)" e o `ClockIndicator`; na cena 7, só o selo "programa T1" |
| R-MAIN | [−0,75; 2,85] | `MemWBView` (cenas 2–6); `RetireTimeline` e o contador (cena 7) |
| R-MID | [−2,6; −0,9] | painéis Verilog; nota da RAM sem reset; rótulo "observado…"; `BypassChain` (cena 5); dois `WritebackMux` (cena 6); legenda ●/○/✕ (cena 7) |
| R-CAP | [−3,5; −2,75] | até 2 linhas (Inter 36 `TEXT`, centradas), na ordem do roteiro |

Natureza das cenas: 2–6 são **traço T2** (ciclos 5–6, 6 → 7, 9 → 10, 10, 23 → 24, 24 → 25 → 26), com
partes estruturais (colunas, 4 portas) declaradas como tal; 7 é **traço T1** (ciclos 0–18); 1 e 8 são
abertura e encerramento. Nenhuma cena é ilustrativa. Saltos de ciclo são M8 (o relógio salta; a RAM
troca os valores sem o destaque de escrita); tiques são M7 (RAM e banco piscam `ST_MEMWB`, M6).

### 0.2 Estágio Memory/Writeback (cenas 2–6) — `MemWBView`

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Moldura | x ∈ [−6,15; 5,0], y ∈ [−0,5; 2,4]; cabeçalho "Memory/Writeback" (Inter 30) alinhado à esquerda em y = 2,64 | contorno `ST_MEMWB` 2 px, 70 % |
| Lanes | `ROW_Y` do EP03 (2,025 / 1,275 / 0,525 / −0,225); "L0"…"L3" em x = −6,42 | mono 26 `TEXT_DIM` |
| Instrução (EX/MEM) | `InstrToken` centrado em x = −4,95 | estágio `memwb`; lane inválida: nada |
| "de Execute" | célula 0,85 × 0,42 em x = −3,15: `mem_result` (para load/store, o endereço) | mono 26 `SIG_DATA` |
| "dado do store" | x = −1,85: `store_data` do store; "—" nas demais; nota "na borda" (Inter 26 `ST_MEMWB`) sob o store aplicado | idem |
| "RAM de dados" (`RamBlock`) | x ∈ [−0,95; 1,05], y ∈ [−0,45; 2,35]; linhas 0x100…0x110 em y = 2,05 − 0,48 k (endereço em x = −0,45, valor em x = 0,5); nota "5 de 256 palavras" no rodapé | contorno `ST_MEMWB` 3 px; linha acessada: contorno `ST_MEMWB` (cena 5: `SIG_FORWARD` antes do acesso) |
| Portas | por lane: seta de entrada (coluna do store → RAM) e de saída (RAM → "lido"); ligação dentro da RAM: porta → linha do endereço (e linha → porta de saída, só em leitura) | apagada `GRID`; com pedido `ST_MEMWB` 3 px |
| "lido" | x = 1,65: `read_word` (o que a porta devolve, já com o bypass); "—" sem leitura | mono 26 |
| "para o banco" | x = 2,75: `wb.data` da lane que tem `reg_write`; "—" nas demais | mono 26 |
| Fonte / motivo | x = 3,72: "Execute" (`ST_EXEC`) ou "memória" (`ST_MEMWB`) se `write_enable`; senão o motivo: "store", "rd = x0" (`TEXT_DIM`) | Inter 26 |
| "escreve?" | `MaskColumn` (EP03) em x = 4,6; rodapé "L3…L0" em x = 3,7 | bit 1 `SIG_OK` |
| Banco | `RegisterFile` a partir de x = 5,25, topo 2,45, células 0,65 × 0,46; 2 registradores por cena (x5/x8; x13/x14; x15/x16) | escrita só no tique (M6) |

### 0.3 R-MID

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Painéis Verilog | x = −6,4; topo −0,95 (`memory_4wide.v:59-62`, 4 linhas: topo −0,65, para não invadir R-CAP); cena 7: x = 0,6 | `VerilogPanel(ligatures=False)`; destaque `ST_MEMWB` (cena 5: `SIG_FORWARD`) |
| Notas | x = −6,4, y = −1,15: "zerada pelo banco de testes · o RTL não tem reset"; "observado no programa hazards: até 2 acessos por ciclo" | Inter 26 `TEXT_DIM` |
| `BypassChain` (cena 5) | x a partir de −6,4, y = −1,75; nós "palavra da RAM" → "store da L0 · mesmo endereço" → "lido pela L1", título 0,38 u acima de cada nó | contornos `SIG_DATA` / `SIG_FORWARD` / `ST_MEMWB` |
| `WritebackMux` (cena 6) | L0 em x = −6,4, L1 em x = 0,4; y = −1,75; entradas "Execute" (em cima) e "memória"; saída "para o banco" | escolhida: `ST_EXEC` ou `ST_MEMWB`; a outra esmaecida (`Dim` 0,45), legível |

### 0.4 Aposentadoria (cena 7) — `RetireTimeline`

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Colunas | ciclos 0–18, x de −5,55 a 6,3 (passo ≈ 0,66); números em y = 2,65; rótulo "ciclo" à esquerda | mono 26 `TEXT_DIM` |
| Linhas | L0…L3 em y = 2,15 / 1,65 / 1,15 / 0,65, guias `GRID` 1 px | — |
| Marcas | ● raio 0,15 `ST_MEMWB` cheio (aposenta e escreve); ○ contorno `ST_MEMWB` (aposenta sem escrever); ✕ `SIG_STALL` sobre círculo tracejado `TEXT_DIM` (anulada em Execute) | — |
| "por ciclo" | contagem `popcount(retire_valid)` sob cada coluna, y = 0,1 | mono 30; 0 em `TEXT_DIM` |
| Contador | "17 aposentadas · 12 escritas · 19 ciclos", y = −0,45, centrado | Inter 30 |
| Legenda | x = −6,4, y = −1,1 / −1,55 / −2,0 | Inter 26 `TEXT_DIM` |

### 0.5 Origem de cada valor

| Valor na tela | Origem | Classe |
| --- | --- | --- |
| Instruções em Mem/WB | `mem.valid`/`mem.pc` + ROM (`rv32`) | observado |
| "de Execute", soma "0 + 0x100" | `x_mem.result`; `x_exec.operand_a/b/alu_result` do ciclo anterior (conferido: endereço = soma) | observado (conferido) |
| "dado do store", "na borda" | `x_memwb.store_data`, `x_memwb.store` | observado (conferido) |
| RAM | `x_ram` (RAM completa); RAM(c+1) = RAM(c) + stores, L0 → L3 (conferido) | observado (conferido) |
| Portas acesas | `x_memwb.request` (= `access_valid & lane_valid & safe_prefix`, conferido) | observado (conferido) |
| Cadeia de bypass | `x_memwb.ram_word` (estágio 0), `x_bypass`, `x_memwb.read_word` (cadeia recalculada e conferida) | observado (conferido) |
| "lido" | `x_memwb.read_word` | observado (conferido) |
| "para o banco", fonte | `wb.data` (= `load_result` se `wb_sel` = 1, senão `mem_result`; conferido), `x_memwb.wb_sel` | observado (conferido) |
| Motivo de não escrever | `MemLane.no_write_reason` a partir de `reg_write`, `rd`, tipo da instrução | derivado |
| "escreve?" | `wb.write_enable` (= `valid & reg_write & ~exception & rd ≠ 0`, conferido) | observado (conferido) |
| Banco | `x_regfile`; muda só na borda (conferido) | observado |
| ●/○ e "por ciclo" (T1) | `retire.valid` (= `mem.valid`), `wb.write_enable` | observado (conferido) |
| ✕ (T1) | `ex.valid & kill_mask` do ciclo anterior (`MemWBTrace.ghosts`) | derivado |
| Totais 17 / 12 / 19 | soma de `retire.valid`, de `wb.write_enable`, número de ciclos; `perf_retired` acumula igual (conferido) | derivado (conferido) |
| "até 2 acessos" | `max(popcount(request))` nos 40 ciclos de T2 | derivado |

Nenhum valor é digitado à mão no código da cena: `_derive` acha cada caso no traço (1º load sozinho em
Mem/WB; 1º store com escrita de ALU e nop no mesmo ciclo; o ciclo seguinte com lane vazia; 1º acerto de
bypass com pedido de leitura; o ciclo do writeback Execute × memória) e `_check_captions` confere os
números das legendas (`tests/test_ep06.py` procura literais).

## 1. Linha do tempo

| t (s) | Cena | Evento |
| --- | --- | --- |
| 0,0–3,7 | 1 | logotipo, título; 3,7: mini-mapa entra quando o logotipo sai |
| 4,0 | 2 | moldura, lanes, relógio (ciclo 6), selo T2 |
| 4,8 | 2 | `lw x5, 0x100(x0)` na L0 |
| 5,6 | 2 | "de Execute" 0x100, "endereço", "0 + 0x100"; legenda 02a |
| 7,0 | 2 | "dado do store" ("—") |
| 7,8 | 2 | RAM e as 8 portas |
| 8,8 | 2 | "lido", "para o banco", "escreve?", banco (x5 = 7, x8 = 0) |
| 9,9 | 2 | legenda 02b; a moldura pulsa |
| 13,4 | 2 | legendas e notas saem |
| 14,2 | 3 | porta da L0 → linha 0x100 → "lido" 0x55; legenda 03a |
| 16,2 | 3 | "para o banco" 0x55, "memória", `escreve?` 0001 |
| 19,4 | 3 | tique 6 → 7: o `lw` aposenta; x5 = 0x55 |
| 21,0 | 3 | salto (M8) ao ciclo 9; legenda 03b |
| 22,4 | 3 | porta da L0 → linha 0x108 (escrita, sem saída) |
| 25,2 | 3 | tique 9 → 10: M[0x108] = 0xAA e x8 = 3 |
| 30,2 | 4 | as 4 portas acendem L0 → L3 (0,3 s cada); legenda 04a |
| 32,6 | 4 | painel `memory_arbiter.v:26-28` (destaque 26–27) |
| 35,8 | 4 | ciclo 10: só a porta da L1 (linha 0x104); legenda 04b |
| 37,4 | 4 | "observado no programa hazards: até 2 acessos por ciclo" |
| 40,2 | 5 | salto ao ciclo 23 (RAM 0x10C = 0xCC; banco x13/x14); nota "zerada pelo banco de testes…"; linha 0x110 marcada |
| 41,0 | 5 | legenda 05a |
| 43,6 | 5 | portas da L0 (escrita) e da L1 (leitura) na linha 0x110 |
| 46,0 / 47,0 / 48,0 | 5 | cadeia: RAM 0 → store da L0 0x77 → lido pela L1 0x77 |
| 48,8 / 49,6 | 5 | "lido" 0x77; "para o banco", "memória", `escreve?` 0010 |
| 51,0 | 5 | painel `memory_4wide.v:59-62` (destaque 59); legenda 05b |
| 55,0 | 5 | tique 23 → 24: M[0x110] = 0x77 e x14 = 0x77; 55,8 legenda 05c |
| 60,2 | 6 | tique 24 → 25: `add x15`, `lw x16`; banco x15/x16 |
| 61,8 | 6 | porta da L1 → linha 0x110 → "lido" 0x77 |
| 63,0 / 64,2 | 6 | muxes do writeback; seleção (L0 Execute, L1 memória); legenda 06a |
| 65,6 | 6 | "para o banco" 0xEE / 0x77 e as fontes |
| 66,8 | 6 | painel `writeback_unit.v:36-38`; `escreve?` 0011; legenda 06b |
| 70,6 | 6 | tique 25 → 26: x15 = 0xEE e x16 = 0x77 |
| 72,4 | 6 | tudo sai (menos o mini-mapa) |
| 73,0 | 7 | linha do tempo, selo T1, legenda ●/○/✕; legenda 07a |
| 74,2–80,2 | 7 | varredura dos ciclos 0–18 (0,3 s cada) |
| 80,4 | 7 | contador; legenda 07b |
| 81,2 | 7 | painel `central_processing_unit.v:293-294` (destaque 293) |
| 84,4 | 7 | tudo sai (menos o mini-mapa) |
| 85,0 | 8 | mini-mapa cresce; resumo; 86,5 "Próximo"; 89,7 tudo sai |
