# Revisão G3 do EP04 — Execute: quatro ALUs e a hora da verdade

> Data: 2026-12-05 · RTL: `src/` idêntico ao commit `2d61cd6` (`git status -- src tests scripts` vazio) ·
> Escopo: roteiro [04-execution.md](videos/episodes/04-execution.md) e a nova especificação visual
> [04-execute-visual.md](videos/episodes/04-execute-visual.md). Mesmo procedimento dos G3 do
> [EP01](AUDIT_G3_EP01.md), do [EP02](AUDIT_G3_EP02.md) e do [EP03](AUDIT_G3_EP03.md). Nenhum commit.

## A. Resultado

### **G3 APROVADO** — EP04 "Execute: quatro ALUs e a hora da verdade"

Esta é a aprovação **documental** do roteiro e da especificação visual, feita pelo agente antes da
implementação, com a evidência abaixo. Ela não aprova vídeo nenhum: o vídeo passa pelo G4, que é humano. As
decisões que pedem confirmação humana estão em §H; nenhuma bloqueia a implementação.

A aprovação não se apoia na existência do storyboard. O roteiro original tinha 6 problemas que impediam
implementar sem decidir nada (C-01 a C-06) e 3 afirmações que o traço não sustenta como estavam (C-07 a C-09).
Todos foram resolvidos no roteiro e na especificação antes de qualquer código de cena.

| # | Critério G3 | Situação | Evidência |
| --- | --- | --- | --- |
| 1 | Todas as cenas visualmente especificadas | ✅ | [04-execute-visual.md](videos/episodes/04-execute-visual.md): regiões, geometria, estilos e linha do tempo absoluta das 8 cenas |
| 2 | Textos revisados | ✅ | §C: 16 legendas medidas (palavras, largura, tempo visível); nenhuma passa dos limites |
| 3 | Duração total 90 s | ✅ | 4 + 13 + 13 + 10 + 14 + 18 + 13 + 5 = 90 s (redistribuição em C-01) |
| 4 | Transições coerentes | ✅ | [visual §2](videos/episodes/04-execute-visual.md#2-continuidade); um único salto de ciclo (M8, 2 → 5, cena 5) |
| 5 | Implementável em Manim | ✅ | primitivas do Manim CE 0.22.1 já usadas na série e os componentes de §F |
| 6 | Identidade visual da série | ✅ | mesma paleta, Inter / JetBrains Mono, abertura, mini-mapa, relógio, tokens, painéis, M1–M10, lane 0 em cima, máscaras em coluna do EP03 |
| 7 | Sem dados inventados | ✅ | todo valor vem de `videos/data/t1_execute.json`, traço **observado** novo (§E); a classe de cada valor está em [visual §0.4](videos/episodes/04-execute-visual.md#04-origem-de-cada-valor) |
| 8 | Exemplos fiéis ao RTL e ao traço | ✅ | §D: 18 afirmações conferidas |
| 9 | Sem pendência visual bloqueante | ✅ | §H |
| 10 | O implementador não precisa tomar decisões visuais fundamentais | ✅ | colunas das lanes, `kill_mask` e bloqueio da escrita, previsto × real, grade de penalidade e origem de cada valor estão definidos |

### Conflitos registrados

Hierarquia: visual-style > roteiro > guia > novas decisões. O RTL prevalece sobre qualquer texto.

| # | Conflito | Resolução |
| --- | --- | --- |
| C-01 | O roteiro dava 9 s à cena 7, que tem de separar 4 estados (presente, anulada, resultado calculado, escrita efetiva) **e** mostrar a penalidade com os ciclos vazios. Não cabia sem cortar a explicação. | Cenas 2–4 encurtadas (14 → 13, 14 → 13, 12 → 10 s) e cena 7 de 9 → 13 s. Total mantido em 90 s. |
| C-02 | O roteiro descrevia a penalidade como "2 ciclos". O traço mostra outra coisa: o erro é detectado no ciclo 5, Execute fica vazio nos ciclos 6 e 7 e 0x24 chega a Execute no ciclo 8. | O vídeo mantém **as duas medidas** separadas: "chega 3 ciclos depois" (5 → 8) e "2 ciclos sem instrução em Execute" (6 e 7). Elas vêm de `ExecuteTrace.penalty(5)`, e o teste garante que as bolhas são exatamente as do traço. A legenda 07b diz "3 ciclos depois", e um rótulo abaixo dela diz "2 ciclos sem instrução em Execute". |
| C-03 | A cena 4 lista `sub`, `xor`, `mul`, `lw`, `lui`, mas o T1 não tem nenhuma delas. | A cena 4 é declarada **estrutural**: uma tabela de tipos de resultado, sem valores e sem PCs do traço. A tabela segue `execution_lane.v:69-73` (`wb_sel`), e as operações vêm do `case` da ALU (14 operações, inclusive MUL/MULH* 10–13; G1/G2 A-16). O painel mostra o `case (wb_sel)` real. |
| C-04 | O roteiro desenhava um mux de resultado por linha da tabela. Seriam quatro cópias do mesmo mux. | Um mux único à direita, com as entradas ALU / PC+4 / imediato. Cada linha da tabela acende a entrada que usa. Load e store acendem "ALU", porque o endereço sai da ALU. |
| C-05 | A fila da cena 6 aparecia à esquerda das lanes, cruzando as colunas de operandos. | A fila, o painel previsto × real e o PC ficam **à direita** (x ≥ 1,7), e a máscara `kill_mask` fica entre o resultado e a escrita. |
| C-06 | O texto "a fila é esvaziada" podia sugerir que só a fila perde instruções. Na verdade, o grupo que estava sendo emitido no ciclo 5 (0x28, 0x2C, `issue_valid` = 0011) também é descartado: o registrador ID/EX recebe `ex_valid <= 0` no mispredict (`central_processing_unit.v:216-218`). | A cena 6 mostra as duas entradas como "descartadas", e a cena 7 mostra "Decode/Issue: descartadas" no ciclo 5 e "vazia" no ciclo 6. |
| C-07 | O roteiro chamava o `beq` de "rosa" e dava a ele um resultado. A lane do `beq` tem `reg_write` = 0, e a ALU dela soma 0 + 0 = 0. O valor existe, mas não vai a lugar nenhum. | Na tabela, o resultado do `beq` aparece como "—" (sem destino). O token usa `SIG_BRANCH`, e os valores de comparação aparecem na branch unit (`rs1 = 0`, `rs2 = 0`). Teste `test_branch_result`. |
| C-08 | Os operandos de `add x7, x6, x4` no ciclo 5 (6 e 4) chegam por encaminhamento: x6 acabou de ser calculado e ainda não está no banco. | A cena 5 mostra os valores de `operand_a/b` observados, sem explicar de onde vêm. O encaminhamento é assunto do EP05, como o EP03 já havia combinado (V-04 de lá). Nenhuma fala diz que os valores foram "lidos do banco". |
| C-09 | 0x24 (`addi x9`) é anulada no ciclo 5, mas está **no caminho certo**. Ela foi buscada junto do caminho sequencial e é mais jovem que o desvio. | Rótulo "0x24 será buscado de novo" na lane 3, e a cena 7 mostra 0x24 chegando a Execute no ciclo 8. x9 = 9 no estado final vem dessa reexecução, que escreve no fim do ciclo 9 (traço). |
| C-10 | O `execution_unit` tem uma saída `redirect`, mas ela está **desconectada** na CPU. A recuperação passa pelo `branch_recovery` dentro de `branch_control`. | O vídeo não mostra nem cita `redirect`. A seta "PC ← 0x24" representa `pc_load` do front-end (observado no ciclo 5: `pc_load` = 1, valor 0x24). |
| C-11 | O roteiro pedia o painel `branch_recovery.v:43-49`. São 7 linhas: o painel passaria da altura de R-MID. | O painel usa as linhas 48–49 (`lane_mispredict`). As linhas 43–46, de `predicted_next` e `actual_next`, aparecem traduzidas no painel previsto × real. Depois vem o painel 70–72 (`kill_mask`). |
| C-12 | Os nomes dos arquivos novos: a tarefa pede `04-execute-visual.md` e `04-execute-narration.md`, e o roteiro existente é `04-execution.md`. | O roteiro mantém o nome (G1/G2, links da série). Os documentos novos usam `04-execute-*`, como pedido, e se ligam entre si. |

Nenhum problema técnico reabre o G1/G2.

## B. Revisão cena por cena

| ID | Cena | Aspecto | Problema | Decisão |
| --- | --- | --- | --- | --- |
| V-01 | 1 | ritmo | O subtítulo tem 10 palavras. | Mesma sequência do EP02 e do EP03: o título entra em 0,3 s e sai em 3,7 s, ficando 3,4 s na tela (mínimo 3,3). |
| V-02 | 2 | clareza | O diagrama da lane tem 14 rótulos. | Construção em 4 tempos (entradas → muxes → ALU → mux de resultado e branch unit), com cerca de 2 s cada, e depois um pulso de dados. O painel `operand_selection.v:22-23` entra só depois da construção. |
| V-03 | 2 | fidelidade | A branch unit podia parecer alimentada pela saída da ALU. | A branch unit tem entradas próprias: um barramento fino sai de rs1/rs2/PC/imm **antes** dos muxes, e as saídas são `taken` e `target`. Em `execution_lane.v`, ela recebe `rs1_fwd`, `rs2_fwd`, PC e imediato. |
| V-04 | 2 → 3 | continuidade | "O diagrama encolhe e é replicado" precisava de uma forma concreta. | O diagrama se transforma (`ReplacementTransform`) na linha L0 da vista compacta (A, B, ALU com a operação, resultado), e as linhas L1–L3 aparecem como cópias, escalonadas em 0,12 s. |
| V-05 | 3 | fidelidade | Os valores não podiam ser digitados à mão. | Os valores de A, B, operação e resultado de cada lane vêm de `x_exec` do ciclo 2. O carregamento recalcula `alu(op, A, B)` e confere o resultado contra `alu_result` e `ex.result`. |
| V-06 | 3 | clareza | O roteiro pedia "flash laranja" nos 4 resultados ao mesmo tempo. | Os 4 resultados aparecem no **mesmo** `play` (sem escalonamento), com borda `ST_EXEC` piscando. A coluna `ex_valid` = 1111 entra depois, com "L3…L0". |
| V-07 | 4 | fidelidade | "lw, sw → endereço" e "AUIPC" passam pela ALU, não pelo mux de resultado. | "endereço = rs1 + imm (via ALU)" acende a entrada ALU. A nota de rodapé "AUIPC: a ALU soma PC + imediato." fica em Inter 26 `TEXT_DIM`. |
| V-08 | 4 → 5 | continuidade | As cenas 3 e 5 usam ciclos diferentes (2 e 5). | Salto M8 para a frente no relógio (2 → 5), sem tiques: os ciclos 3 e 4 foram vistos no EP03. As linhas mantêm a geometria da cena 3. |
| V-09 | 5 | foco | Quatro lanes e o zoom ficariam na mesma vista. | L0, L2 e L3 a 50 % (o roteiro pedia 50 %). A lane 1 fica em foco, com um conector rosa até a caixa "branch unit · L1" à direita. |
| V-10 | 5 | fidelidade | "sempre tomado" precisava de prova. | A comparação mostra `rs1 = 0` e `rs2 = 0` (`rs*_value` observados), o comparador "=" e `taken = 1` (observado). O somador mostra `PC 0x1C + imm 8 = 0x24`, com `target` observado e conferido contra `pc + imm`. |
| V-11 | 6 | fidelidade | Previsão, resolução e divergência não podiam se misturar. | "Previsto" tem contorno **tracejado** `SIG_BRANCH` (um palpite do Fetch), "Real" tem contorno **sólido** `ST_EXEC` (calculado), e o símbolo "≠" com ✕ fica em `SIG_STALL` (divergência). Os três entram em tempos diferentes. Os valores vêm de `ExecuteTrace.prediction(5, 1)`. |
| V-12 | 6 | clareza | A ordem dos bits de "1100" confunde, porque a lane 0 está em cima e é o bit da direita. | A máscara `kill_mask` vai **em coluna**, um bit na altura de cada lane (L2 e L3 = 1), com a palavra do RTL "1100" no rodapé e "L3…L0" abaixo. É a mesma convenção das máscaras do EP03. |
| V-13 | 6 | fidelidade | Uma lane anulada tem resultado calculado, e mostrar o resultado sumindo sugeriria "desfazer". | M5 nos tokens de L2 e L3 (contorno `SIG_KILL`, ✕ e texto `TEXT_DIM`). Os resultados 99 e 9 **continuam visíveis**, apagados. A seta de escrita depois da máscara **termina numa barra** (⊣ `SIG_KILL`) nas lanes anuladas e passa (`SIG_OK`) em L0 e L1. Nada é escrito e depois desfeito. |
| V-14 | 6 | fidelidade | 0x24 está no caminho certo. | Ver C-09. |
| V-15 | 6 | continuidade | O tique do ciclo 5 → 6 tinha de respeitar M5 e M7. | No tique, L0 e L1 saem para a direita (rótulo "seguem para Mem/WB"), L2 e L3 fazem FadeOut, e as colunas ficam vazias (Execute vazio no ciclo 6, observado). O relógio vai a 6. |
| V-16 | 7 | fidelidade | "x8 nunca é escrito" tinha de distinguir os 4 estados. | Quatro cartões: "Em Execute" (ciclo 5 · lane 2), "Resultado calculado" (99), "Anulada" (`kill_mask`) e "Escrita em x8: não", com o detalhe "Mem/WB, ciclo 6: válida = 0" (observado: `mem.valid[2]` = 0, `write_enable` = 0). O banco mostra x7 = 10, x8 = 0 e x9 = 9 no estado final. Nenhuma escrita em x8 existe no traço. |
| V-17 | 7 | fidelidade | "Bolha" não podia ser inventada. | A `CycleGrid` mostra Fetch, Decode/Issue e Execute nos ciclos 5–8, só com o que o traço tem. Fetch: espera (`fetch_enable` = 0), 0x24, 0x34, espera. Decode/Issue: descartadas, vazia, 0x24 0x28 0x2C, depois 0x30…. Execute: beq, bolha, bolha, 0x24. As chaves dizem "2 ciclos sem instrução em Execute" e "3 ciclos depois". |
| V-18 | 7 | clock | O relógio tinha de ser coerente com as colunas. | A grade começa com as colunas 5 e 6 (o relógio já está em 6). Os tiques 6 → 7 e 7 → 8 preenchem as colunas 7 e 8. |
| V-19 | 2–7 | legibilidade | Ligaduras nos painéis. | `VerilogPanel(ligatures=False)` em todos os painéis, como no EP03. |
| V-20 | 8 | ritmo | O resumo e o "Próximo" dividem 5 s. | Escalonados como no EP03: 4,3 s e 3,2 s na tela. |

## C. Revisão dos textos

Limites: 12 palavras por linha, largura ≤ 11 u (R-CAP), tempo visível ≥ máx(2,0 s; palavras / 3).
Larguras medidas com as fontes instaladas (Inter 36; a 08a em `scene_title`, fora de R-CAP, ≤ 13,2 u da área
segura). O tempo visível é o planejado na [especificação](videos/episodes/04-execute-visual.md#1-linha-do-tempo-absoluta),
e `test_ep04.py` o confere.

| Legenda | Texto | Palavras | Largura (u) | Visível planejado (s) | Mínimo (s) |
| --- | --- | --- | --- | --- | --- |
| 01b | EP 04 · Execute: quatro ALUs e a hora da verdade | 10 | 6,24 | 3,4 | 3,3 |
| 02a | Cada lane: escolhe operandos → ALU → escolhe o resultado. | 8 | 7,68 | 11,4 | 2,7 |
| 02b | Ao lado, a branch unit decide desvios. | 7 | 4,78 | 5,4 | 2,3 |
| 03a | Ciclo 2: quatro ALUs somam ao mesmo tempo. | 8 | 5,88 | 11,2 | 2,7 |
| 03b | x0 + 1 · x0 + 2 · x0 + 3 · x0 + 4 | 8 | 3,83 | 6,6 | 2,7 |
| 04a | Load e store usam a ALU para calcular o endereço. | 10 | 6,41 | 7,4 | 3,3 |
| 04b | JAL guarda PC + 4; LUI guarda o imediato. | 8 | 5,34 | 3,4 | 2,7 |
| 05a | A branch unit compara rs1 e rs2 e calcula o alvo. | 11 | 6,08 | 10,6 | 3,7 |
| 05b | beq x0, x0: sempre tomado → alvo 0x1C + 8 = 0x24 | 9 | 6,50 | 5,2 | 3,0 |
| 06a | Previsto: 0x20. Real: 0x24. A previsão errou. | 7 | 5,55 | 8,2 | 2,3 |
| 06b | Anula as lanes mais jovens: kill_mask = 1100 | 7 | 5,53 | 10,8 | 2,3 |
| 06c | Esvazia a fila e recomeça a busca em 0x24. | 9 | 5,47 | 7,2 | 3,0 |
| 07a | x8 nunca é escrito: o caminho errado não chega ao estado. | 11 | 7,46 | 11,2 | 3,7 |
| 07b | Custo: a instrução certa chega a Execute 3 ciclos depois. | 10 | 7,18 | 3,4 | 3,3 |
| 08a | 4 lanes · resultados em paralelo · desvios conferidos em Execute | 9 | 11,08 | 4,3 | 3,0 |
| 08b | Próximo: Hazards e Forwarding | 4 | 3,90 | 3,2 | 2,0 |

Nenhuma legenda precisou ser encurtada. Os valores das legendas (0x20, 0x24, 1100, "3 ciclos", "Ciclo 2", os
quatro imediatos, `0x1C + 8`) são conferidos contra o traço por `test_ep04.py`.

Rótulos acrescentados ao roteiro na revisão: "não tomado · BTB vazio", "tomado · calculado em Execute",
"descartadas", "0x24 será buscado de novo", "seguem para Mem/WB", os quatro cartões, "Mem/WB, ciclo {c}:
válida = 0", "estado final", "bolha", "vazia", "espera", "2 ciclos sem instrução em Execute" e "3 ciclos depois".

## D. Fidelidade técnica (roteiro × RTL × traço)

| # | Afirmação | RTL | Traço T1 (`t1_execute.json`) |
| --- | --- | --- | --- |
| 1 | 4 lanes idênticas, uma ALU por lane | `execution_unit.v:47-65` (`generate`, `LANE[i]`) | `x_exec.alu_result` com 4 valores por ciclo |
| 2 | Operando A = PC ou rs1; B = imediato ou rs2 | `operand_selection.v:22-23` | ciclo 2: A = 0 (x0), B = imediato 1, 2, 3, 4 |
| 3 | Ciclo 2: 4 ADD → 1, 2, 3, 4; `ex_valid` 1111 | `arithmetic_logic_unit.v:101-103` | `alu_op` = 0, `alu_result` = `ex.result` = 1, 2, 3, 4 |
| 4 | Resultado de EX = PC+4 / imediato / ALU, por `wb_sel` | `execution_lane.v:69-73` | `_check_exec`: `ex.result` = seleção por `wb_sel` em todos os 19 ciclos |
| 5 | Ciclo 5: `add x7, x6, x4` = 6 + 4 = 10 | ALU ADD | L0: A 6, B 4, resultado 10 |
| 6 | `beq x0, x0` compara 0 com 0 → tomado | `branch_unit.v:35, 41` | L1: `rs1_value` = `rs2_value` = 0, `taken` = 1 |
| 7 | Alvo = PC + imediato = 0x1C + 8 = 0x24 | `branch_unit.v:32-33` | L1: imediato 8, `target` 0x24 |
| 8 | A lane do `beq` não escreve registrador | decoder: BRANCH → `reg_write` = 0 | `x_exec.reg_write[1]` = 0 |
| 9 | Previsão: não tomado (BTB sem entrada válida quando 0x1C foi buscado) → próximo previsto 0x20 | `branch_recovery.v:43-44` | `predicted_taken[1]` = 0; BTB toda inválida no ciclo 1 (`t1_frontend`) |
| 10 | Real: 0x24 ≠ 0x20 → `lane_mispredict` só em L1 | `branch_recovery.v:45-49` | `lane_mispredict` = [0, 1, 0, 0]; `mispredict_lane` = 1 |
| 11 | `kill_mask` = 1100 (L2, L3), e não 1110 nem 1000 | `branch_recovery.v:69-72` | `kill_mask` = [0, 0, 1, 1]; `kill_from(lane_mispredict)` igual |
| 12 | Grupo emitido no ciclo 5 (0x28, 0x2C) descartado | `central_processing_unit.v:216-218` | `issue_valid` 0011 no ciclo 5; `ex.valid` 0000 no ciclo 6 |
| 13 | Fila esvaziada e PC ← 0x24 | `branch_control.v:191-196` | ciclo 5: `pc_load` = 1, valor 0x24; ocupação 2, pop 2 → 0 no ciclo 6 |
| 14 | Lanes anuladas não seguem válidas | `central_processing_unit.v:252` | `ex_effective` = [1, 1, 0, 0]; `mem.valid` do ciclo 6 = [1, 1, 0, 0] |
| 15 | x8 nunca é escrito | write back usa `mem_valid` | `writes_to(8)` = []; x8 = 0 em todos os ciclos; Mem/WB do ciclo 6: `write_enable` só em L0 (x7 = 10) |
| 16 | Execute vazio nos ciclos 6 e 7 | ID/EX ← 0 (ciclo 5); emissão só no ciclo 7 | `ex.valid` = 0000 nos ciclos 6 e 7 |
| 17 | 0x24 chega a Execute no ciclo 8, lane 0 | — | `ex.pc[0]` = 0x24 no ciclo 8; `penalty(5)` = (vazios [6, 7], chegada 8) |
| 18 | Execução em ordem: a lane *i* em Execute é mais velha que a lane *i*+1 | emissão em prefixo (EP03) | PCs crescentes em `ex.pc` válidos de cada ciclo (teste `test_no_out_of_order`) |

## E. Dados e instrumentação

| Item | Decisão |
| --- | --- |
| Traço | `videos/data/t1_execute.json`: T1, 19 ciclos, gerado por `extract_trace.py --program t1_canonical --cycles 19 --check-tb --frontend --decode --execute`. `rtl_dirty: false`, RTL `2d61cd6`, Icarus Verilog 12.0 |
| Tracer | `videos/tools/trace_tb.v` ganhou a linha `E` (`+execute`): leitura **hierárquica** de `ex_*`, `operand_a/b` e `alu_result` das 4 lanes, `ex_lane_target`, `ex_effective`, `recovery.lane_mispredict/commit_mask/mispredict_lane/correct_pc/direction_error`, `mem_rd/mem_reg_write/mem_result` e `registers[0..15]`. Nada é forçado e o RTL não muda |
| Grupos novos | `x_exec`, `x_recovery`, `x_mem`, `x_regs` (campos em `videos/data/README.md`) |
| Compatibilidade | os grupos padrão e os `x_*` anteriores são idênticos aos de `t1_decode_issue.json`. Os três arquivos antigos, regenerados com o tracer novo, saem iguais byte a byte (`cmp`) |
| Conferências no carregamento | `ExecuteTrace._check_exec` em cada ciclo confere: ALU recalculada (14 operações) = `alu_result`; seleção por `wb_sel` = `ex.result`; `lane_mispredict` recalculado da previsão; `mispredict`; `kill_from(lane_mispredict)` = `kill_mask`; `effective` = `valid & ~kill`; lane vencedora e PC correto; `mem.valid(c+1)` = `effective(c)`; nenhuma escrita sem lane válida. Uma divergência gera `ValueError`, e o valor nunca é desenhado |

## F. Componentes

Todos em `videos/src/rainv/components/execute.py`, exceto onde indicado.

| Componente | Função |
| --- | --- |
| `alu_shape`, `mux_shape` | silhueta da ALU (chevron) e do mux (trapézio) |
| `ExecutionLaneDiagram` | anatomia da lane (cena 2): entradas, muxes A/B, ALU, mux de resultado, branch unit, construção em etapas e pulso de dados |
| `ExecuteLanes` | as 4 lanes compactas (L0 em cima): token, A, B, ALU com a operação, resultado; preencher, esmaecer, anular (M5) e esvaziar no tique |
| `BranchZoom` | a branch unit de uma lane: comparação e somador do alvo |
| `PredictionPanel` | Previsto (tracejado `SIG_BRANCH`) × Real (sólido `ST_EXEC`) e divergência (≠, ✕ `SIG_STALL`) |
| `KillMask` | `MaskColumn` do EP03 com bits `SIG_KILL` e **seta de escrita** por lane, que passa (efetiva) ou termina em barra (anulada) |
| `LifeCards` | os 4 cartões da instrução anulada |
| `CycleGrid` | Fetch / Decode/Issue / Execute × ciclos, com chaves de bolhas e de atraso |
| `MaskColumn`, `InstrToken`, `RegisterFile`, `VerilogPanel`, `ClockIndicator`, `CaptionBand`, `PipelineMiniMap` | reutilizados sem mudança de comportamento |

## G. Testes previstos (em `videos/tests/test_ep04.py`)

Os 12 pedidos pela tarefa: ordem das lanes; instruções em Execute; resultados das operações; resultado do
desvio; previsão; divergência; significado de 1100; ausência de escrita em x8; recuperação; ciclos vazios e
chegada; JSON igual a uma simulação nova; nenhuma execução fora de ordem.

Também: legendas literais do roteiro; limites de leitura; rótulos do roteiro; uma cena por método; nenhum
literal técnico na cena; geometria na área segura; painéis Verilog citam as linhas certas; traço adulterado
recusado; grupos comuns = `t1_decode_issue.json`; `check_tb`; manifesto (01–04 renderizáveis, 05–07 não).

## H. Pendências e ressalvas para a revisão humana

| # | Pendência | Bloqueia |
| --- | --- | --- |
| P-1 | Confirmar a redistribuição de durações (C-01) e o salto M8 2 → 5 (V-08) | G4 |
| P-2 | Confirmar a leitura da penalidade com as duas medidas, "3 ciclos depois" e "2 ciclos sem instrução" (C-02) | G4 |
| P-3 | Confirmar que a cena 4 é estrutural, sem valores do T1 (C-03) | G4 |
| P-4 | Confirmar que os operandos 6 e 4 do `add x7` não são explicados aqui, porque o encaminhamento é do EP05 (C-08) | G4 |
| P-5 | Escuta humana da narração do EP04 | G4 |
| P-6 | Licença da trilha (a mesma do EP01–EP03) | publicação |
| P-7 | Commit das alterações (a tarefa proíbe commits) | proveniência |

Nenhuma pendência bloqueia a implementação.

## I. Autorização de implementação

O G3 está aprovado, e a implementação do EP04 está autorizada seguindo
[04-execute-visual.md](videos/episodes/04-execute-visual.md). O vídeo resultante vai para o G4 com o estado
**"G4 — PENDENTE DE REVISÃO HUMANA"**.
