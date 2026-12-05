# Revisão G3 do EP03 — Decode e Issue: quem pode ir agora?

> Data: 2026-12-05 · RTL: `src/` idêntico ao commit `2d61cd6` (`git status -- src tests scripts` vazio) ·
> Escopo: roteiro [03-decode-issue.md](videos/episodes/03-decode-issue.md) e a nova especificação visual
> [03-decode-issue-visual.md](videos/episodes/03-decode-issue-visual.md). Mesmo procedimento dos G3 do
> [EP01](AUDIT_G3_EP01.md) e do [EP02](AUDIT_G3_EP02.md). Nenhum commit.

## A. Resultado

### **G3 APROVADO** — EP03 "Decode e Issue: quem pode ir agora?"

Esta é a aprovação **documental** do roteiro e da especificação visual, feita pelo agente com a evidência
abaixo, antes da implementação. Não aprova vídeo nenhum: o vídeo passa pelo G4, que é humano. As decisões
que pedem confirmação humana estão marcadas em §H (nenhuma bloqueia a implementação).

| # | Critério G3 | Situação | Evidência |
| --- | --- | --- | --- |
| 1 | Todas as cenas visualmente especificadas | ✅ | [03-decode-issue-visual.md](videos/episodes/03-decode-issue-visual.md): regiões, geometria, estilos, linha do tempo absoluta das 8 cenas |
| 2 | Textos revisados | ✅ | §C: 16 legendas medidas (palavras, largura, tempo visível); 2 encurtadas |
| 3 | Duração total 90 s | ✅ | 4 + 12 + 12 + 12 + 18 + 16 + 11 + 5 = 90 s; nenhuma cena mudou de duração |
| 4 | Transições coerentes | ✅ | [visual §2](videos/episodes/03-decode-issue-visual.md#2-continuidade); o único salto de ciclo é o M8 da cena 4 (V-07) |
| 5 | Implementável em Manim | ✅ | primitivas do Manim CE 0.22.1 já usadas na série, e os componentes de §F |
| 6 | Identidade visual da série | ✅ | mesma paleta, Inter / JetBrains Mono, logotipo e abertura, mini-mapa, relógio, tokens, painéis, M1–M10, lane 0 em cima |
| 7 | Sem dados inventados | ✅ | todo valor vem de `videos/data/t1_decode_issue.json`, traço **observado** novo (§E); classe de cada valor em [visual §0.4](videos/episodes/03-decode-issue-visual.md#04-origem-de-cada-valor-observado--derivado--ilustrativo) |
| 8 | Exemplos fiéis ao RTL e ao traço | ✅ | §D: 15 afirmações conferidas |
| 9 | Sem pendência visual bloqueante | ✅ | §H |
| 10 | Implementador não precisa tomar decisões visuais fundamentais | ✅ | as quatro máscaras, a ordem dos bits, a geometria por lane e a origem de cada valor estão definidas |

### Conflitos registrados

Hierarquia: visual-style > roteiro > guia > novas decisões; o RTL prevalece sobre qualquer texto.

| # | Conflito | Resolução |
| --- | --- | --- |
| C-01 | A missão pede "verificação de recursos" antes da emissão. | **O `issue_unit` não arbitra recurso nenhum.** As únicas condições são `group_valid`, `pending_block` (operando ainda não disponível, `rs*_resolved`, assunto do EP05) e `raw_group` (`issue_unit.v:24-30`). O banco tem 8 portas de leitura (`register_bank.v:23-31`) e há 4 ALUs, uma por lane: não há disputa estrutural. A cena 3 mostra as 8 leituras simultâneas ("8 portas de leitura: rs1 e rs2 das 4 lanes juntas") e a cena 6 cita `pending_block` com remissão ao EP05. Nada é inventado para preencher o item "recursos". |
| C-02 | A missão fala em "candidatas individualmente elegíveis", mas o RTL não tem esse sinal isolado. | Coluna "prontas" **derivada**: `valid & ~pending_block & (~raw_group | illegal)`, os mesmos termos de cada `consumed[i]` sem a cadeia. O prefixo dela é conferido contra `issue.consumed` observado (ciclo a ciclo, no carregamento do traço e nos testes). |
| C-03 | O roteiro desenhava as máscaras em linha ("0110"), o que inverte a leitura vertical das lanes (lane 0 em cima). | Máscaras **em coluna**, um bit na altura de cada lane, e a palavra do RTL (lane 3 à esquerda) no rodapé, com "L3…L0" na primeira aparição. Na cena 7 (vista da fila, sem lanes) ficam as `BitMask` horizontais do EP02. |
| C-04 | O `dependency_checker` faz 6 comparações por campo (`rs1`/`rs2` × produtora). Mostrar 12 seria ilegível. | `CompareMatrix` com as 6 células `j < l` (uma por par de lanes), "=" se **algum** operando bate; o painel `dependency_checker.v:25-26` mostra os dois laços. |
| C-05 | Roteiro (cena 7): "caixa lateral: se nada sai, `stall_request = 1`". No T1, `stall` nunca é 1 (o primeiro stall de emissão é no T2, ciclo 5). | A regra é mostrada como regra do RTL (painel `issue_unit.v:39`, legenda 07b no condicional), sem afirmar que acontece no T1. Teste `test_stall_rule`. |
| C-06 | A janela do ciclo 4 (18 1C 20 24) sai inteira, mas 0x20 e 0x24 são mortas no ciclo 5 (mispredict do `beq`). Mostrar "4 emitidas" sem nota sugeriria que todas se aposentam. | Nota "0x20 e 0x24 são descartadas no ciclo 5: o beq desvia (EP 04)", com os PCs do `kill_mask` observado. |

Nenhum problema técnico reabre o G1/G2.

## B. Revisão cena por cena

| ID | Cena | Aspecto | Problema | Decisão |
| --- | --- | --- | --- | --- |
| V-01 | 1 | ritmo | Subtítulo de 9 palavras. | Mesma sequência do EP02: título em 0,3 s, saída em 3,7 s → 3,4 s visível (mínimo 3,0). |
| V-02 | 2 | fidelidade | "A janela" podia ser lida como "o grupo buscado". | Fila do ciclo 2 (EP02) com o contorno nas 4 células a partir de `head`; as 4 entradas viram os 4 tokens (L0 = `head`, em cima). A cena recusa renderizar se a janela desenhada ≠ `window.pc`. |
| V-03 | 2 | clareza | Campos binários sem âncora no RTL. | `BinaryFields` da palavra de L0 (`0x002082b3`) com nomes e significados, e painel `instruction_decoder.v:21-23` (3 `assign`). |
| V-04 | 3 | fidelidade | O roteiro pede "valores lidos"; os valores de x1…x7 no ciclo 2 ainda não existem no banco (as `addi` do ciclo 1 estão em Execute). | A cena mostra **endereços** (8 chips rs1/rs2) e pulsos de volta, sem números. Os operandos chegam por encaminhamento, assunto do EP05. |
| V-05 | 3 | clareza | O painel completo de `register_bank.v:23-31` passava da largura útil. | Recorte nas linhas 26–28 (laço, `selected_read`, `if != 0`), com destaque 26 e depois 28 (x0). |
| V-06 | 4 | composição | Tabela, matriz, 2 máscaras e Execute na mesma vista. | Geometria por lane (`layout.lane_y`), colunas fixas (§0.2 do visual). Execute à direita na mesma altura: o tique leva cada token reto para a sua lane. |
| V-07 | 3→4 | continuidade | As cenas 2–3 estão no ciclo 2 e a cena 4 mostra o ciclo 1. | Salto M8 **para trás** no relógio ("ciclo 1"), sem tique (o ciclo 1 é o contraste). A cena 4 termina com o tique 1 → 2, e a cena 5 começa no ciclo 2 sem salto. ⚠ confirmar na revisão humana. |
| V-08 | 5 | clareza | "Setas rd → rs" atravessavam as células vizinhas. | Seta da base da célula `rd` do produtor ao topo da célula `rs1` do consumidor (lane seguinte), curva suave, em `SIG_STALL`. |
| V-09 | 5 | fidelidade | O `beq x0, x0` tem campo rd = 8 na codificação, mas não escreve registrador. | Na tabela, rd = "—" (`reg_write` = 0). Destaque da linha do `beq` em 50,0 s: nenhum "=". |
| V-10 | 6 | fidelidade | A missão exige distinguir 4 máscaras. | "prontas" (1001), `raw_group` (0110), cadeia/prefixo (trava em L1), `issue_valid` (0001), lado a lado e na altura das lanes (visual §0.5). |
| V-11 | 6 | clareza | "pronto, mas espera" no masculino, mas o sujeito na tela é "a lane"/"a instrução". | Rótulo "pronta, mas espera" (a legenda 06b mantém "O beq está pronto"). |
| V-12 | 6 | fidelidade | O texto "pending_block" podia sugerir um bloqueio que não existe no ciclo 2. | Rótulo auxiliar "pending_block: operando ainda não disponível (EP 05)", e a cena recusa renderizar se `pending_block` ≠ 0000. |
| V-13 | 6 | continuidade | O roteiro terminava a cena 6 sem mostrar o efeito da decisão. | Tique 2 → 3: só L0 vai para Execute; add x6, add x7 e `beq` sobem uma lane **na mesma ordem** (M2), `addi x8` entra em L3; campos do ciclo 3. Conferido contra `ex.pc` do ciclo 3. |
| V-14 | 7 | fidelidade | "A janela avança `issue_count`" precisava de prova na fila. | `QueueBuffer.tick` do ciclo 3 → 4 com pop = `issue_count` = 1 e push = 0 (Fetch parado, 1 vaga). |
| V-15 | 7 | clareza | "Largura máxima × emissão efetiva" não tinha forma visual. | Quadro "emitidas por ciclo" 4 · 1 · 1 · 4 com "máximo 4". |
| V-16 | 2, 3, 5, 6, 7 | legibilidade | A JetBrains Mono troca `!=`, `==` e `<=` por ligaduras (≠, ═, ≤): o código não ficaria como no arquivo. | `VerilogPanel(ligatures=False)` (opcional; EP01/EP02 sem mudança). ⚠ EP01/EP02 têm as ligaduras nos painéis renderizados; não foram rerenderizados. |
| V-17 | 8 | ritmo | Resumo + "Próximo" em 5 s. | Escalonados: 4,3 s e 3,2 s visíveis. |

## C. Revisão dos textos

Limite: 12 palavras por linha, largura ≤ 11 u (R-CAP), tempo visível ≥ máx(2,0 s; palavras / 3).
Medidas com as fontes instaladas (Inter 36; 08a em `scene_title`).

| Legenda | Texto | Palavras | Largura (u) | Visível (s) | Mínimo (s) |
| --- | --- | --- | --- | --- | --- |
| 01b | EP 03 · Decode e Issue: quem pode ir agora? | 9 | 5,63 | 3,4 | 3,0 |
| 02a | A janela: as 4 instruções mais antigas da fila. | 9 | 5,62 | 10,8 | 3,0 |
| 02b | 4 decoders extraem registradores, imediato e sinais de controle. | 9 | 8,08 | 5,3 | 3,0 |
| 03a | 8 portas de leitura: rs1 e rs2 das 4 lanes juntas. | 11 | 5,90 | 10,5 | 3,7 |
| 03b | x0 sempre vale 0. | 4 | 2,21 | 4,8 | 2,0 |
| 04a | Ciclo 1: nenhuma lê o que outra escreve. | 8 | 5,06 | 6,0 | 2,7 |
| 04b | As 4 são emitidas juntas: issue_valid = 1111 | 7 | 5,30 | 3,0 | 2,3 |
| 05a | add x6 lê x5, que add x5 ainda vai calcular. | 10 | 5,39 | 16,6 | 3,3 |
| 05b | Dependência RAW dentro do grupo: raw_group = 0110 | 7 | 6,78 | 10,1 | 2,3 |
| 06a | A primeira lane bloqueada segura todas as seguintes. | 8 | 6,73 | 6,6 | 2,7 |
| 06b | O beq está pronto, mas espera: sem ultrapassagens. | 8 | 6,61 | 9,0 | 2,7 |
| 06c | issue_valid = 0001 · issue_count = 1 | 4 | 4,41 | 6,0 | 2,0 |
| 07a | A janela avança issue_count posições por ciclo. | 7 | 5,98 | 9,8 | 2,3 |
| 07b | Se nenhuma lane sai, a janela fica parada: stall. | 9 | 5,92 | 4,0 | 3,0 |
| 08a | Decodificar · checar dependências · emitir o prefixo pronto | 7 | 10,06 | 4,3 | 2,3 |
| 08b | Próximo: Execute — quatro ALUs e a hora da verdade | 9 | 6,71 | 3,2 | 3,0 |

Alterados no G3 (o roteiro já foi atualizado):

| Legenda | Antes | Depois | Motivo |
| --- | --- | --- | --- |
| 03a | "8 portas de leitura: rs1 e rs2 das 4 lanes no mesmo ciclo." | "… das 4 lanes juntas." | 13 palavras (> 12) |
| 05a | "add x6 lê x5 — mas x5 ainda vai ser calculado por add x5." | "add x6 lê x5, que add x5 ainda vai calcular." | 13 palavras (> 12) |

Rótulos acrescentados ao roteiro: "prontas", "pronta, mas espera", "pending_block: operando ainda não disponível
(EP 05)", "emitidas por ciclo", "máximo 4", "j < l", nota de descarte.

## D. Fidelidade técnica (roteiro × RTL × traço)

| # | Afirmação | RTL | Traço T1 |
| --- | --- | --- | --- |
| 1 | A janela são as 4 entradas mais antigas da fila | `front_end.v:133-139` (`head_*`) | `window.pc` = 4 primeiras de `x_queue` a partir de `head` (ciclo 2: 10 14 18 1C) |
| 2 | 4 decoders, um por lane | `front_end.v:141-153` (`generate`) | `x_decode` com 4 lanes |
| 3 | `add x5, x1, x2` = `0x002082b3`; rd 5, rs1 1, rs2 2, OP | `instruction_decoder.v:18-23` | `x_decode` ciclo 2, L0 |
| 4 | 8 leituras simultâneas | `register_bank.v:23-31` (laço `r < 8`) | 8 `uses_rs*` = 1 no ciclo 2 |
| 5 | x0 lido como 0 | `register_bank.v:28` (`if (selected_read != 0)`) | — (estrutural) |
| 6 | RAW só contra lane mais antiga (`j < l`) com `reg_write` e rd ≠ 0 | `dependency_checker.v:25-30` | comparações recalculadas = `raw_group` em todos os 19 ciclos |
| 7 | Ciclo 1: `raw_group` 0000, 4 emitidas | `issue_unit.v:24-33` | 0000 / 1111 / 4 |
| 8 | Ciclo 2: `raw_group` 0110 (L1 lê x5 de L0; L2 lê x6 de L1) | idem | 0110 |
| 9 | O `beq x0, x0` não depende e não escreve | `instruction_decoder.v` (`reg_write` = 0 para BRANCH) | `reg_write[3]` = 0, rs1 = rs2 = 0 |
| 10 | Prontas 1001, prefixo trava em L1, `issue_valid` 0001, `issue_count` 1 | `issue_unit.v:24-36` | `consumed` 0001, `valid` 0001, `count` 1 |
| 11 | `pending_block` = 0000 nos ciclos 1–4 | `issue_unit.v:21` | `x_issue.pending_block` |
| 12 | Só o prefixo entra em Execute no ciclo seguinte | registrador ID/EX | `ex.pc` ciclo 3 = [0x10] |
| 13 | A fila libera `issue_count` (pop) | `front_end.v:123` | ciclo 3: pop 1, push 0, ocupação 7 → 6 |
| 14 | Stall = `group_valid[0] & (issue_count == 0)` | `issue_unit.v:39` | nunca 1 no T1 (C-05) |
| 15 | 0x20 e 0x24 descartadas no ciclo 5 | `branch_control.v` (`kill_mask`) | ciclo 5: mispredict, `kill_mask` 1100 sobre `ex.pc` = 18 1C 20 24 |

## E. Dados e instrumentação

| Item | Decisão |
| --- | --- |
| Traço | `videos/data/t1_decode_issue.json`: T1, 19 ciclos, `extract_trace.py --program t1_canonical --cycles 19 --check-tb --frontend --decode`. `rtl_dirty: false`, RTL `2d61cd6`, Icarus Verilog 12.0 |
| Tracer | `videos/tools/trace_tb.v` ganhou a linha `D` (`+decode`): leitura **hierárquica** de `decoded_*`, `rs*_resolved`, `issue.pending_block`, `issue.consumed`, `issue_count`, `dependencies.waw_bits`. Nada é forçado; o RTL não muda |
| Grupos novos | `x_decode` (word, rs1, rs2, rd, uses_rs1, uses_rs2, reg_write, illegal) e `x_issue` (rs1_resolved, rs2_resolved, pending_block, consumed, count, waw) |
| Compatibilidade | grupos padrão idênticos a `t1_canonical.json`; `x_*` do front-end idênticos a `t1_frontend.json`; os dois arquivos antigos, regenerados, saem byte a byte iguais (`cmp`) |
| Conferências no carregamento | `DecodeIssueTrace._check` em cada ciclo: OU das comparações = `raw_group`; `prefix(prontas)` = `consumed`; `consumed & ~illegal` = `issue_valid`; popcount = `count`; palavra = ROM. Divergência → `ValueError` (nunca desenhada) |

## F. Componentes

| Componente | Arquivo | Função |
| --- | --- | --- |
| `DecodeTable` | `components/decode.py` | rótulos, tokens e campos rd/rs1/rs2 por lane; marca de dependência; troca de ciclo animando só o que muda (M9) |
| `CompareMatrix` | idem | as 6 comparações `j < l` |
| `MaskColumn` | idem | máscara em coluna com a palavra do RTL no rodapé |
| `PrefixChain` | idem | elos `consumed[i-1] → consumed[i]` e cadeado na lane que trava |
| `BinaryFields` | idem | palavra de 32 bits nos campos do tipo R |
| `RegisterReadPorts` | idem | banco x0…x7, setas de leitura, pulsos de volta |
| `InstrToken` modo `decode` | `components/instruction.py` | token largo com o texto completo |
| `QueueBuffer(dest_color=…)` | `components/queue.py` | destino "Execute" na cena 7 (padrão inalterado) |
| `VerilogPanel(ligatures=False)` | `components/verilog.py` | código sem ligaduras (padrão inalterado) |

## G. Testes previstos (implementados em `videos/tests/test_ep03.py`)

Textos literais do roteiro; limites de leitura; uma cena por método; nenhum literal técnico; geometria na área
segura; ciclos derivados (1, 2, [3, 4]); Tabela F; ordem dos bits; significado de 0110; quatro máscaras
distintas; fórmula do `dependency_checker`; regra do prefixo; emissão sempre em prefixo (nunca fora de ordem);
bloqueadas preservadas na janela; prefixo emitido = Execute do ciclo seguinte; regra do stall; traço adulterado
recusado; campos de `0x002082b3`; grupos comuns = `t1_frontend`/`t1_canonical`; `check_tb`; JSON = simulação
nova do RTL; manifesto (01–03 renderizáveis, 04–07 não).

## H. Pendências e ressalvas para a revisão humana

| # | Pendência | Bloqueia |
| --- | --- | --- |
| P-1 | Confirmar o salto M8 para trás (ciclo 2 → ciclo 1) no início da cena 4 (V-07) | G4 |
| P-2 | Confirmar a coluna "prontas" como máscara **derivada** (C-02) e a ausência de "recursos" (C-01) | G4 |
| P-3 | Painéis do EP01/EP02 têm ligaduras (≠, ≤); decidir se rerenderiza (V-16) | — (fora do EP03) |
| P-4 | Escuta humana da narração do EP03 | G4 |
| P-5 | Licença da trilha (a mesma do EP01/EP02) | publicação |
| P-6 | Commit das alterações (a tarefa proíbe commits) | proveniência |

Nenhuma pendência bloqueia a implementação.

## I. Autorização de implementação

O G3 está aprovado e a implementação do EP03 está autorizada, seguindo
[03-decode-issue-visual.md](videos/episodes/03-decode-issue-visual.md). O vídeo resultante vai para o G4 com o
estado **"G4 — PENDENTE DE REVISÃO HUMANA"**.
