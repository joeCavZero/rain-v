# Revisão G3 do EP05 — Hazards e Forwarding

> Data: 2026-12-05 · RTL: `src/` idêntico ao commit `2d61cd6` (`git status -- src tests scripts` vazio) ·
> Escopo: roteiro [05-hazards-forwarding.md](videos/episodes/05-hazards-forwarding.md) e a nova especificação
> visual [05-hazards-forwarding-visual.md](videos/episodes/05-hazards-forwarding-visual.md). Mesmo procedimento
> dos G3 do [EP01](AUDIT_G3_EP01.md) ao [EP04](AUDIT_G3_EP04.md). Nenhum commit.

## A. Resultado

### **G3 APROVADO** — EP05 "Hazards e Forwarding"

Esta é a aprovação **documental** do roteiro e da especificação visual, feita pelo agente antes da
implementação, com a evidência abaixo. Ela não aprova vídeo nenhum: o vídeo passa pelo G4, que é humano. As
decisões que pedem confirmação humana estão em §H; nenhuma bloqueia a implementação.

A aprovação não se apoia na existência do storyboard. O roteiro original tinha 2 cenas que o traço não
sustentava (uma ilustrativa, outra com número de outra fonte), uma cena que misturava dois ciclos e três
mensagens, e 4 referências ao RTL ou textos que precisavam de ajuste (C-01 a C-12). Todos foram resolvidos
no roteiro e na especificação antes de qualquer código de cena.

| # | Critério G3 | Situação | Evidência |
| --- | --- | --- | --- |
| 1 | Todas as cenas visualmente especificadas | ✅ | [05-hazards-forwarding-visual.md](videos/episodes/05-hazards-forwarding-visual.md): regiões, geometria, estilos e linha do tempo absoluta das 9 cenas |
| 2 | Textos revisados | ✅ | §C: 15 legendas medidas (palavras, largura, tempo visível); nenhuma passa dos limites |
| 3 | Duração total 90 s | ✅ | 4 + 10 + 14 + 12 + 14 + 14 + 9 + 8 + 5 = 90 s (redistribuição em C-04) |
| 4 | Transições coerentes | ✅ | [visual §2](videos/episodes/05-hazards-forwarding-visual.md#2-continuidade); uma troca de programa declarada (T1 → T2, cena 4) e um salto M8 (7 → 9, cena 7) |
| 5 | Implementável em Manim | ✅ | primitivas do Manim CE 0.22.1 já usadas na série e os componentes de §F |
| 6 | Identidade visual da série | ✅ | mesma paleta, Inter / JetBrains Mono, abertura, mini-mapa, relógio, tokens, painéis, M1–M10, lane 0 em cima, máscaras em coluna do EP03 |
| 7 | Sem dados inventados | ✅ | todo valor vem de `t1_forwarding.json` e `t2_forwarding.json`, traços **observados** novos (§E); nenhuma cena ilustrativa; a classe de cada valor está em [visual §0.4](videos/episodes/05-hazards-forwarding-visual.md#04-origem-de-cada-valor) |
| 8 | Exemplos fiéis ao RTL e ao traço | ✅ | §D: 20 afirmações conferidas |
| 9 | Sem pendência visual bloqueante | ✅ | §H |
| 10 | O implementador não precisa tomar decisões visuais fundamentais | ✅ | grade RAW, caminho de dados com 8 fontes numeradas, mux por operando, prioridade, stall com as 5 distinções e origem de cada valor estão definidos |

### Conflitos registrados

Hierarquia: visual-style > roteiro > guia > novas decisões. O RTL prevalece sobre qualquer texto.

| # | Conflito | Resolução |
| --- | --- | --- |
| C-01 | A cena 4 era **ilustrativa** ("fontes 2 e 6 com x5", sem ciclo). A tarefa pede dados reais e prioridade demonstrada. | O traço T2 tem o caso real no ciclo 5: `lw x5` (fonte 3, Execute L0) e `addi x5, x0, 7` (fonte 4, Mem/WB L3), as duas com rd = x5; `superseded` = fonte 4. A cena 4 passa a ser traço T2 c5 e mostra ainda o ponto que a tarefa pede: a fonte 4 está numa **lane maior** (L3) e mesmo assim é **mais antiga** (lane ≠ idade). |
| C-02 | A cena 5 original (20 s) juntava ciclo 5, ciclo 6, a regra da escrita superada e o resultado em três legendas. O "7 versus 0x55" ficava no ciclo 5, quando o 7 ainda nem está no banco. | Dividida em cena 5 (stall, c5 → 6) e cena 6 (o 7 contra o 0x55, c6 → 7). A superação fica na cena 4. No ciclo 6 o traço mostra o caso exato que a tarefa pede: o banco **já tem** x5 = 7 (escrito na borda do fim do ciclo 5), e o forwarding entrega 0x55 da fonte 7. |
| C-03 | A cena 6 original ("raw_chain: 131 instruções em 132 ciclos") usava um número do `scripts/test_cpu.sh` que o tracer do vídeo não reproduz, e um diagrama "sem forwarding" ilustrativo (o RTL não tem configuração sem forwarding). | Cena retirada. No lugar, a cena 7 (T2 c9) mostra o que a tarefa pede distinguir: prefixo emitível (L0–L1), lane bloqueada (L2) e fila preservada (L3), com `issue_valid` = 0011. |
| C-04 | Com a cena 7 nova, a soma passava de 90 s. | Cena 2: 12 → 10 s (colunas 2–4; o ciclo 5 não acrescenta nada). Cena 3: 18 → 14 s. Cena 5: 20 → 14 s (+ 14 s da cena 6). Resumo 7 → 8 s. Total 90 s. |
| C-05 | O roteiro previa "seta vermelha que aponta para trás no tempo" na cena 2. | A grade mostra o anel em `add x6` no ciclo 3 e uma **lacuna** horizontal até a estrela do fim do ciclo 4: a distância entre "precisa" e "chega", sem sugerir viagem no tempo. |
| C-06 | Painel `forwarding_unit.v:35-39` (5 linhas) não cabia em R-MID com os dois muxes. | Linhas 35–37 (a condição e a atribuição), destaque da 37. |
| C-07 | A cena 5 citava `central_processing_unit.v:144` (`source_has_data`) e `forwarding_unit.v:51` juntos. | Cena 5: `central_processing_unit.v:162-163` (`pending_source` e `forward_source = pending & has_data`), que mostra por que a fonte 3 é pendente mas não encaminha. A linha 144 é citada no texto do roteiro. Cena 6: `forwarding_unit.v:37-38` (a atribuição `rs1_values ← source_data`); a 51 fica no texto. |
| C-08 | A linha 2 do resumo dizia "produtor no mesmo grupo · 1 ciclo". Com um **load** no mesmo grupo, o custo é 2 (1 do grupo + 1 de load-use). | "produtor de ALU no mesmo grupo". O `_derive` da cena confere que o caso de T1 é ALU e custa 1. |
| C-09 | Os textos da cena 5 tinham 13 palavras ("…o endereço. O dado ainda não existe.") e uma frase que não vale mais com a divisão. | 05a "Em Execute, o load só tem o endereço: o dado não existe." (12); 05b "Stall de 1 ciclo: a janela espera; Execute e Mem/WB seguem." (diz que a CPU **não** para inteira). 06a/06b/06c novos, com os valores do traço. |
| C-10 | `source_has_data` de Execute vem de `ex_mem_read`, que fica registrado **mesmo em lanes inválidas** (o registrador ID/EX não zera o campo). Ler esse sinal direto daria "sem dado" em lanes vazias. | O carregamento deriva `has_data` do `x_exec.instruction` da lane válida, e confere contra `x_forward.has_data` onde a fonte escreve. |
| C-11 | O roteiro era "Sem narração". A série passou a ter narração (voz R, escolhida em 2026-12-05). | Narração com a voz R e as mesmas configurações; "forwarding" entra no léxico como candidato (§H P-5). A narração diz "leitura da memória" e "espera" em vez de "load" e "stall". As legendas ficam como no G1/G2. |
| C-12 | O tracer não exportava fontes, prioridade, banco nem RAM. | Linha `F` nova (`+forward`) em `trace_tb.v`, só leitura hierárquica (§E). |

Nenhum problema técnico reabre o G1/G2.

## B. Revisão cena por cena

| ID | Cena | Aspecto | Problema | Decisão |
| --- | --- | --- | --- | --- |
| V-01 | 1 | continuidade | Mini-mapa solto sobre a abertura (defeito corrigido no EP04). | O mini-mapa entra em 3,7 s, junto com a saída do logotipo. |
| V-02 | 2 | fidelidade | "espera · mesmo grupo" precisava de prova. | Célula do ciclo 2 de `add x6` vem de `raw_group` (T1); `_grid_cell` recusa uma espera sem dependência. |
| V-03 | 2 | fidelidade | A estrela "x5 no banco" no fim do ciclo 4. | Vem da 1ª mudança de x5 em `x_regfile` (ciclo 4 → 5). |
| V-04 | 3 | fidelidade | As setas tinham de terminar em **Decode/Issue**, não em Execute. | Os muxes ficam sob a janela, à esquerda; a saída aponta para o operando da lane que vai ser emitida. Execute recebe operandos prontos (ID/EX). |
| V-05 | 3 | clareza | "mesmo ciclo" e as duas origens. | Fonte 3 (Execute L0) acende e desenha a seta para rs1; 2,6 s depois, fonte 5 (Mem/WB L2) para rs2. "mesmo ciclo" entre as duas saídas. O banco (0 e 0) aparece **riscado**, não apagado. |
| V-06 | 3–7 | clareza | Numerar as fontes sem confundir lane com idade. | Número da fonte em círculo ao lado de cada resultado: Execute 3, 2, 1, 0 (L0 a L3), Mem/WB 7, 6, 5, 4. Legenda "0 = escrita mais jovem → 7 = mais antiga" na cena 4, com varredura 0 → 7 na ordem do laço. |
| V-07 | 4 | fidelidade | Mostrar a prioridade sem simular um resultado errado. | Fontes 3 e 4 acesas; a 4 ganha ✕, o 7 fica riscado e esmaecido e o rótulo "superada". O cenário "7 + 7 = 14" **não** aparece. |
| V-08 | 4 | continuidade | Troca de programa T1 → T2. | Selo "programa T1" → "programa hazards (T2)" e salto M8 do relógio (3 → 5); o conteúdo de T1 sai antes. |
| V-09 | 5 | fidelidade | O load em Execute tem resultado (o endereço). | O resultado mostra 0x100 com "endereço" e "dado: ?" abaixo. Nenhuma seta sai dele. |
| V-10 | 5 | fidelidade | A tarefa pede distinguir bloqueada, prefixo, fila, bolha e encaminhado; não mostrar a CPU parada. | Cadeado só no token bloqueado; lanes de trás esmaecidas (fila preservada); `issue_valid` 0000 (prefixo vazio, a bloqueada é L0); no tique o `lw` **avança** a Mem/WB, a escrita antiga **vai** ao banco, a bolha entra em Execute e a janela fica ("mesma janela"). Legenda 05b: "Execute e Mem/WB seguem". |
| V-11 | 5 → 6 | fidelidade (M6) | O banco não pode mudar antes da escrita real. | x5 ← 7 só no tique 5 → 6; x5 ← 0x55 só no tique 6 → 7. A cena confere `regfile(c+1) = regfile(c) + escritas de Mem/WB(c)`. |
| V-12 | 6 | clareza | O 7 tinha de ficar visível. | Entradas "banco" dos dois muxes com 7 e "valor antigo" sob o x5 do banco; depois das setas, os 7 ficam riscados e esmaecidos, e as saídas mostram 0x55. |
| V-13 | 6 | fidelidade | Emissão depois da resolução. | O cadeado sai e `issue_valid` = 0001 (observado no ciclo 6) só depois das setas. No tique, `add x6` chega a Execute com 0xAA (`ex.result` observado). |
| V-14 | 7 | clareza | O prefixo emitível precisa de caso real com prefixo não vazio. | T2 c9: `nop`, `nop` saem (0011), `add x9, x8, x8` bloqueada pelo `lw x8` (fonte 2, Execute L1, aceso em `SIG_STALL`), `sw x9` espera atrás ("espera (em ordem)"). A fonte 6 (`addi x8`) aparece superada (✕), o segundo caso real de prioridade. |
| V-15 | 2–7 | legibilidade | Ligaduras nos painéis. | `VerilogPanel(ligatures=False)` em todos os painéis. |
| V-16 | 9 | ritmo | O resumo e o "Próximo" dividem 5 s. | Escalonados como no EP04: 4,3 s e 3,2 s na tela. |

## C. Revisão dos textos

Limites: 12 palavras por linha, largura ≤ 11 u (R-CAP), tempo visível ≥ máx(2,0 s; palavras / 3).
Larguras medidas com as fontes instaladas (Inter 36; a 09a em `scene_title`, fora de R-CAP, ≤ 13,2 u da área
segura). O tempo visível é o planejado na [especificação](videos/episodes/05-hazards-forwarding-visual.md#1-linha-do-tempo-absoluta),
e `test_ep05.py` o confere.

| Legenda | Texto | Palavras | Largura (u) | Visível planejado (s) | Mínimo (s) |
| --- | --- | --- | --- | --- | --- |
| 01b | EP 05 · Hazards e Forwarding | 5 | 3,69 | 3,4 | 2,0 |
| 02a | add x6 precisa de x5 no ciclo 3. | 8 | 3,98 | 5,6 | 2,7 |
| 02b | O banco só recebe x5 no fim do ciclo 4. | 10 | 4,99 | 3,4 | 3,3 |
| 03a | Forwarding: o valor é desviado direto de onde ele já existe. | 11 | 7,38 | 11,8 | 3,7 |
| 03b | x5 = 3 vem de Execute · x3 = 3 vem de Memory/Writeback | 11 | 7,38 | 7,0 | 3,7 |
| 04a | 8 escritas em voo: 4 em Execute, 4 em Memory/Writeback. | 11 | 7,41 | 11,4 | 3,7 |
| 04b | Duas escritas no mesmo registrador? Vale a mais jovem. | 9 | 7,06 | 6,6 | 3,0 |
| 05a | Em Execute, o load só tem o endereço: o dado não existe. | 12 | 7,24 | 8,8 | 4,0 |
| 05b | Stall de 1 ciclo: a janela espera; Execute e Mem/WB seguem. | 12 | 7,60 | 4,2 | 4,0 |
| 06a | No ciclo 6, o banco ainda tem x5 = 7: valor antigo. | 11 | 6,26 | 9,4 | 3,7 |
| 06b | O forwarding entrega 0x55, de Memory/Writeback; o 7 não é usado. | 12 | 8,54 | 6,8 | 4,0 |
| 06c | x6 = 0x55 + 0x55 = 0xAA | 4 | 3,24 | 3,0 | 2,0 |
| 07a | Ciclo 9: o prefixo pronto sai; o resto espera, em ordem. | 11 | 6,90 | 7,0 | 3,7 |
| 09a | Forwarding sempre que possível · stall só quando o dado não existe | 11 | 11,54 | 4,3 | 3,7 |
| 09b | Próximo: Memory e Writeback | 4 | 3,77 | 3,2 | 2,0 |

Os números das legendas (ciclos 3, 4, 6, 9; x5, x3, x6; 3; 7; 0x55; 0xAA) são conferidos contra o traço por
`_check_captions` na própria cena e por `test_ep05.py`.

Rótulos acrescentados ao roteiro na revisão: "espera · mesmo grupo", "x5 no banco", "precisa de x5",
"mesmo ciclo", "programa T1", "programa hazards (T2)", "0 = escrita mais jovem → 7 = mais antiga",
"superada", "q < p: q é mais jovem que p", "endereço", "dado: ?", "bolha", "mesma janela", "valor antigo",
"espera (em ordem)".

## D. Fidelidade técnica (roteiro × RTL × traço)

| # | Afirmação | RTL | Traço |
| --- | --- | --- | --- |
| 1 | `add x5` e `add x6` chegam no mesmo grupo; `add x6` espera | `dependency_checker` → `raw_group`; `issue_unit.v:24-30` | T1 c2: `raw_group` marca L1, `issue_valid` 0001 |
| 2 | `add x6` é emitido no ciclo 3 | prefixo do `issue_unit` | T1 c3: `add x6` em L0 com `issue_valid` bit 0 |
| 3 | O banco escreve na borda e não faz bypass | `register_bank.v:36-45` | T1: x5 = 0 até c4, = 3 a partir de c5 |
| 4 | 8 fontes: 0–3 Execute L3→L0, 4–7 Mem/WB L3→L0 | `central_processing_unit.v:139-150` (`LANE = 3 − g`) | `_derived_sources` recalcula as 8 e confere com `x_forward` em todo ciclo |
| 5 | x5 = 3 vem da fonte 3 (Execute L0) | `forwarding_unit.v:35-38` | T1 c3: `hit_rs1[0]`, `rs1_value` = 3, `bank_rs1` = 0 |
| 6 | x3 = 3 vem da fonte 5 (Mem/WB L2), no mesmo ciclo | idem, rs2 | T1 c3: `hit_rs2[0]`, `rs2_value` = 3, `bank_rs2` = 0 |
| 7 | O mux fica em Decode/Issue; Execute recebe operandos prontos | `central_processing_unit.v:220-224` (ID/EX: `ex_valid <= issue_valid`, `ex_rs1_value <= rs1_values`) | `x_exec.rs*_value(c+1)` = `rs*_value(c)` da lane emitida (conferido) |
| 8 | Laço da prioridade p = 0 → 7, a 1ª fonte vence | `forwarding_unit.v:32-45` (`!hit`) | o mux recalculado = `rs*_value` observado em todos os ciclos de T1 e T2 |
| 9 | A escrita mais jovem supera as antigas do mesmo rd | `central_processing_unit.v:155-160` | T2 c5: fontes 3 e 4 com rd = x5; `superseded` = fonte 4. Também T2 c9, T1 c13–14 |
| 10 | Lane maior ≠ mais jovem | `LANE = 3 − g` | T2 c5: Mem/WB **L3** (fonte 4) é mais antiga que Execute **L0** (fonte 3) |
| 11 | Load em Execute não tem dado | `central_processing_unit.v:144` | T2 c5: `has_data[3]` = 0; resultado 0x100 = endereço |
| 12 | Pendente sem dado → operando não resolvido | `central_processing_unit.v:162-163`; `forwarding_unit.v:51` | T2 c5: `pending_rs1/rs2` = L0, `hit` = 0, `forward_source` = 0 |
| 13 | Stall: nada emitido; a janela fica | `issue_unit.v:21, 39`; `front_end.v:123` (`pop_count` = 0) | T2 c5: `issue_valid` 0000, `stall` = 1; c6: mesma janela |
| 14 | Execute e Mem/WB seguem no stall | ID/EX ← vazio; EX/MEM avança | T2 c6: Execute vazio (bolha), `lw x5` em Mem/WB L0, x5 = 7 no banco |
| 15 | No ciclo 6 o banco tem 7 e o forwarding entrega 0x55 | `forwarding_unit.v:37` | T2 c6: `bank_rs1/rs2` = 7, fonte 7 com 0x55, `hit` L0, `rs*_value` = 0x55 |
| 16 | 0x55 é o dado da RAM em 0x100 | memória de dados | T2: `x_dmem.words[0]` = 0x55 |
| 17 | x6 = 0x55 + 0x55 = 0xAA; banco x5 = 0x55 só no ciclo 7 | ALU ADD; `register_bank.v` | T2 c7: `ex.result[0]` = 0xAA; `x_regfile[5]` = 0x55 a partir de c7 |
| 18 | x0 nunca é fonte | `central_processing_unit.v:141-142` (rd ≠ 0); `forwarding_unit.v:33` | `addi x0, x0, 5` e `lui x0` nunca escrevem fonte; x0 = 0 em todos os ciclos |
| 19 | Prefixo: as lanes antes da bloqueada saem; as de trás esperam | `issue_unit.v:24-30` | T2 c9: `issue_valid` 0011, bloqueada L2 (`lw x8`, fonte 2) |
| 20 | Cada load em Execute custa 1 ciclo | — | T2: esperas em 0x20 (c5), 0x48 (c9), 0x74/0x7C/0x80; cada load em Execute = 1 ciclo (`load_uses`) |

## E. Dados e instrumentação

| Item | Decisão |
| --- | --- |
| Traço T1 | `videos/data/t1_forwarding.json`: T1, 19 ciclos, `extract_trace.py --program t1_canonical --cycles 19 --check-tb --frontend --decode --execute --forward`. Os grupos comuns são idênticos aos de `t1_execute.json` |
| Traço T2 | `videos/data/t2_forwarding.json`: `inputs/cpu/hazards.hex`, 40 ciclos, `--program t2_hazards --hex inputs/cpu/hazards.hex --cycles 40 --check-program --frontend --decode --execute --forward`. Separado e identificado (o load-use não existe em T1) |
| Tracer | `trace_tb.v` ganhou a linha `F` (`+forward`): `source_write/has_data/rd/data`, `superseded`, `pending_source`, `pending_rs1/rs2`, `hit_rs1/rs2`, `bank_read`, `rs1_values/rs2_values`, os 32 registradores e 8 palavras da RAM a partir de 0x100. Só leitura hierárquica; o RTL não muda |
| `--check-program` | confere a sequência de PCs aposentados contra `hazards.trace.hex`, que só halts aposentam depois, e o banco final e a RAM contra `hazards.state.hex` |
| Compatibilidade | os JSONs anteriores, regenerados com o tracer novo, saem iguais byte a byte |
| Conferências no carregamento | `ForwardingTrace._check_forward` em cada ciclo: fontes recalculadas; nenhuma fonte para x0; `forward_source`; x0 = 0; banco lido = `x_regfile`; pendências; mux de prioridade (hit e valor); `resolved`; banco do ciclo seguinte = banco + escritas; ID/EX do ciclo seguinte = saída do mux |

## F. Componentes

Todos em `videos/src/rainv/components/forwarding.py`.

| Componente | Função |
| --- | --- |
| `HazardGrid` | instrução × ciclo (cena 2), células com nota, pontos de borda |
| `ForwardingDatapath` | janela, Execute, Mem/WB, banco; tokens, resultados em voo e números das fontes; acender e apagar fontes |
| `OperandMux` | mux por operando: entrada do banco e entrada encaminhada; escolher, rejeitar o banco (esmaecido e riscado), pulso de saída |
| `forward_path` | seta ortogonal da fonte até a entrada encaminhada do mux |
| `strike`, `fmt` | risco horizontal de valor descartado; formato dos valores (decimal < 16, senão `0x..`) |
| `MaskColumn`, `InstrToken`, `RegisterFile`, `VerilogPanel`, `ClockIndicator`, `CaptionBand`, `PipelineMiniMap`, `lock_icon`, `cross_icon` | reutilizados sem mudança de comportamento |

## G. Testes previstos (em `videos/tests/test_ep05.py`)

Os 12 pedidos pela tarefa: identificação de RAW; seleção do produtor; prioridade da escrita mais jovem; 7
descartado; 0x55 encaminhado; ciclo 6; resultado do consumidor; nada encaminhado de instrução inválida; x0;
stall de load-use de 1 ciclo; emissão em ordem; JSON igual a uma simulação nova.

Também: legendas literais do roteiro; limites de leitura; rótulos do roteiro; uma cena por método; nenhum
literal técnico na cena; geometria na área segura; painéis Verilog citam as linhas certas; traço adulterado
recusado; `check_program`; grupos comuns = `t1_execute.json`; narração sem nomes de sinal; manifesto (01–05
renderizáveis, 06–07 não).

## H. Pendências e ressalvas para a revisão humana

| # | Pendência | Bloqueia |
| --- | --- | --- |
| P-1 | Confirmar a troca das cenas (C-01 a C-04): cena 4 com traço real, divisão da cena 5, retirada da cena `raw_chain`, nova cena 7 | G4 |
| P-2 | Confirmar o uso de um segundo programa (`hazards`, T2) identificado na tela | G4 |
| P-3 | Confirmar "produtor de ALU no mesmo grupo" no resumo (C-08) | G4 |
| P-4 | Escuta humana da narração do EP05 | G4 |
| P-5 | Pronúncia de "forwarding" (léxico candidato "fórwerdin") | G4 |
| P-6 | Licença da trilha (a mesma do EP01–EP04) | publicação |
| P-7 | Commit das alterações (a tarefa proíbe commits) | proveniência |

Nenhuma pendência bloqueia a implementação.

## I. Autorização de implementação

O G3 está aprovado, e a implementação do EP05 está autorizada seguindo
[05-hazards-forwarding-visual.md](videos/episodes/05-hazards-forwarding-visual.md). O vídeo resultante vai
para o G4 com o estado **"G4 — PENDENTE DE REVISÃO HUMANA"**.
