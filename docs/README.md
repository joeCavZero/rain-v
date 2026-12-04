# Documentação do RAIN-V

RAIN-V é uma CPU **RV32I superescalar 4-wide, in-order**, escrita em Verilog,
com predição dinâmica de desvios (contadores bimodais + BTB) e resolução de
desvios no estágio de execução. Top-level: [`src/central_processing_unit.v`](../src/central_processing_unit.v).

Esta pasta contém três conjuntos de documentos:

| Pasta | Conteúdo | Público |
| --- | --- | --- |
| [`architecture/`](architecture/overview.md) | Descrição técnica da CPU, estágio por estágio, com referências ao RTL | estudantes, desenvolvedores, agentes |
| [`videos/`](videos/README.md) | Especificação audiovisual da série de 7 vídeos (roteiros, storyboards, estilo, validação) | produção dos vídeos |
| [`agents/`](agents/README.md) | Papéis, contratos e fluxo de trabalho dos agentes que produzem a série | agentes de IA e revisores |

A implementação dos vídeos (Python + Manim Community 0.22.1) fica em
[`./videos`](../videos/README.md), na raiz do repositório — **não** em
`docs/videos/`, que contém só documentação. Hoje `./videos` tem a
infraestrutura verificada (ambiente, tema, traços, testes); nenhuma cena
foi implementada.

## Documentos de integração pré-existentes

Estes documentos foram escritos durante o desenvolvimento do RTL e continuam
válidos como contrato de interface. Os documentos de `architecture/` os
complementam e apontam divergências quando existem.

| Documento | Conteúdo | Estado |
| --- | --- | --- |
| [`CPU_INTEGRATION.md`](CPU_INTEGRATION.md) | Contrato da CPU completa: estágios, interfaces, hazards, predição, contadores, resultados de benchmark, síntese, limitações | **atual** (fonte principal) |
| [`BRANCH_PREDICTION_CONTRACT.md`](BRANCH_PREDICTION_CONTRACT.md) | Contrato do preditor, BTB, recuperação e `branch_control` | atual (revisão 2) |
| [`GABRIEL_BACKEND_CONTRACT.md`](GABRIEL_BACKEND_CONTRACT.md) | Contrato do subsistema de memória 4-wide, LSU, banco e writeback | parcialmente desatualizado — ver [divergências](architecture/rtl-reference.md#4-divergências-entre-documentação-comentários-e-rtl) |

## Auditoria

[`AUDIT_G1_G2.md`](AUDIT_G1_G2.md) — auditoria independente dos portões G1
(fidelidade técnica ao RTL) e G2 (roteiros audiovisuais), com a lista de
problemas encontrados, correções aplicadas e pendências.

[`AUDIT_G3_EP01.md`](AUDIT_G3_EP01.md) — revisão visual G3 do EP01
(**aprovado**) e preparação do ambiente Python/Manim em `./videos`.

## Mapa da documentação de arquitetura

1. [Visão geral](architecture/overview.md) — o que é o RAIN-V e o que "4-wide" significa aqui.
2. [Pipeline](architecture/pipeline.md) — estágios, registradores de pipeline, latências, convenção de ciclos.
3. [Fetch](architecture/fetch.md) — PC, ROM 4-wide, predição, fila de instruções.
4. [Decode e Issue](architecture/decode-issue.md) — janela, decoder, dependências, banco de registradores, emissão.
5. [Execução](architecture/execution.md) — quatro lanes, ALU, branch unit, recuperação de desvios.
6. [Hazards e Forwarding](architecture/hazards-forwarding.md) — RAW no grupo e entre grupos, load-use, fontes "superadas".
7. [Memória e Writeback](architecture/memory-writeback.md) — LSU, RAM 4R/4W, writeback, aposentadoria.
8. [Referência do RTL](architecture/rtl-reference.md) — índice de módulos, sinais, testes e divergências.

## Convenções usadas em toda a documentação

- **Lane / slot `i`**: posição dentro de um grupo de até 4 instruções.
  Lane 0 é sempre a **mais antiga** (ordem de programa).
- **Empacotamento de vetores**: a lane `i` ocupa os bits `[i*32 +: 32]`
  (dados/PCs), `[i*5 +: 5]` (registradores), `[i*4 +: 4]` (`branch_type`),
  `[i*2 +: 2]` (`wb_sel`). Máscaras de 4 bits são escritas **com a lane 3 à
  esquerda**: `issue_valid = 0001` significa "só a lane 0".
- **Numeração de ciclos**: ciclo 0 é o primeiro ciclo após o reset ser
  liberado. "No ciclo *c*" descreve os valores combinacionais estáveis
  durante o ciclo *c* (amostrados na borda de descida, como em
  [`tests/central_processing_unit_tb.v`](../tests/central_processing_unit_tb.v)).
  Escritas em registradores acontecem na borda de subida que **encerra** o ciclo.
- **Programa canônico**: o programa de 14 instruções de
  [`tests/central_processing_unit_tb.v`](../tests/central_processing_unit_tb.v),
  usado como exemplo principal em toda a série. Seu traço ciclo a ciclo está
  em [`videos/reference-traces.md`](videos/reference-traces.md).
- Marcação **⚠ pendente de validação**: informação que não pôde ser
  confirmada no RTL ou em simulação.

## Como verificar o que está escrito aqui

```sh
sh scripts/test_cpu.sh        # fila, front-end, CPU ciclo a ciclo, 7 programas x 2 configurações
sh scripts/test_joao.sh       # PC, decoder, fetch, fila, front-end, CPU
sh scripts/test_execution.sh  # ALU, operandos, branch unit, lanes, integração de execução
sh scripts/test_dielson.sh    # dependências, hazards, forwarding, issue, pipeline_control
sh scripts/test_gabriel.sh    # banco, LSU, memórias, writeback
sh scripts/test_benjamin.sh   # preditor, BTB, recuperação, branch_control
```

Requer Icarus Verilog (`iverilog`, `vvp`). O procedimento para extrair traços
ciclo a ciclo usados nos vídeos está em
[`videos/technical-validation.md`](videos/technical-validation.md).
