# Visão geral do RAIN-V

## 1. Propósito

O RAIN-V executa programas **RV32I** (mais a parte de multiplicação da
extensão M: `MUL`, `MULH`, `MULHSU`, `MULHU`) buscando, emitindo, executando
e aposentando **até 4 instruções por ciclo**, sempre **em ordem de
programa**. É um projeto acadêmico: o objetivo é mostrar, em RTL legível, os
mecanismos de um processador superescalar — paralelismo por lanes,
detecção de dependências, forwarding, stalls, predição e recuperação de
desvios — sem a complexidade de execução fora de ordem.

## 2. O que "superescalar 4-wide" significa nesta implementação

| Dimensão | Largura no RTL | Evidência |
| --- | --- | --- |
| Busca (fetch) | 4 palavras consecutivas por ciclo, a partir do PC | `instruction_fetch.v` (laço `for(i=0;i<4;...)`), PC avança 16 bytes (`front_end.v`, `advance_words(3'd4)`) |
| Fila de instruções | 8 entradas, até 4 *push* e 4 *pop* por ciclo | `instruction_queue.v`, `QUEUE_DEPTH=8` |
| Decodificação | 4 decoders em paralelo sobre as 4 entradas mais antigas da fila (a "janela") | `front_end.v`, bloco `DECODE` |
| Emissão (issue) | até 4 por ciclo, **apenas o prefixo pronto** da janela | `issue_unit.v` |
| Execução | 4 lanes idênticas (ALU completa + branch unit em cada uma) | `execution_unit.v`, `execution_lane.v` |
| Memória de dados | 4 acessos por ciclo (qualquer mistura de loads e stores) | `memory_subsystem_4wide.v`, `memory_4wide.v` |
| Writeback / aposentadoria | 4 escritas no banco por ciclo; até 4 instruções aposentam por ciclo | `writeback_unit.v`, `register_bank.v` (8 leituras / 4 escritas), `retire_valid[3:0]` |

**Importante — o que o RAIN-V *não* é:**

- **Não é out-of-order.** A emissão para na primeira instrução que não está
  pronta; nada é reordenado (`issue_unit.v`, cadeia `consumed[i]`).
- **Não tem renomeação de registradores, ROB, estações de reserva** nem
  unidades funcionais especializadas: as 4 lanes são idênticas.
- **Não tem exceções precisas, CSRs, ECALL/EBREAK, FENCE, extensão C nem
  divisão.** Instrução ilegal é consumida como no-op. O programa termina em
  `jal x0, 0` (laço infinito), convenção usada pelos testes.
- **Não tem caches.** Memória de instruções (ROM) e de dados (RAM) são
  arrays separados (arquitetura Harvard), com leitura combinacional.

## 3. Diagrama de blocos

```text
┌──────────────────────────── front_end ─────────────────────────────┐
│ program_counter ──► instruction_fetch (ROM, 4 palavras/ciclo)       │
│        ▲                     │                                      │
│        │ pc_load     branch_control ── branch_predictor (direção)   │
│        └─────────────        │       └─ branch_target_buffer (alvo) │
│                              ▼                                      │
│              instruction_queue (8 entradas: instr, PC, previsão)    │
│                              │ janela = 4 entradas mais antigas     │
│                    4 × instruction_decoder                          │
└──────────────────────────────┼──────────────────────────────────────┘
                               ▼
ID/IS   dependency_checker · register_bank (8 leituras)
        hazard_detection_unit · forwarding_unit · issue_unit
                               │
                      [ registrador ID/EX ]
                               ▼
EX      execution_unit = 4 × execution_lane (ALU + branch_unit)
        └─► branch_recovery (no front_end): mispredict → flush + kill_mask
                               │
                      [ registrador EX/MEM ]
                               ▼
MEM/WB  memory_subsystem_4wide (4 LSU + RAM 4R/4W)
        → writeback_unit → register_bank (4 escritas)  ⇒ APOSENTADORIA
```

## 4. Entradas e saídas do top-level

`central_processing_unit` não tem barramentos externos de memória: as
memórias são internas e carregadas por arquivo (`IMEM_FILE`) ou pelo
testbench (acesso hierárquico a `dut.fe.fetch_unit.rom`).

| Porta | Largura | Significado |
| --- | --- | --- |
| `clk`, `reset` | 1 | reset síncrono, ativo alto |
| `fetch_pc` | 32 | PC do grupo que está sendo buscado |
| `retire_valid` | 4 | lanes que aposentam neste ciclo |
| `retire_pc` | 128 | PC de cada lane aposentada |
| `perf_*` | 9 × 32 | contadores de desempenho (ciclos, aposentadas, desvios, acertos, mispredicts, descartadas, stalls, janela vazia, redirecionamentos) |

Parâmetros: `IMEM_WORDS` (256), `IMEM_FILE`, `DMEM_WORDS` (256 → 1 KiB),
`BRANCH_PREDICTION` (1 = preditor + BTB; 0 = estático not-taken),
`BP_ENTRIES` (64), `BTB_ENTRIES` (16), `QUEUE_DEPTH` (8).

## 5. Comportamento em uma frase por estágio

1. **IF** — busca 4 instruções a partir do PC, consulta preditor e BTB,
   corta o grupo no primeiro desvio previsto tomado e empurra o grupo na fila.
2. **Fila / ID / IS** — as 4 instruções mais antigas da fila são
   decodificadas; verifica-se dependência entre elas e contra instruções em
   voo; operandos vêm do banco ou do forwarding; emite-se o maior prefixo pronto.
3. **EX** — cada lane calcula o resultado (ALU, endereço, PC+4, imediato) e
   resolve desvios; uma previsão errada redireciona o PC e anula as
   instruções mais jovens.
4. **MEM/WB** — loads e stores acessam a RAM; resultados são escritos no
   banco na borda do clock; a instrução **aposenta**.

Detalhes e latências: [pipeline.md](pipeline.md).

## 6. Exemplo concreto

No programa canônico (`tests/central_processing_unit_tb.v`), as quatro
primeiras instruções são independentes:

```asm
0x00  addi x1, x0, 1
0x04  addi x2, x0, 2
0x08  addi x3, x0, 3
0x0C  addi x4, x0, 4
```

Elas são buscadas juntas no ciclo 0, emitidas juntas no ciclo 1, executadas
juntas no ciclo 2 (resultados 1, 2, 3, 4) e **aposentam no mesmo ciclo 3**
(`retire_valid = 1111`). É a demonstração mínima do paralelismo 4-wide,
verificada pelo testbench (`at(3, 4'b1111, ...)`).

## 7. Resultados de desempenho existentes (com origem)

Os números abaixo **não são medições de hardware**: vêm de simulação RTL
com Icarus Verilog, executando `sh scripts/benchmark_cpu.sh` (relatório em
`target/cpu/benchmark_report.md`, pasta ignorada pelo Git), com
`IMEM_WORDS = DMEM_WORDS = 256`, `BP_ENTRIES = 64`, `BTB_ENTRIES = 16`,
contando ciclos até a aposentadoria do `halt`. Reproduzidos nesta análise
(`sh scripts/test_cpu.sh`, linhas `RESULT`).

| Programa | Instr. | IPC sem predição | IPC com predição |
| --- | --- | --- | --- |
| `independent` (192 ADDI sem dependência próxima) | 194 | 3,73 | 3,73 |
| `raw_chain` (128 ADDI encadeados) | 131 | 0,99 | 0,99 |
| `loop` (laços aninhados) | 662 | 1,02 | 2,44 |
| `mixed` (bubble sort + checksum) | 1397 | 0,79 | 1,26 |

Não existem medições de frequência máxima ou de área física válidas: a
síntese Yosys é genérica e o fluxo LibreLane só foi executado com a ROM
vazia (ver [`CPU_INTEGRATION.md` §12](../CPU_INTEGRATION.md)). **Nenhum
vídeo deve apresentar frequência ou área.**

## 8. Particularidades relevantes

- O forwarding a partir de EX e da leitura da RAM em MEM/WB alimenta a
  emissão **no mesmo ciclo**: o caminho combinacional RAM → LSU →
  writeback → forwarding → issue é longo (limitação 3 do
  `CPU_INTEGRATION.md`).
- A RAM de dados 4R/4W e o banco 8R/4W são implementados em flip-flops; são
  corretos funcionalmente, mas caros em área.
- A ROM de instruções é um array com `$readmemh`, adequado a simulação.

## Referências

- [`src/central_processing_unit.v`](../../src/central_processing_unit.v) — top-level, comentário de cabeçalho (linhas 1–26).
- [`src/front_end.v`](../../src/front_end.v) — front-end.
- [`docs/CPU_INTEGRATION.md`](../CPU_INTEGRATION.md) — contrato completo.
- [`tests/central_processing_unit_tb.v`](../../tests/central_processing_unit_tb.v) — cronograma de aposentadoria.
- [`tests/cpu_program_tb.v`](../../tests/cpu_program_tb.v) + [`scripts/gen_cpu_programs.py`](../../scripts/gen_cpu_programs.py) — programas end-to-end contra simulador ISA de referência.
