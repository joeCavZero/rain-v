# Traços de referência (valores de simulação)

Fonte única dos valores ciclo a ciclo usados nos storyboards. **Nenhum
episódio deve mostrar um valor de ciclo, PC, máscara ou registrador que não
esteja aqui ou que não tenha sido extraído pelo mesmo procedimento.**

- Gerados com Icarus Verilog sobre o RTL do commit `2d61cd6`, parâmetros
  padrão (`BRANCH_PREDICTION = 1`, `BP_ENTRIES = 64`, `BTB_ENTRIES = 16`,
  `QUEUE_DEPTH = 8`).
- Amostragem na borda de descida de cada ciclo (mesma convenção de
  `tests/central_processing_unit_tb.v`; ciclo 0 = primeiro após o reset).
- Procedimento para regenerar: [technical-validation.md §3](technical-validation.md#3-extração-de-traços).
- Máscaras com a lane 3 à esquerda (`0001` = só lane 0). PCs em hexadecimal
  sem `0x`.

## 1. Programa canônico (T1)

Programa de `tests/central_processing_unit_tb.v` (cronograma de
aposentadoria e estado final verificados por `$fatal` no testbench).

| PC | Codificação | Instrução | Papel na série |
| --- | --- | --- | --- |
| 00 | `00100093` | `addi x1, x0, 1` | grupo independente |
| 04 | `00200113` | `addi x2, x0, 2` | grupo independente |
| 08 | `00300193` | `addi x3, x0, 3` | grupo independente |
| 0C | `00400213` | `addi x4, x0, 4` | grupo independente |
| 10 | `002082b3` | `add x5, x1, x2` | cadeia RAW |
| 14 | `00328333` | `add x6, x5, x3` | cadeia RAW |
| 18 | `004303b3` | `add x7, x6, x4` | cadeia RAW |
| 1C | `00000463` | `beq x0, x0, 0x24` | desvio sempre tomado (previsto NT) |
| 20 | `06300413` | `addi x8, x0, 99` | caminho errado — nunca aposenta |
| 24 | `00900493` | `addi x9, x0, 9` | |
| 28 | `00300593` | `addi x11, x0, 3` | limite do laço |
| 2C | `00150513` | `L: addi x10, x10, 1` | corpo do laço |
| 30 | `feb54ee3` | `blt x10, x11, L` | desvio do laço (3 voltas) |
| 34 | `0000006f` | `jal x0, 0` | halt |

Além de 0x34 a ROM contém NOPs (`addi x0, x0, 0`).

### 1.1 Tabela ciclo a ciclo

| Ciclo | `fetch_pc` | Fetch | Ocup. fila | Janela (lane 0→3) | `raw_group` | `issue_valid` | EX (lane 0→3) | Evento em EX | MEM/WB = aposentam | Escritas no banco |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 | 00 | empurra 4 | 0 | — | — | — | — | — | — | — |
| 1 | 10 | empurra 4 | 4 | 00 04 08 0C | 0000 | 1111 | — | — | — | — |
| 2 | 20 | empurra 4 | 4 | 10 14 18 1C | 0110 | 0001 | 00 04 08 0C | resultados 1, 2, 3, 4 | — | — |
| 3 | 30 | **parado** (só 1 livre) | 7 | 14 18 1C 20 | 0010 | 0001 | 10 | x5 = 3 | **00 04 08 0C** | x1=1 x2=2 x3=3 x4=4 |
| 4 | 30 | parado | 6 | 18 1C 20 24 | 0000 | 1111 | 14 | x6 = 6 | 10 | x5=3 |
| 5 | 30 | flush, PC ← 24 | 2 | 28 2C | 0000 | 0011 (descartadas) | 18 1C 20 24 | `beq` (lane 1) tomado, previsto NT → **mispredict**, `kill_mask = 1100` | 14 | x6=6 |
| 6 | 24 | empurra 4 | 0 | vazia | — | — | bolha | — | 18 1C | x7=10 |
| 7 | 34 | empurra 4 | 4 | 24 28 2C 30 | 1000 | 0111 | bolha | — | — | — |
| 8 | 44 | parado | 5 | 30 34 38 3C | 0000 | 1111 | 24 28 2C | x9=9, x11=3, x10=1 | — | — |
| 9 | 44 | flush, PC ← 2C | 1 | 40 | 0000 | 0001 (descartada) | 30 34 38 3C | `blt` (lane 0) tomado, previsto NT → **mispredict**, `kill_mask = 1110` | 24 28 2C | x9=9 x11=3 x10=1 |
| 10 | 2C | empurra 2 (**previsto tomado** no slot 1), PC ← 2C | 0 | vazia | — | — | bolha | — | 30 | — |
| 11 | 2C | empurra 2, PC ← 2C | 2 | 2C 30 | 0010 | 0001 | — | — | — | — |
| 12 | 2C | empurra 2, PC ← 2C | 3 | **30 2C 30** | 0100 | 0011 | 2C | x10 = 2 | — | — |
| 13 | 2C | empurra 2, PC ← 2C | 3 | 30 2C 30 | 0100 | 0011 | 30 2C | `blt` tomado, previsto T → **acerto**; x10 = 3 | 2C | x10=2 |
| 14 | 2C | flush, PC ← 34 | 3 | 30 2C 30 | 0100 | 0011 (descartadas) | 30 2C | `blt` não tomado, previsto T → **mispredict**, `kill_mask = 1110` | 30 2C | x10=3 |
| 15 | 34 | empurra 4 | 0 | vazia | — | — | bolha | — | 30 | — |
| 16 | 44 | empurra 4 | 4 | 34 38 3C 40 | 0000 | 1111 | — | — | — | — |
| 17 | 54 | flush, PC ← 34 | 4 | 44 48 4C 50 | 0000 | 1111 (descartadas) | 34 38 3C 40 | `jal x0,0` tomado, previsto NT (BTB vazio) → **mispredict**, `kill_mask = 1110` | — | — |
| 18 | 34 | empurra 1 (previsto tomado) | 0 | vazia | — | — | bolha | — | **34 (halt)** | — |

Totais no fim do ciclo 18: `perf_cycles = 19`, `perf_retired = 17`,
`perf_mispredicts = 4`, `perf_correct_predictions = 1`,
`perf_squashed = 18`. Estado final: x1=1, x2=2, x3=3, x4=4, x5=3, x6=6,
x7=10, **x8=0**, x9=9, x10=3, x11=3.

### 1.2 Forwarding detalhado (T1)

| Ciclo | Instrução emitida | Operando | Fonte | Valor |
| --- | --- | --- | --- | --- |
| 2 | `add x5,x1,x2` | x1, x2 | EX lanes 0, 1 | 1, 2 |
| 3 | `add x6,x5,x3` | x5 | EX lane 0 (fonte 3) | 3 |
| 3 | `add x6,x5,x3` | x3 | MEM/WB lane 2 (fonte 5) | 3 |
| 4 | `add x7,x6,x4` | x6 | EX lane 0 | 6 |
| 4 | `add x7,x6,x4` | x4 | banco (escrito no fim do ciclo 3) | 4 |
| 8 | `blt x10,x11,L` | x10, x11 | EX (lanes 2 e 1) | 1, 3 |

### 1.3 Estado do preditor e do BTB para o `blt` (PC 0x30)

Índice do preditor = `PC[7:2]` = 12; índice do BTB = `PC[5:2]` = 12, tag = 0.

| Ciclo | Contador 12 | BTB[12] | Observação |
| --- | --- | --- | --- |
| 0–9 | `01` (fracamente NT) | inválido | reset |
| 10–13 | `10` (fracamente T) | válido, alvo 0x2C, tipo condicional | treinado na borda do fim do ciclo 9 |
| 14 | `11` (fortemente T) | idem | acerto do ciclo 13 |
| 15–18 | `10` | idem | saída do laço (NT) no ciclo 14 |

O BTB[13] (JAL em 0x34) fica válido a partir do ciclo 18.

## 2. Programa `hazards` (T2) — trechos

ROM: `inputs/cpu/hazards.hex` (gerado por `scripts/gen_cpu_programs.py`,
estado final conferido por `tests/cpu_program_tb.v`). A RAM de dados é
zerada pelo testbench antes da execução (`tests/cpu_program_tb.v:67`); o
RTL não tem reset de memória. Nos trechos abaixo nenhum load lê endereço
ainda não escrito, então os valores independem disso.

### 2.1 Load-use com escrita superada (ciclos 4–7)

```asm
0x18  addi x5, x0, 7
0x1C  lw   x5, 0x100(x0)    # M[0x100] = 0x55 (gravado por sw em 0x04)
0x20  add  x6, x5, x5
0x24  sw   x6, 0x108(x0)
0x28  addi x8, x0, 3
0x2C  nop
```

| Ciclo | Janela | `pending` (lane 0) | `forward_source` | `rs*_resolved` | `issue_valid` | EX | MEM/WB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 4 | 1C | — | — | 1111 | 0001 | 0C 10 14 18 | 04 08 |
| 5 | 20 24 28 2C | x5 (rs1 e rs2) | 00000000 | **1110** | **0000 (stall)** | 1C: `lw`, result = 0x100 (endereço) | 0C 10 14 18 — inclui `addi x5 = 7` (lane 3), **superada** |
| 6 | 20 24 28 2C | x5 | 10000000 (fonte 7 = MEM/WB lane 0) | 1111 | 0001 | bolha | 1C: `lw` lê 0x55 → x5 |
| 7 | 24 28 2C 30 | x6 (rs2 da lane 0) | fonte 3 (EX lane 0) | 1111 | 1111 | 20: `add` = 0xAA | — |

O stall do ciclo 5 é contado na borda que encerra o ciclo 5: `perf_stall_cycles` vale 0 durante o ciclo 5 e 1 a partir do ciclo 6. Estado final: x5 = 0x55,
x6 = 0xAA, M[0x108] = 0xAA.

### 2.2 Store → load no mesmo grupo e load-use em cadeia (ciclos 21–27)

```asm
0x68  addi x13, x0, 0x77
0x6C  sw   x13, 0x110(x0)
0x70  lw   x14, 0x110(x0)
0x74  add  x15, x14, x14
0x78  lw   x16, 0x110(x0)
0x7C  lw   x17, 0x89(x16)    # 0x77 + 0x89 = 0x100 → M[0x100] = 0x55
0x80  add  x18, x17, x16
```

| Ciclo | Janela | `issue_valid` | EX | MEM/WB | Observação |
| --- | --- | --- | --- | --- | --- |
| 21 | 6C 70 74 78 | 0011 | 64 68 | — | `sw` e `lw` emitidos juntos (x13 encaminhado de EX) |
| 22 | 74 78 7C 80 | 0000 (stall) | 6C 70 | 64 68 | `add x15` espera o `lw x14` (load em EX) |
| 23 | 74 78 7C 80 | 0011 | bolha | **6C (sw) + 70 (lw) mesmo ciclo** | RAM: `lw` lê 0x77 pelo bypass da lane 0; x14 = 0x77 encaminhado (fonte 6) ao `add x15` |
| 24 | 7C 80 84 88 | 0000 (stall) | 74 78 | — | `lw x17` espera `lw x16` |
| 25 | 7C 80 84 88 | 0001 | bolha | 74 78 | x16 = 0x77 encaminhado |
| 26 | 80 84 88 8C | 0000 (stall) | 7C | — | `add x18` espera `lw x17` |
| 27 | 80 84 88 8C | 0011 | bolha | 7C | x17 = 0x55 encaminhado |

Estado final: x14 = 0x77, x15 = 0xEE, x16 = 0x77, x17 = 0x55, x18 = 0xCC,
M[0x110] = 0x77.

## 3. Programa `memory` (T3) — formatação de bytes

Sem traço ciclo a ciclo; valores do estado final de referência
(`inputs/cpu/memory.state.hex`, conferido pela CPU):

| Instrução | Resultado |
| --- | --- |
| `lui x8, 0x12345` + `addi x8, x8, 0x678` | x8 = 0x12345678 |
| `sw x8, 0x200(x0)` | M[0x200] = 0x12345678 (bytes 78 56 34 12) |
| `lb x11, 0x200(x0)` | x11 = 0x00000078 |
| `lbu x12, 0x203(x0)` | x12 = 0x00000012 |
| `lh x13, 0x202(x0)` | x13 = 0x00001234 |
| `lhu x14, 0x200(x0)` | x14 = 0x00005678 |

## 4. Benchmarks (T4)

Linhas `RESULT` de `sh scripts/test_cpu.sh` (simulação RTL, ciclos até a
aposentadoria do halt). Ver tabela completa e condições em
[`../CPU_INTEGRATION.md` §10](../CPU_INTEGRATION.md).

| Programa | Instr. | Ciclos com predição | IPC com predição | Ciclos sem predição | IPC sem predição | Ciclos com 4 aposentadorias (com predição) |
| --- | --- | --- | --- | --- | --- | --- |
| independent | 194 | 52 | 3,73 | 52 | 3,73 | 48 |
| raw_chain | 131 | 132 | 0,99 | 132 | 0,99 | 0 |
| loop | 662 | 271 | 2,44 | 650 | 1,02 | 78 |
| mixed | 1397 | 1110 | 1,26 | 1776 | 0,79 | 47 |

Observação: o log desta análise imprime IPC truncado (`1.25`, `1.01`,
`0.78`) para `mixed`/`loop` em alguns casos; o relatório do benchmark
arredonda (`1.26`, `1.02`, `0.79`). Nos vídeos, mostrar **ciclos e
instruções** e calcular o IPC com 2 casas, arredondado.
