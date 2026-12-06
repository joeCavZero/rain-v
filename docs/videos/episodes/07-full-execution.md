# EP 07 — Um programa completo, ciclo a ciclo

> Duração: 90 s · Formato: 1920×1080, 30 fps · Narração: voz R
> Status: G3 técnico aprovado em [AUDIT_G3_EP07.md](../../AUDIT_G3_EP07.md); G4 pendente de revisão humana · RTL: commit `2d61cd6`

**Revisão de produção:** a cena acompanha o T1 nos ciclos 0–18 com quatro
estágios e a fila de oito entradas entre Fetch e Decode/Issue. O painel de
ciclo e a contagem acumulada seguem [07-full-program-visual.md](07-full-program-visual.md).
Emissões especulativas anuladas são riscadas e nunca entram nas 17
aposentadorias. As oito janelas de tempo abaixo permanecem em 90 segundos;
o roteiro de voz está em [07-full-program-narration.md](07-full-program-narration.md).

## A. Objetivo didático

1. Acompanhar um programa real de 14 instruções do primeiro fetch à
   aposentadoria do `halt`, reconhecendo cada mecanismo dos episódios
   anteriores no momento em que ele age.
2. Ver o preditor **aprender** um laço: erra a primeira volta, acerta a
   segunda sem bolha, erra a saída.
3. Ler os contadores de desempenho do RTL e entender por que este programa
   tem IPC 0,89 enquanto código independente chega a 3,73.

## B. Pré-requisitos

- EP01–EP06 (o episódio é uma síntese; cada mecanismo é só "relembrado").

## C. Conceitos técnicos

Diagrama de pipeline (ciclos × instruções); paralelismo 4-wide; RAW e
forwarding; mispredict e recuperação; predição treinada; aposentadoria em
ordem; contadores de desempenho; IPC. Verilog: contadores `perf_*` com
`popcount4`.

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `tests/central_processing_unit_tb.v` | 1–86 | `retire_valid`, `retire_pc`, `perf_*` | programa, cronograma e estado final verificados |
| `src/central_processing_unit.v` | 297–336 | `perf_cycles`, `perf_retired`, `perf_mispredicts`, `perf_correct_predictions`, `perf_squashed` | contadores |
| `src/branch_control.v` | 131–156, 191–218 | `first_taken`, `pc_load`, treino | previsão e treino |
| `src/branch_recovery.v` | 53–73 | `kill_mask` | recuperação |
| `src/issue_unit.v` | 24–33 | `issue_valid` | emissão em prefixo |

## E. Storyboard cronometrado

Layout comum às cenas 3–6: **acima**, `PipelineDiagram` (linhas =
instâncias dinâmicas da tabela F.2, colunas = ciclos 0–18, células nas
cores de estágio); **abaixo à esquerda**, o pipeline-base do EP01 com os
tokens do ciclo corrente; **abaixo à direita**, `ClockIndicator` e um
`RegisterFile` com x5–x10. Uma coluna-cursor vertical marca o ciclo atual.

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Visual:** `SeriesIntro`; mini-mapa com todos os estágios acesos.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 07 · Um programa completo, ciclo a ciclo"
- **Notas Manim:** `SeriesIntro(7, ...)`.

### Cena 2 — O programa (00:04–00:14, 10 s)
- **Objetivo:** apresentar o programa e o papel de cada trecho.
- **Visual:** listagem de 14 linhas (PC + assembly) com faixas coloridas à
  esquerda agrupando: 0x00–0x0C "independentes", 0x10–0x18 "cadeia RAW",
  0x1C "desvio" (`SIG_BRANCH`), 0x20 "caminho errado" (`SIG_KILL`),
  0x24–0x28 "preparação", 0x2C–0x30 "laço de 3 voltas" (`SIG_BRANCH`),
  0x34 "halt". Faixas sem cor semântica usam `TEXT_DIM`; não usar cores de
  estágio para trechos de programa.
- **Movimento/transições:** linhas entram em 3 s; faixas em 3 s; pausa 4 s.
- **Texto na tela (exato):**
  > "14 instruções. Um teste do próprio repositório."
  > Rodapé (26 px): "tests/central_processing_unit_tb.v"
- **Verilog:** nenhum (assembly apenas).
- **Sinais/valores:** listagem de [reference-traces §1](../reference-traces.md#1-programa-canônico-t1).
- **Relação com o RTL:** programa carregado em `dut.fe.fetch_unit.rom`.
- **Notas Manim:** a listagem encolhe para a lateral esquerda e permanece como referência (30% de opacidade, linha do PC ativo acesa).

### Cena 3 — Largura e dependências (00:14–00:30, 16 s)
- **Objetivo:** ciclos 0–4: 4-wide e cadeia RAW.
- **Visual:** cursor percorre ciclos 0→4 (~3 s por ciclo). Ciclo 3: 4
  células verdes empilhadas (aposentadoria 4-wide) + x1–x4 (fora do
  recorte do banco, mostrar "x1..x4 = 1..4"). Ciclos 2–4: setas de
  forwarding curtas entre linhas `add x5` → `add x6` → `add x7`.
- **Movimento/transições:** preenchimento por coluna; setas amarelas 0,6 s.
- **Texto na tela (exato):**
  > "A cadeia x5 → x6 → x7 sai uma por ciclo, com forwarding."
  > "Ciclo 3: quatro instruções aposentam juntas."
- **Verilog:** nenhum.
- **Sinais/valores:** `issue_valid` 1111 (c1), 0001 (c2), 0001 (c3), 1111 (c4);
  x5 = 3, x6 = 6, x7 = 10.
- **Relação com o RTL:** EP03 (prefixo) e EP05 (forwarding).
- **Notas Manim (implementação):** `PipelineView` do EP01 com tokens `InstrToken` de identidade estável (`TracePlayer`) andando Fetch → Fila → Decode/Issue → Execute → Mem/WB a cada tique; contorno da janela na fila; setas de forwarding (`DataFlowArrow`, tipo `forward`) nos ciclos 2–4; abaixo, `RetireStrip` (aposentadas por ciclo) e `TotalCounter`; dados de `t1_full_program.json`.

### Cena 4 — Primeiro erro: o beq (00:30–00:44, 14 s)
- **Objetivo:** ciclos 5–8: recuperação.
- **Visual:** ciclo 5: célula Execute do `beq` em rosa com ✗; células de
  0x20 e 0x24 (1ª busca) viram cinza com ✕; as instruções emitidas no
  ciclo 5 (0x28, 0x2C) idem. Ciclos 6–7: colunas de Execute vazias
  (bolhas tracejadas). Ciclo 8: 0x24, 0x28, 0x2C chegam a Execute.
  `RegisterFile`: x8 permanece 0 (destaque cinza).
- **Movimento/transições:** ✗ e ✕ 0,6 s; bolhas aparecem 0,4 s cada.
- **Texto na tela (exato):**
  > "Ciclo 5: o beq era tomado, mas foi previsto não tomado."
  > "As mais jovens são anuladas; x8 nunca é escrito."
- **Verilog:** nenhum (o código foi mostrado no EP04).
- **Sinais/valores:** ciclo 5: `kill_mask = 1100`, `PC ← 0x24`; ciclo 6: fetch em 0x24.
- **Relação com o RTL:** `branch_recovery`, flush da fila, ID/EX ← bolha.
- **Notas Manim (implementação):** contorno `SIG_BRANCH` no desvio; as mais jovens de Execute (`kill_mask`) e as emitidas no mesmo ciclo ficam riscadas e esmaecidas; cartão `EventPanel` com previsto/real/novo PC (do traço); no tique seguinte somem.

### Cena 5 — O preditor aprende o laço (00:44–01:02, 18 s)
- **Objetivo:** ciclos 9–13: erro, treino e acerto.
- **Visual:** à direita, `CounterFSM` (do EP02) e linha `BTB[12]`.
  - Ciclo 9: `blt` (1ª volta) tomado, previsto NT → ✗; contador `01 → 10`,
    BTB[12] ← (0x30 → 0x2C).
  - Ciclo 10: no Fetch, 0x30 acende rosa (previsto tomado), grupo cortado,
    PC ← 0x2C.
  - Ciclo 12: janela `30 2C 30` destacada.
  - Ciclo 13: `blt` (2ª volta) tomado, previsto T → ✓ verde; contador `10 → 11`.
- **Movimento/transições:** ~4,5 s por evento.
- **Texto na tela (exato):**
  > "1ª volta: erro. O contador e o BTB aprendem."
  > "2ª volta: previsto tomado. O fetch segue o laço sem bolha."
- **Verilog:** nenhum.
- **Sinais/valores:** [reference-traces §1.3](../reference-traces.md#13-estado-do-preditor-e-do-btb-para-o-blt-pc-0x30);
  `perf_correct_predictions` passa a 1 (conta na borda do fim do ciclo 13).
- **Relação com o RTL:** `branch_control.v:199-218` (treino), 131–156 (previsão).
- **Notas Manim (implementação):** no ciclo 10, o token do `blt` em Fetch recebe contorno e o cartão "o preditor aprendeu" mostra o contador (01 → 10) e a entrada do BTB, lidos do traço; no ciclo 13, contorno `SIG_OK` e cartão de acerto.

### Cena 6 — Saída do laço e halt (01:02–01:12, 10 s)
- **Objetivo:** ciclos 14–18: últimos dois mispredicts e o fim.
- **Visual:** ciclo 14: `blt` (3ª volta) não tomado, previsto T → ✗;
  contador `11 → 10`; PC ← 0x34. Ciclo 17: `jal x0, 0` (halt) tomado,
  previsto NT (BTB sem entrada) → ✗; PC ← 0x34. Ciclo 18: célula verde do
  halt na coluna Mem/WB; `x10 = 3`.
- **Movimento/transições:** ~2,5 s por ciclo de evento; demais ciclos em 0,5 s.
- **Texto na tela (exato):**
  > "Saída do laço: previsto tomado, não foi. Mais uma correção."
  > "Ciclo 18: a parada do teste aposenta. Fim do programa."
- **Verilog:** nenhum.
- **Sinais/valores:** ciclo 14: `kill_mask = 1110`; ciclo 17: `kill_mask = 1110`;
  aposentadorias nos ciclos 14 (0x30, 0x2C), 15 (0x30), 18 (0x34).
- **Relação com o RTL:** `jal x0, 0` é a convenção de parada dos testes.
- **Notas Manim:** —

### Cena 7 — O placar (01:12–01:25, 13 s)
- **Objetivo:** ler os contadores e contextualizar o IPC.
- **Visual:** painel de contadores (fonte mono) que "rola" até os valores
  finais: `perf_cycles 19 · perf_retired 17 · perf_mispredicts 4 ·
  perf_correct_predictions 1 · perf_squashed 18`. Grande: "IPC = 17 / 19 =
  0,89". Abaixo, a barra comparativa do EP01 (`independent` 3,73).
  Trecho de código à direita.
- **Movimento/transições:** contadores rolam 2 s; IPC aparece; barra cresce 1 s.
- **Texto na tela (exato):**
  > "19 ciclos · 17 instruções · 4 previsões erradas"
  > "IPC 0,89: programa curto, cheio de desvios e dependências."
  > (sem rodapé T4: o G3 restringiu as métricas ao T1 — ver AUDIT_G3_EP07.md)
- **Verilog:** `central_processing_unit.v:323-324`
  ```verilog
  perf_cycles <= perf_cycles + 32'd1;
  perf_retired <= perf_retired + {29'b0, popcount4(retire_valid)};
  ```
- **Sinais/valores:** verificados em `tests/central_processing_unit_tb.v:80-83`
  (`perf_mispredicts = 4`, `perf_correct_predictions = 1`, `perf_retired = 17`,
  `perf_cycles = 19`); `perf_squashed = 18` (traço).
- **Relação com o RTL:** contadores definidos em `CPU_INTEGRATION.md` §9.
- **Notas Manim:** vírgula decimal. **Implementação:** a tira de aposentadas por ciclo da cena 3–6 sobe e cresce (com a linha tracejada da largura 4); à direita, 17 aposentadas, 19 ciclos e IPC ≈ 0,89 (17 ÷ 19); abaixo, `central_processing_unit.v:323-324` com a linha do `perf_retired` destacada. Sem a barra do `independent` (G3).

### Cena 8 — Encerramento da série (01:25–01:30, 5 s)
- **Visual:** logotipo; mini-mapa completo aceso; lista dos 7 episódios em 26 px.
- **Texto na tela (exato):**
  > "Buscar · decidir · executar · aposentar — 4 de cada vez, sempre em ordem."
  > "Fim da série RAIN-V"
- **Notas Manim:** logotipo reconstruído, mini-mapa ao centro, resumo e fecho. ⚠ Link do repositório/créditos: pendente de definição pelo dono do projeto.

Soma: 4 + 10 + 16 + 14 + 18 + 10 + 13 + 5 = **90 s**.

## F. Exemplo de execução

### F.1 Fonte

T1 completo — [reference-traces.md §1](../reference-traces.md#1-programa-canônico-t1).

### F.2 Diagrama de pipeline (instâncias dinâmicas)

Legenda: **F** = Fetch (entra na fila ao fim do ciclo), **Q** = na janela
esperando, **I** = emitida (Decode/Issue), **E** = Execute, **W** =
Memory/Writeback (aposenta), **✕** = anulada/descartada.

| # | PC | Instrução | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |
| --- | --- | --- | - | - | - | - | - | - | - | - | - | - | -- | -- | -- | -- | -- | -- | -- | -- | -- |
| 1 | 00 | addi x1 | F | I | E | W | | | | | | | | | | | | | | | |
| 2 | 04 | addi x2 | F | I | E | W | | | | | | | | | | | | | | | |
| 3 | 08 | addi x3 | F | I | E | W | | | | | | | | | | | | | | | |
| 4 | 0C | addi x4 | F | I | E | W | | | | | | | | | | | | | | | |
| 5 | 10 | add x5 | | F | I | E | W | | | | | | | | | | | | | | |
| 6 | 14 | add x6 | | F | Q | I | E | W | | | | | | | | | | | | | |
| 7 | 18 | add x7 | | F | Q | Q | I | E | W | | | | | | | | | | | | |
| 8 | 1C | beq | | F | Q | Q | I | E✗ | W | | | | | | | | | | | | |
| — | 20 | addi x8 | | | F | Q | I | ✕ | | | | | | | | | | | | | |
| — | 24 | addi x9 (1ª busca) | | | F | | I | ✕ | | | | | | | | | | | | | |
| — | 28, 2C | (1ª busca) | | | F | | | I✕ | | | | | | | | | | | | | |
| 9 | 24 | addi x9 | | | | | | | F | I | E | W | | | | | | | | | |
| 10 | 28 | addi x11 | | | | | | | F | I | E | W | | | | | | | | | |
| 11 | 2C | addi x10 (=1) | | | | | | | F | I | E | W | | | | | | | | | |
| 12 | 30 | blt (1ª) | | | | | | | F | Q | I | E✗ | W | | | | | | | | |
| — | 34–3C | (caminho errado) | | | | | | | | F | I | ✕ | | | | | | | | | |
| 13 | 2C | addi x10 (=2) | | | | | | | | | | | F | I | E | W | | | | | |
| 14 | 30 | blt (2ª) | | | | | | | | | | | F | Q | I | E✓ | W | | | | |
| 15 | 2C | addi x10 (=3) | | | | | | | | | | | | F | I | E | W | | | | |
| 16 | 30 | blt (3ª) | | | | | | | | | | | | F | Q | I | E✗ | W | | | |
| — | 2C | (4ª, caminho errado) | | | | | | | | | | | | | F | I | ✕ | | | | |
| 17 | 34 | halt | | | | | | | | | | | | | | | | F | I | E✗ | W |

Notas:
- "F" marca o ciclo da busca; nas colunas entre F e I a instrução está na fila (só marcada "Q" quando já está na janela e não foi emitida).
- Só o grupo descartado do ciclo 5 (0x28, 0x2C: emitidos no mesmo ciclo do mispredict) aparece, como exemplo. **Não** são mostradas: as instâncias emitidas e descartadas da mesma forma em outros mispredicts (0x40 no c9; 0x30 e 0x2C no c14; 0x44–0x50 no c17), as anuladas pelo `kill_mask` do halt (0x38–0x40 no c17) e as que estavam só na fila no flush. Todas entram em `perf_squashed = 18` (4 + 4 + 3 + 7).
- E✗ = mispredict detectado nesta instrução; E✓ = desvio previsto corretamente.

Contagem: 17 aposentadas (linhas numeradas), 19 ciclos, IPC = 0,89.

## G. Critérios de validação

- [ ] Coluna W da tabela F.2 = cronograma de `tests/central_processing_unit_tb.v:31-40`.
- [ ] Janela do ciclo 12 = `30 2C 30` (`tb` linhas 69–72).
- [ ] 4 mispredicts nos ciclos 5, 9, 14 e 17; 1 acerto (resolvido no ciclo 13).
- [ ] Contador do preditor: `01 → 10` (fim do c9), `10 → 11` (fim do c13), `11 → 10` (fim do c14).
- [ ] Estado final: x5=3, x6=6, x7=10, x8=0, x9=9, x10=3 (`tb` linhas 75–78).
- [ ] Contadores finais: 19, 17, 4, 1 (`tb` 80–83); 18 descartadas (traço).
- [ ] IPC 0,89 (17/19), com contraste 3,73 rotulado como simulação RTL do programa `independent`.

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 estrutural (listagem) · 3–6 traço T1 (c0–4, c5–8, c9–13, c14–18) · 7 contadores do traço/testbench T1 + dado T4 · 8 encerramento.
- **Cria:** painel de contadores; `PipelineDiagram` em escala de 19 colunas (verificar legibilidade a 854×480 — usar abreviações de 2 letras nas células se necessário).
- **Reutiliza:** praticamente tudo (EP01–EP06).
- **Risco:** densidade. O diagrama completo só é mostrado inteiro na cena 7 por 2 s; nas cenas 3–6, só a janela de ~6 ciclos ao redor do cursor é exibida.
