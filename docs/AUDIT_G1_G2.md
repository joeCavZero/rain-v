# Auditoria independente da documentação RAIN-V — portões G1 e G2

- **Data:** 2026-12-04
- **Escopo:** `docs/README.md`, `docs/architecture/*`, `docs/videos/*` (incluindo
  os 7 roteiros), `docs/agents/*` e os contratos antigos (`CPU_INTEGRATION.md`,
  `BRANCH_PREDICTION_CONTRACT.md`, `GABRIEL_BACKEND_CONTRACT.md`).
- **RTL auditado:** `HEAD = 14a5ab7` (branch `dev`). Os documentos citam
  `2d61cd6`; `git diff 2d61cd6 14a5ab7 -- src tests scripts inputs` é vazio,
  então as linhas citadas valem nos dois commits.
- **Método:** cada afirmação técnica relevante foi confrontada com o código
  em `src/`. Os testes existentes foram executados de novo, e os traços
  foram re-simulados com o RTL atual por testbenches auxiliares mantidos
  **fora do repositório**. Casos-limite não cobertos pelos testes foram
  simulados com programas ad hoc. Nenhum valor foi aceito só porque um
  documento dizia que estava validado.
- **Definição de G2 usada aqui:** o G2 pedido para esta auditoria inclui a
  revisão técnica dos roteiros (G2 em [agents/README.md](agents/README.md))
  e a parte de G3 avaliável no papel: clareza, densidade, coerência visual e
  especificação das animações. O G3 formal, feito sobre o storyboard final
  do Visual Director, continua sendo um portão separado.

## A. Resumo executivo

A documentação está, no essencial, **fiel ao RTL**. Todos os sete casos de
traço pedidos foram reproduzidos por simulação com valores idênticos. As
linhas e os trechos de Verilog citados existem e dizem o que o texto
afirma. Os testes passam.

A auditoria encontrou **34 problemas**: 0 P0, 3 P1, 11 P2 e 20 P3.

- **Os três P1:**
  1. Um comportamento-limite estava descrito ao contrário: um JALR para
     endereço desalinhado faz o fetch parar de entregar instruções; ele não
     "busca a palavra alinhada".
  2. A penalidade de mispredict era descrita como "3 ciclos de bolha". No
     traço, Execute fica vazio por 2 ciclos e a instrução correta chega 3
     ciclos depois do desvio.
  3. O esqueleto de tracer publicado não carregava o programa T1. Com o
     comando documentado, ele simulava só NOPs.
- **Correções:** 28 problemas foram corrigidos em `./docs`, incluindo todos
  os P1 e P2.
- **Pendências:** restam 6, todas P3: ajustes editoriais de texto, decisões
  do dono do projeto e itens da etapa de implementação.

| Portão | Resultado |
| --- | --- |
| **G1** — fidelidade técnica | **APROVADO** |
| **G2** — roteiros audiovisuais e pedagógicos | **APROVADO** (com 4 pendências P3 registradas, não bloqueantes) |

## B. Estado do G1 — **APROVADO**

Os critérios de aprovação do G1, um a um:

| Critério | Situação | Evidência |
| --- | --- | --- |
| Sem P0/P1 pendentes | atendido | A-01, A-02 e A-03 corrigidos (seção D) |
| Afirmações arquiteturais fundamentadas no RTL | atendido | §B.1 |
| Traços essenciais reproduzidos | atendido | §E: 7/7 casos reproduzidos, mais T1 completo, T2 e preditor |
| Referências críticas corretas | atendido | 16 blocos de Verilog com cabeçalho e 23 trechos dos roteiros conferidos contra o arquivo; ~60 intervalos de linha das tabelas D inspecionados |
| Limitações explicitadas | atendido após correção | A-01, A-04, A-15 e A-16 documentados |

### B.1 Hipóteses arquiteturais confrontadas com o RTL

| Hipótese da equipe | Resultado | Evidência |
| --- | --- | --- |
| RV32I + MUL, MULH, MULHSU, MULHU | **confirmada**. DIV/REM são ilegais (no-op). Não é a extensão M completa | `instruction_decoder.v:31-38`. Simulação ad hoc dos 4 MUL na CPU completa (A-16) |
| Superescalar 4-wide, in-order | **confirmada**. A emissão é sempre um prefixo e não há reordenação | `issue_unit.v:24-33` |
| 4 estágios principais | **confirmada**: IF, ID/IS, EX e MEM/WB, com 3 fronteiras registradas (fila, ID/EX, EX/MEM) | `central_processing_unit.v:216-271` |
| Fila de 8 entradas entre Fetch e Decode/Issue | **confirmada**, com a condição de que o push exige ≥ 4 vagas e a janela é a cabeça da fila | `instruction_queue.v:38,50-57`; `front_end.v:126-139` |
| 4 lanes de execução | **confirmada**: 4 `execution_lane` idênticas, cada uma com ALU (incluindo multiplicador) e `branch_unit` | `execution_unit.v:47-65` |
| Forwarding entre estágios | **confirmada, com precisão necessária**. O mux de forwarding está no estágio ID/IS e as fontes são EX (resultado combinacional) e MEM/WB (saída do writeback). Não há forwarding "em EX" | `central_processing_unit.v:139-163,184-192` |
| Predição de desvios e recuperação | **confirmada**: bimodal com 64 contadores de 2 bits, BTB de 16 entradas com tag completa e recuperação em EX com `kill_mask`, flush da fila e ID/EX zerado | `branch_*.v`, `central_processing_unit.v:217,252` |
| Memory e Writeback num só estágio | **confirmada**: leitura combinacional da RAM; escrita do banco e da RAM na mesma borda | `memory_4wide.v:54-85`, `central_processing_unit.v:277-294` |

Pontos verificados além das hipóteses:

- `stall` do `branch_control` ligado em 0 na CPU (`front_end.v:92`).
- Prioridade do flush na fila (`instruction_queue.v:74`).
- Contador saturante e reset em `01` (`branch_predictor.v:50-97`).
- Prioridade da lane mais antiga na recuperação (`branch_recovery.v:52-72`).
- Escrita superada (`central_processing_unit.v:152-163`).
- Bypass store→load por lane e por byte (`memory_4wide.v:59-67`).
- `safe_prefix` (`memory_subsystem_4wide.v:69-79`).
- Condições de `write_enable` (`writeback_unit.v:36-38`).
- WAW no banco: a lane mais jovem vence (`register_bank.v:39-43`).
- `retire_valid = mem_valid` (`central_processing_unit.v:293`).

### B.2 Capacidade teórica × comportamento observado

- **Capacidade teórica:** 4 instruções por ciclo em fetch, emissão,
  execução, memória e aposentadoria.
- **Comportamento observado nos testes** (simulação RTL, `benchmark_cpu.sh`):
  - `independent`: IPC 3,73, com 48 ciclos de 4 aposentadorias em 52.
  - `raw_chain`: IPC 0,99, com 0 ciclos de 4 aposentadorias.
  - `loop` com predição: IPC 2,44.
  - `mixed` com predição: IPC 1,26.
  - Programa canônico: IPC 0,89.
- Os documentos fazem essa distinção (`overview.md` §2 e §7).

### B.3 Itens não verificados (não bloqueiam o G1)

- Números de síntese (Yosys/LibreLane) citados de `CPU_INTEGRATION.md` §12,
  por exemplo "RAM = ~48% das células". O `yosys` não está instalado neste
  ambiente. Esses números aparecem só nos documentos de arquitetura, com o
  aviso de que não representam área ASIC, e são **proibidos nos vídeos**
  (`technical-validation.md` §2).
- D11 (`ideas/`, pasta ignorada pelo Git): conferido só que
  `ideas/ordem.md` menciona TL-Verilog.

## C. Estado do G2 — **APROVADO**

Os critérios de aprovação do G2, um a um:

| Critério | Situação |
| --- | --- |
| G1 aprovado | sim |
| Sem P0/P1 pedagógicos/audiovisuais pendentes | sim (não houve P0/P1 no G2; os 8 P2 foram corrigidos) |
| Sete roteiros completos (A–H) | sim |
| Tempos = 90 s em cada episódio, cenas contíguas | sim: 7/7 verificados por script (somas e intervalos MM:SS) |
| Textos adequados a vídeo sem narração | sim. Restam 10 linhas com 13 palavras (limite: 12) e 3 encerramentos com leitura ligeiramente apertada (B-14 e B-15, P3) |
| Animações suficientemente especificadas | sim. Faltavam três convenções que levariam agentes diferentes a vídeos incompatíveis: passagem do clock, sequência de legendas e marcação de cena ilustrativa (B-01 a B-03, corrigidos) |
| Identidade visual consistente | sim, após B-04 (contraste) e B-09 (cores de estágio usadas fora do significado) |
| Implementação sem suposições técnicas importantes | sim. Todo valor de cena de traço está em `reference-traces.md`, e cada cena agora declara sua natureza (traço, estado final, estrutural ou ilustrativa) |

As pendências que restam (B-14 a B-17) são editoriais ou decisões do dono
do projeto. Nenhuma faz um vídeo ensinar algo errado.

## D. Problemas encontrados

Severidade: P0 bloqueante · P1 alto · P2 médio · P3 baixo.

### D.1 Técnicos (G1)

| ID | Sev. | Local | Descrição | Evidência | Impacto | Correção | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| A-01 | P1 | `architecture/fetch.md` §6 (e `CPU_INTEGRATION.md` §13.6) | O documento dizia que um JALR para endereço não múltiplo de 4 "busca a palavra alinhada". | `instruction_fetch.v:26` exige `pc[1:0]==0`. Simulação ad hoc com `addi x1,x0,0x22; jalr x0,0(x1)`: `fetch_pc` = 0x22, 0x32, 0x42… e `push = 0000` para sempre; `perf_retired` parou em 2 | Ensina um comportamento inexistente; quem testasse acharia a CPU travada | Texto reescrito com a evidência; divergência D12 registrada; nota cruzada em `execution.md` §6. O contrato antigo foi preservado | corrigido |
| A-02 | P1 | `architecture/pipeline.md` §4, `hazards-forwarding.md` §2 (origem: `CPU_INTEGRATION.md` §1) | "Desvio previsto errado: 3 ciclos de bolha". | Traço T1: mispredicts nos ciclos 5, 9 e 14; EX vazio em 6–7, 10–11 e 15–16 (2 ciclos); o alvo chega a EX em 8, 12 e 17 (3 ciclos depois). Pela estrutura, vale sempre: fetch em *c+1*, emissão em *c+2*, EX em *c+3* | Erro quantitativo sobre a penalidade | Reescrito como "a instrução correta chega a EX 3 ciclos depois; 2 ciclos de EX vazio"; D13 registrada; acrescentada afirmação proibida em `technical-validation.md` §2. O texto do EP04 já estava correto | corrigido |
| A-03 | P1 | `videos/technical-validation.md` §3 | O comando `vvp … +cycles=19   # T1` não produz T1: o esqueleto, sem `+hex`, deixava a ROM com NOPs. | O esqueleto extraído do documento e compilado imprimiu `mem_valid = 1111` em todos os ciclos, ou seja, PCs 0x00, 0x10… de NOPs | O procedimento oficial de reprodução dos traços falhava | O esqueleto passou a carregar T1 (literal de `central_processing_unit_tb.v:43-56`). Re-extraído, compilado e conferido: `mem_valid` reproduz o cronograma 3, 4, 5, 6, 9, 10, 13, 14, 15, 18; T2 confere nos ciclos 5 e 23 | corrigido |
| A-04 | P2 | `architecture/memory-writeback.md` §6 | Comportamento não documentado: um load mais jovem bloqueado pelo `safe_prefix` escreve **0** no seu `rd`, e os acessos com erro aposentam. | `memory_subsystem_4wide.v:60-61,67-79` e `central_processing_unit.v:287`. Simulação ad hoc: `lw x1,0x101(x0)` (desalinhado) e `lw x2,0x100(x0)` no mesmo grupo, com M[0x100] = 0x55 → `x2 = 0` | Limitação relevante e invisível nos testes | Documentado com a evidência | corrigido |
| A-05 | P2 | `hazards-forwarding.md` §2, linha "RAW dentro do grupo" | "A dependente sai no ciclo seguinte": não vale quando o produtor é um load. | Traço T2, ciclos 21–23: `add x15` sai 2 ciclos depois do `lw x14` | Generalização indevida | Custo separado para produtor de ALU e produtor load | corrigido |
| A-06 | P2 | `hazards-forwarding.md` §5.2 e EP05 §F, ciclo 4 | EX e MEM/WB eram mostrados vazios ("—") no ciclo 4. | Traço T2, ciclo 4: EX = 0x0C–0x18 (inclui `addi x5 = 7` na lane 3); MEM/WB = 0x04, 0x08 | Contradiz o traço e esconde a origem do 7 "superado" | Valores reais inseridos | corrigido |
| A-07 | P3 | `pipeline.md` §7 | A prioridade listava "stall da janela" como algo que para o fetch. | `front_end.v:92` (`.stall(1'b0)`); traço T2, ciclo 5: `stall = 1` e `push = 1111` | Contradizia `fetch.md` §3.5 | Corrigido, com referência | corrigido |
| A-08 | P3 | `pipeline.md` §8 | "Atrasa o fetch em 1 ciclo, como nos ciclos 3–4": o exemplo mostra 2 ciclos parados. | Traço T1, ciclos 3–4 com `fetch_enable = 0` | Imprecisão | Reescrito | corrigido |
| A-09 | P3 | `decode-issue.md` §6 | A cobertura de MUL omitia `execution_integration_tb.v:149` (um `mul` passa pelo decoder real). | arquivo de teste | Subestimava a cobertura | Acrescentado | corrigido |
| A-10 | P3 | `execution.md` §3.3 | O trecho de `branch_unit.v` estava condensado (várias instruções numa linha), sem ser literal. | `check_snippets.py`: 3 linhas sem correspondência | Violava a regra "Verilog literal" | Trecho literal, com `// ...` | corrigido |
| A-11 | P3 | `reference-traces.md` §2.1 | "`perf_stall_cycles` passa de 0 para 1 no ciclo 5" era ambíguo. | Traço T2: vale 0 no ciclo 5 e 1 no ciclo 6 | Ambiguidade de ciclo | Reescrito conforme a convenção de ciclos | corrigido |
| A-12 | P3 | `rtl-reference.md` D9 | Dizia que o cabeçalho do decoder fala só em "RV32I", mas a linha 3 menciona "M parcial". | `instruction_decoder.v:1-3` | Imprecisão | Reescrito | corrigido |
| A-13 | P3 | `rtl-reference.md` (topo) | Não dizia se as linhas valem no HEAD atual. | `git diff 2d61cd6 14a5ab7 -- src tests scripts inputs` vazio | Rastreabilidade | Nota acrescentada | corrigido |
| A-14 | P3 | `hazards-forwarding.md` §6 | Não explicava a interação do forwarding com lanes anuladas: as fontes de EX usam `ex_valid`, não `ex_effective`. | `central_processing_unit.v:141,217,252` | Lacuna pedida no escopo (§5.5) | Nota com a justificativa de por que é inofensivo | corrigido |
| A-15 | P3 | `memory-writeback.md` §3.4 | Não dizia que instruções ilegais nunca aposentam. | `issue_unit.v:33`; `retire_valid = mem_valid` | Lacuna | Acrescentado | corrigido |
| A-16 | P3 | `decode-issue.md` §6 | MUL não tem teste de regressão na CPU completa. | Simulação ad hoc nesta auditoria: `mul` −3×7 = 0xFFFFFFEB; `mulh` (0x80000000, −1) = 0; `mulhsu` (−3, 7) = 0xFFFFFFFF; `mulhu` (0x80000000, 0xFFFFFFFF) = 0x7FFFFFFF; `mulh` (−3, 7) = 0xFFFFFFFF; `mul` dependente = 441. Tudo igual ao cálculo em Python | Risco baixo; o EP04 só cita `mul` como "ALU" | Evidência registrada. Criar o teste é tarefa da equipe (esta auditoria não altera `tests/`) | pendente (mitigado) |
| A-17 | P3 | `CPU_INTEGRATION.md` §1 e §13.6 | Os contratos antigos mantêm os erros de A-01 e A-02. | D12, D13 | Leitores do contrato antigo | Preservados por política e registrados como divergências em `rtl-reference.md` §4 | pendente (registrado) |

### D.2 Audiovisuais e pedagógicos (G2)

| ID | Sev. | Local | Descrição | Evidência | Impacto | Correção | Estado |
| --- | --- | --- | --- | --- | --- | --- | --- |
| B-01 | P2 | todos os roteiros; `storyboard-template.md` | Nada distinguia animação conceitual de reprodução de traço. | EP01 c2–3 e EP05 c4 são ilustrativas; só o EP05 c6 dizia isso | O espectador poderia tomar uma ilustração por comportamento medido | Regra 8 no template, regra no `visual-style.md` §3, item no checklist de `technical-validation.md` §4, "Natureza das cenas" na seção H dos 7 episódios e selo "ilustrativo" no EP01 c2 | corrigido |
| B-02 | P2 | `visual-style.md`, template | Não havia regra para cenas com 3 linhas de texto diante do limite de 2 linhas visíveis. | EP02 c5/c6, EP03 c6, EP04 c6, EP05 c5/c6, EP07 c7 | Dois desenvolvedores fariam escolhas diferentes | Regra 9 do template e `visual-style.md` §3: as linhas aparecem em ordem, sincronizadas com o evento, no máximo 2 visíveis | corrigido |
| B-03 | P2 | `visual-style.md` §7 | Faltava a semântica do tique de clock: o que muda no tique e o que muda entre tiques. | Escopo §10 ("passagem dos ciclos") | Risco de mostrar um valor no ciclo errado | Regra "Passagem do clock" acrescentada | corrigido |
| B-04 | P2 | `visual-style.md` §2.3 | O documento dizia que "todas as cores passam 4,5:1", mas `BRAND_BLUE` tem 4,21 e `SIG_KILL` 3,98. | Cálculo WCAG 2 sobre `#0B1020` | Texto ilegível para parte do público | Tabela com as razões medidas e regras de uso das duas cores | corrigido |
| B-05 | P2 | template e `technical-validation.md` §4 | A tolerância era "90 s ± 3 s", mas o requisito é 90 s exatos. | escopo | Requisito enfraquecido | Mudado para "90 s exatos"; a faixa 87–93 s ficou só para o vídeo renderizado | corrigido |
| B-06 | P2 | EP05, cena 6 | "Uma cadeia de dependências roda a 1 instrução por ciclo" é falso para cadeias com load. | A-05 | Generalização indevida na tela | Texto passou a "cadeias de operações de ALU" (12 palavras) | corrigido |
| B-07 | P2 | EP05, cena 7 (tabela na tela) | A coluna "Custo" da linha "produtor no mesmo grupo" dizia "ordem preservada", que não é um custo. | — | Tabela incoerente | Passou a "1 ciclo" | corrigido |
| B-08 | P2 | EP07, §F.2 (notas) | Dizia que 0x40 e 0x44–0x50 foram "descartadas sem emissão", mas foram **emitidas** e descartadas. O tratamento também era inconsistente com a linha 0x28/0x2C. | Traço T1: `issue_valid` 0001 no c9 e 1111 no c17 | Erro factual na referência do diagrama | Nota reescrita, com a decomposição de `perf_squashed` = 4 + 4 + 3 + 7 = 18 | corrigido |
| B-09 | P3 | EP07, cena 2 | Usava azul e violeta (cores de estágio) para trechos do programa. | `visual-style.md` §2.2 | Ambiguidade de cor | Cores semânticas e `TEXT_DIM` | corrigido |
| B-10 | P3 | EP06, cena 3 | Os 4 loads em sequência (~3 s cada) poderiam sugerir ciclos consecutivos, mas T3 é estado final. | `reference-traces.md` §3 | Leitura temporal falsa | Nota "sem `ClockIndicator`" | corrigido |
| B-11 | P3 | `production-guide.md` §3–4 | O exemplo de cabeçalho citava a cena e o tempo errados (EP05 "Cena 3 00:25–00:41"). A tabela "Usado em" estava incompleta. A API do `VerilogPanel` divergia do uso nos roteiros (`anchor`). | roteiros EP02/EP04 | Confusão na implementação | Exemplo, tabela e API unificados | corrigido |
| B-12 | P3 | template | A lista de status omitia `implementado` e `publicado`. | `agents/README.md`, regra 5 | Inconsistência | Lista completada | corrigido |
| B-13 | P3 | `visual-style.md` §7 | A regra "1 evento a cada 1,5 s" conflitava com listas que entram rápido (EP05 c4, EP06 c5). | roteiros | Ambiguidade | Esclarecido: uma lista que termina em ≤ 2 s conta como 1 evento | corrigido |
| B-14 | P3 | EP01 c3; EP02 c3 (2 linhas) e c6; EP03 c3 e c5; EP05 c5 (2 linhas) | 10 legendas com 13 palavras (limite: 12). | contagem por script | Leitura um pouco mais longa | Encurtar no G3 sem mudar o sentido técnico | pendente |
| B-15 | P3 | encerramentos do EP02 (17 palavras), EP03 (16) e EP06 (17), cada um com 5 s | Abaixo de `palavras/3` (≈ 5,3–5,7 s). | contagem por script | Leitura apertada | Encurtar a frase-resumo, sem alterar a duração total | pendente |
| B-16 | P3 | EP07 c8; `visual-style.md` §8 | Link do repositório e créditos indefinidos. | ⚠ existente | Encerramento da série incompleto | Decisão do dono do projeto | pendente |
| B-17 | P3 | `production-guide.md` §1 | A versão do Manim não está fixada, e a instalação das fontes Inter e JetBrains Mono não foi verificada. | Manim não está instalado no ambiente | Risco de API e de render | Fixar na criação de `videos/requirements.txt` | pendente (etapa de implementação) |

**Contagem:** P0 0 · P1 3 · P2 11 · P3 20 · **total 34**.
Corrigidos: 28 (P1 3/3, P2 11/11, P3 14/20). Pendentes: 6, todos P3
(A-16, A-17, B-14, B-15, B-16, B-17).

## E. Verificação dos traces

Ferramentas: o tracer completo da etapa anterior (`trace_tb.v`, fora do
repositório) foi **recompilado com o RTL atual** e comparado linha a linha
com a saída antiga (T1, ciclos 0–18: idêntica; T2, ciclos 0–39: idêntica).
O esqueleto corrigido de `technical-validation.md` foi extraído do próprio
documento, compilado e conferido. O traço do preditor/BTB foi re-executado.

| Caso | Documentado | Observado | Resultado |
| --- | --- | --- | --- |
| EP01: 4 `addi` aposentam no ciclo 3 | `retire_valid = 1111` no c3, PCs 00 04 08 0C, x1..x4 = 1..4 | idem (MEM c3: `we = 1111`, rd 1–4, dados 1–4); checado também por `central_processing_unit_tb.v:31` | **reproduzido** |
| EP02: fetch do laço nos ciclos 10–12 | `fetch_pc = 0x2C`, push `0011`, `pred_taken = 0010`, ocupação 0/2/3, janela do c12 = 30 2C 30 | idem; contador 12: 01 (c0–9) → 10 (c10–13) → 11 (c14) → 10 (c15–18); BTB[12] válido a partir do c10, com alvo 0x2C e tipo 0 | **reproduzido** |
| EP03: `raw_group = 0110` e 1 emissão | c2: `raw_group = 0110`, `issue_valid = 0001`, count 1 | idem; c1/c3/c4 = 0000/0010/0000 e 1111/0001/1111 | **reproduzido** |
| EP04: `kill_mask = 1100`, x8 nunca escrito | c5: `taken = 0010`, `mispred = 1`, lane 1, alvo 0x24, `kill = 1100`; x8 = 0 | idem; MEM c6 `valid = 0011` (18, 1C); x8 ausente no estado final; tb:76 | **reproduzido** |
| EP05: prioridade de forwarding e 0x55 no ciclo 6 | T1 c3: `forward_source = 11111000`, `hit_rs1 = 0001`, `hit_rs2 = 0011`. T2 c5: `forward_source = 0`, `resolved = 1110`, `issue = 0000`; c6: fonte 7 entrega 0x55 | idem, incluindo `addi x5 = 7` em MEM/WB lane 3 no c5 (superada); `x6 = 0xAA` | **reproduzido** (corrigida a tabela do c4, A-06) |
| EP06: store e load no mesmo ciclo em 0x110 | T2 c23: MEM/WB `valid = 0011`, `sw` na L0, `lw` na L1 lê 0x77; `we = 0010`; fonte 6 | idem (`forward_source = 01000000`); estado final x14 = 0x77, x15 = 0xEE, x16 = 0x77, x17 = 0x55, x18 = 0xCC | **reproduzido**. O valor "0" antes da borda depende do testbench zerar a RAM; isso está documentado |
| EP07: 19 ciclos, 17 instruções, IPC ≈ 0,89 | `perf_cycles = 19`, `retired = 17`, `mispredicts = 4`, `correct = 1`, `squashed = 18` | idem (17/19 = 0,8947); tb:80–83; diagrama §F.2 conferido célula a célula | **reproduzido** (nota §F.2 corrigida, B-08) |
| T4: benchmarks | tabela de `reference-traces.md` §4 | `sh scripts/benchmark_cpu.sh`: valores idênticos (IPC arredondado; o log imprime truncado) | **reproduzido** |
| T3: bytes | x8 = 0x12345678; lb/lbu/lh/lhu = 0x78/0x12/0x1234/0x5678 | `inputs/cpu/memory.state.hex` (linhas de x8 e x11–x14) e PASS de `cpu_program memory` | **sustentado** (estado final de referência; sem traço ciclo a ciclo, como documentado) |

Divergências de valor nos traços: **nenhuma**. Os problemas da seção D são
de redação, generalização ou procedimento, não de números.

## F. Avaliação por episódio

Todos os episódios estão completos (A–H), somam 90 s com cenas contíguas e
agora estão com status `revisado-técnico`.

### EP01 — Quatro instruções por ciclo — **aprovado (G1/G2)**
- **Pontos fortes:** o exemplo mínimo e verificável (4 `addi` no ciclo 3);
  a distinção superescalar × out-of-order com um caso real (`beq` pronto
  mas bloqueado); IPC sempre com origem.
- **Problemas:** B-01 (cenas 2–3 ilustrativas sem marcação); B-14 (cena 3,
  13 palavras).
- **Correções:** selo "ilustrativo" e contador genérico na cena 2; natureza
  das cenas em H.
- **Pendências:** B-14.

### EP02 — Fetch — **aprovado (G1/G2)**
- **Pontos fortes:** backpressure mostrada com valores reais (0→4→4→7); o
  corte do grupo e a janela `30 2C 30` vêm do testbench; o treino é
  mostrado ciclo a ciclo.
- **Problemas:** B-14 (3 linhas com 13 palavras); B-15 (encerramento); a
  cena 5 é densa (risco já registrado em H).
- **Correções:** natureza das cenas; API do `VerilogPanel` (âncora ×
  destaque) esclarecida no guia (B-11).
- **Pendências:** B-14, B-15.

### EP03 — Decode e Issue — **aprovado (G1/G2)**
- **Pontos fortes:** os campos de `0x002082b3` foram conferidos bit a bit;
  a progressão janela → banco → RAW → prefixo é clara.
- **Problemas:** B-14 (cenas 3 e 5); B-15 (encerramento).
- **Correções:** natureza das cenas.
- **Pendências:** B-14, B-15.

### EP04 — Execute — **aprovado (G1/G2)**
- **Pontos fortes:** a penalidade foi dita corretamente ("chega a Execute
  3 ciclos depois"); a anulação de 0x24 no caminho certo é explicada; x8 = 0
  é verificado pelo testbench.
- **Problemas:** nenhum próprio. O documento de arquitetura de apoio tinha
  A-02 e A-10.
- **Correções:** natureza das cenas.
- **Pendências:** nenhuma.

### EP05 — Hazards e Forwarding — **aprovado (G1/G2)**
- **Pontos fortes:** forwarding de duas fontes no mesmo ciclo com valores
  reais; a regra da escrita superada é demonstrada com o caso que a exige;
  o cenário "sem forwarding" é rotulado como ilustrativo.
- **Problemas:** B-06 (generalização na tela); B-07 (tabela); A-06 (tabela
  F); B-14 (cena 5).
- **Correções:** texto da cena 6, tabela da cena 7, ciclo 4 da tabela F e
  natureza das cenas.
- **Pendências:** B-14.

### EP06 — Memory e Writeback — **aprovado (G1/G2)**
- **Pontos fortes:** o bypass store→load é mostrado com o código literal
  (`older<r`); a dependência do zeramento da RAM pelo testbench está
  explícita; a aposentadoria usa o cronograma do testbench.
- **Problemas:** B-10; B-15 (encerramento).
- **Correções:** nota "sem `ClockIndicator`" na cena 3 e natureza das
  cenas.
- **Pendências:** B-15.

### EP07 — Programa completo — **aprovado (G1/G2)**
- **Pontos fortes:** diagrama F.2 conferido célula a célula; contadores
  finais verificados pelo testbench; contraste de IPC com origem.
- **Problemas:** B-08 (nota do diagrama); B-09 (cores); B-16 (créditos).
- **Correções:** nota reescrita com a decomposição de `perf_squashed`;
  cores semânticas; natureza das cenas.
- **Pendências:** B-16.

## G. Arquivos modificados (somente em `./docs`)

| Arquivo | Alteração |
| --- | --- |
| `docs/AUDIT_G1_G2.md` | **novo** (este relatório) |
| `docs/README.md` | seção "Auditoria" com link para este relatório |
| `docs/architecture/fetch.md` | A-01 |
| `docs/architecture/pipeline.md` | A-02, A-07, A-08 |
| `docs/architecture/hazards-forwarding.md` | A-02, A-05, A-06, A-14 |
| `docs/architecture/memory-writeback.md` | A-04, A-15 |
| `docs/architecture/decode-issue.md` | A-09, A-16 (evidência de MUL) |
| `docs/architecture/execution.md` | A-10 e nota cruzada de A-01 |
| `docs/architecture/rtl-reference.md` | A-12, A-13, D12, D13 |
| `docs/videos/reference-traces.md` | A-11 |
| `docs/videos/technical-validation.md` | A-03 (esqueleto que carrega T1), 3 novas afirmações proibidas, checklist de 90 s exatos e de natureza das cenas, registro desta auditoria |
| `docs/videos/storyboard-template.md` | B-01, B-02, B-05, B-12 |
| `docs/videos/visual-style.md` | B-02, B-03, B-04, B-13 e selo "ilustrativo" |
| `docs/videos/production-guide.md` | B-11 |
| `docs/videos/README.md` | tabela de estado |
| `docs/videos/episodes/01`…`07` | status no cabeçalho, "Natureza das cenas" na seção H; EP01 (B-01), EP05 (A-06, B-06, B-07), EP06 (B-10), EP07 (B-08, B-09) |

Os contratos antigos (`CPU_INTEGRATION.md`, `BRANCH_PREDICTION_CONTRACT.md`,
`GABRIEL_BACKEND_CONTRACT.md`) **não foram alterados**; seus erros estão
registrados como divergências D1–D13. `docs/agents/*` também não foi
alterado: não houve problemas nesses arquivos.

## H. Riscos para a produção

1. **Densidade do EP07:** diagrama de 19 colunas. Mitigação prevista em H:
   janela de ~6 ciclos. Confirmar no contact sheet a 854×480.
2. **EP02, cena 5:** BTB e FSM juntos em 16 s. Se o contact sheet ficar
   carregado, aplicar a divisão sugerida em H.
3. **Versão do Manim e fontes** (B-17): APIs de `Code`, `Text` e
   `MarkupText` mudam entre versões. Fixar a versão antes do primeiro
   componente.
4. **Traços como JSON:** `extract_trace.py --check` contra
   `reference-traces.md` é a única proteção contra valor divergente no
   código. Implementá-lo antes do EP02.
5. **Zeramento da RAM pelo testbench:** o tracer de vídeo precisa zerar a
   RAM (o esqueleto já faz isso); senão, o valor "antes da borda" do EP06
   cena 4 sai `x`.
6. **Mudança no RTL:** qualquer commit em `src/` invalida linhas citadas.
   O `VerilogPanel` com âncora obrigatória é a proteção; não remover.
7. **Contrato antigo × documentação nova:** quem consultar
   `CPU_INTEGRATION.md` encontrará "3 ciclos de bolha" e o JALR
   "realinhado". Os roteiros seguem a documentação nova (D12, D13).

## I. Recomendações (apenas o necessário antes de produzir)

1. **Antes do EP01:** fixar a versão do Manim em `videos/requirements.txt`,
   instalar e conferir as fontes (B-17), e aplicar as regras de vídeo ao
   `.gitignore` (`production-guide.md` §9, fora do escopo desta auditoria).
2. **G3 formal do EP01** (Visual Director → Reviewer): esta auditoria já
   cobre o roteiro; resta validar o storyboard visual final e encurtar a
   linha da cena 3 (B-14).
3. **Antes do EP02, EP03, EP05 e EP06:** resolver B-14 e B-15 no G3 de cada
   um. É edição de texto, sem mudança técnica.
4. **Antes do EP07:** o dono do projeto define link e créditos (B-16).
5. **Recomendação à equipe do RTL (fora do escopo dos vídeos):** acrescentar
   um programa com MUL ao `scripts/gen_cpu_programs.py` (A-16) e corrigir
   §1 e §13.6 de `CPU_INTEGRATION.md` (A-17).

**Recomendação final:** **pode iniciar o EP01** (componentes-base e
episódio 01) assim que o G3 formal do EP01 for registrado. Não há
pendência técnica que afete o EP01.

## Apêndice — verificações executadas

| Verificação | Resultado |
| --- | --- |
| `sh scripts/test_cpu.sh` | código 0; "10 testes da CPU passaram" |
| `sh scripts/test_joao.sh`, `test_execution.sh`, `test_dielson.sh`, `test_gabriel.sh`, `test_benjamin.sh` | todos com código 0; todas as linhas `PASS` presentes |
| `sh scripts/benchmark_cpu.sh` | código 0; tabela idêntica a `reference-traces.md` §4 e `overview.md` §7 |
| `git diff 2d61cd6 HEAD -- src tests scripts inputs` | vazio |
| Tracer T1/T2 recompilado × saída anterior | idêntico |
| Esqueleto de `technical-validation.md` (após A-03) | compila; `mem_valid` = cronograma do testbench |
| Simulações ad hoc (fora do repositório) | JALR desalinhado (A-01); falha de acesso no grupo (A-04); família MUL (A-16) |
| Trechos de Verilog dos docs × `src/` | 16 blocos com cabeçalho, 23 trechos dos roteiros e 3 de `fetch.md`: todas as linhas conferem (após A-10) |
| Links e âncoras Markdown em `docs/` | 0 quebrados |
| Duração dos episódios | 7/7 com 90 s e cenas contíguas |
| Contraste de cores | calculado (B-04) |
| `git status` / commits | só `docs/` alterado; nenhum commit criado |
