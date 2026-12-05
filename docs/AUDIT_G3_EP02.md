# Revisão G3 do EP02 — Fetch: buscar 4 e prever o caminho

> Data: 2026-12-04 · RTL: `src/` idêntico ao commit `2d61cd6` (`git diff --
> src tests scripts` vazio) · Escopo: roteiro [02-fetch.md](videos/episodes/02-fetch.md)
> e a nova especificação visual [02-fetch-visual.md](videos/episodes/02-fetch-visual.md).
> Mesmo procedimento do [G3 do EP01](AUDIT_G3_EP01.md). Nenhum commit.

## A. Resultado

### **G3 APROVADO** — EP02 "Fetch: buscar 4 e prever o caminho"

Esta é a aprovação **documental** do roteiro e da especificação visual,
feita pelo agente com a evidência abaixo. Não aprova vídeo nenhum: o vídeo
passa pelo G4, que é humano.

| # | Critério G3 | Situação | Evidência |
| --- | --- | --- | --- |
| 1 | Todas as cenas visualmente especificadas | ✅ | [02-fetch-visual.md](videos/episodes/02-fetch-visual.md): geometria, estilos, estado inicial e final, linha do tempo absoluta e aceitação para as 8 cenas |
| 2 | Textos revisados | ✅ | §C: 17 textos medidos (palavras, tempo plenamente visível, largura com as fontes instaladas); 5 alterados (B-14, B-15, fidelidade) |
| 3 | Duração total 90 s | ✅ | 4+12+14+12+16+16+11+5 = 90 s; nenhuma cena mudou de duração |
| 4 | Transições coerentes | ✅ | [visual §2](videos/episodes/02-fetch-visual.md#2-continuidade); saltos de ciclo por M8 (V-04, V-15) |
| 5 | Implementável em Manim | ✅ | só primitivas do Manim CE 0.22.1 já usadas no EP01 (`RoundedRectangle`, `Rectangle`, `Triangle`, `Circle`, `ArcBetweenPoints`, `CurvedArrow`, `Text`, `VGroup`, `Transform`) e os componentes de §F |
| 6 | Identidade visual do EP01 | ✅ | mesma paleta, tipografia, regiões, mini-mapa, relógio, painel Verilog, ícones vetoriais e abertura (`intro_animations`) |
| 7 | Sem dados inventados | ✅ | todo valor vem de `videos/data/t1_frontend.json`, um traço novo **observado** na simulação (§E); a classe de cada valor está em [visual §0.4](videos/episodes/02-fetch-visual.md#04-origem-de-cada-valor-observado--derivado--ilustrativo) |
| 8 | Exemplos fiéis ao RTL e ao traço | ✅ | §D: 16 afirmações conferidas contra o RTL e o traço |
| 9 | Sem pendência visual bloqueante | ✅ | §H: nenhuma bloqueia |
| 10 | Implementador não precisa tomar decisões visuais fundamentais | ✅ | componentes, geometria, ordem física da fila, regra do marcador do contador e origem de cada valor definidos |

### Conflitos registrados

A hierarquia é a mesma do EP01: visual-style > roteiro > guia > novas decisões.

| # | Conflito | Resolução |
| --- | --- | --- |
| C-01 | O roteiro (cena 3) diz "`InstructionQueue(8)` horizontal", mas o `InstructionQueue` existente é a coluna da vista do pipeline do EP01. | O componente existente fica intacto (o render do EP01 está em G4). A vista detalhada horizontal é um componente novo, `QueueBuffer`. O visual-style já permite fila horizontal com ponteiros do EP02 em diante (§4, "Fila"). |
| C-02 | O roteiro (cena 3) diz que os "grupos de 4 tokens entram pelo `tail`; Decode/Issue retira pelo `head`", o que sugere uma fila que desliza. | Prevalece o RTL (`instruction_queue.v:73-84`): buffer circular. As células físicas 0–7 ficam paradas e os ponteiros andam, com volta de 7 para 0. Os tokens não andam dentro da fila. |
| C-03 | O roteiro (cena 5) pede "índices 11–13" e "4 setas finas, só uma acendendo". | Os 4 slots do ciclo 10 consultam os índices 11, 12, 13 e 14. São mostradas as linhas **11–14**: cada seta chega a uma linha real e só a 12 acerta. |
| C-04 | Cena 5: "o marcador sai de 01 e vai para 10" e, na cena 7, "ciclo 9: 01→10". As duas mostram o mesmo treino. | A cena 5 mostra o mecanismo com o evento real do fim do ciclo 9. A cena 7 recapitula os 3 treinos como linha do tempo. Nos dois casos o marcador só se move no evento de treino. |
| C-05 | Risco H do roteiro: cena 5 densa. | Aplicada a divisão sugerida: BTB em 42–50 s e contador em 50–58 s. O BTB fica a 60 % de opacidade e volta a 100 % na combinação. |

Não foi encontrado nenhum problema técnico que reabra o G1/G2.

## B. Revisão cena por cena

| ID | Cena | Aspecto | Problema | Decisão |
| --- | --- | --- | --- | --- |
| V-01 | 1 | ritmo | Subtítulo de 9 palavras: com a sequência do EP01, ficava 2,1 s visível (mínimo 3,0). | Título entra durante a queda das gotas (0,3 s) e sai em 3,7 s: 3,0 s visível. |
| V-02 | 1 | continuidade | "Mini-mapa com Fetch aceso" sem momento definido. | Entra em 1,4 s e fica até o fim (R-TOP). |
| V-03 | 2 | composição | "ROM 0x00…0x34", mas a janela do ciclo 3 (0x30–0x3C) e a do ciclo 10 (0x2C–0x38) passam de 0x34. | ROM de 16 linhas (0x00–0x3C). 0x38 e 0x3C são `nop` (palavra `0x00000013` na ROM do traço), mostrados como estão. |
| V-04 | 2→3 | continuidade | A cena 2 termina no ciclo 2 e a cena 3 recomeça no ciclo 0. | Salto M8 (sem tique), PC e janela voltam ao topo. |
| V-05 | 3 | fidelidade | Fila "deslizante" contradiz o RTL. | C-02: células físicas, ponteiros `head`/`tail` com volta, conteúdo só no intervalo válido. |
| V-06 | 3 | clareza | "3 faixas no token" sem rótulos. | Anatomia com "instrução", "PC" e "previsão" sobre células vazias, por 1,7 s, junto com a legenda. |
| V-07 | 3 | fidelidade | Os pops (4, 1, 1) e os pushes (4, 4, 4, 0) precisam acontecer na borda certa. | Aplicados nos tiques (M7) com os valores de `x_queue.pop_amount`/`push_amount`. O pop do ciclo 3 não é mostrado (a cena para no ciclo 3). |
| V-08 | 3 | clareza | "Cadeado com tremor" no PC: o PC não é um token. | Cadeado M4 junto ao PC (em `SIG_STALL`) e tremor dos 4 tokens parados no Fetch. "vagas: 1" em `SIG_STALL`. |
| V-09 | 4 | composição | 0x2C, 0x30 e 0x34 são linhas vizinhas: setas retas ficariam minúsculas. | Duas curvas pela direita da ROM (para cima, rosa: tomado; para baixo, cinza: não tomado) com "?" entre elas. |
| V-10 | 4 | fidelidade | "Pelo menos 2 ciclos" sem origem. | Regra do RTL (fila registrada + ID/EX), confirmada no traço: 0x30 entra na fila no fim do ciclo 7 e é resolvido no ciclo 9. Rótulos genéricos "ciclo n" / "n + 1" / "n + 2". |
| V-11 | 5 | fidelidade | Os valores das linhas do BTB precisam ser observados, não supostos. | `x_btb` no ciclo 10: linha 12 = válido 1, tag 0, alvo 0x2C, tipo 0 (condicional). Linhas 11, 13, 14 nunca escritas: válido 0 e campos X na simulação, mostrados como "—". |
| V-12 | 5 | fidelidade | Previsão e atualização podiam se confundir. | O marcador só se move no evento de treino, pelo arco certo. A previsão só acende o bit 1 (não move nada). |
| V-13 | 5 | fidelidade | JAL/JALR "previstos tomados sem contador". | Está na legenda 05c ("ou salto incondicional") e no painel `slot_taken`. A cena não tem JAL com acerto no BTB (BTB[13] só é escrito no ciclo 18). |
| V-14 | 6 | fidelidade | A fila no início do ciclo 10 está vazia por causa da recuperação do ciclo 9 (assunto do EP04). | A cena mostra o estado observado (ocupação 0, `head` = `tail` = 0) sem explicar o motivo. Nenhuma animação de flush. |
| V-15 | 6 | continuidade | O ciclo 10 vem depois das cenas estruturais. | Salto M8 para "ciclo 10". |
| V-16 | 6 | clareza | O "corte" precisava ser visível no Fetch e não só na máscara. | L2 e L3 em `SIG_KILL` com ✕ e "não entram". Máscara "push 0011" com "L3…L0" na primeira aparição (roteiro). |
| V-17 | 6 | fidelidade | A janela do ciclo 12 tem 3 entradas válidas. | Contorno nas 4 posições a partir de `head` (células 1–4), com a 4ª vazia (`head_valid[3] = 0`). |
| V-18 | 7 | fidelidade | "Cada desvio resolvido treina o contador **e o BTB**", mas o BTB só é escrito quando o desvio é tomado (`btb_update_valid = accepted & lane_control & resolve_taken`). No ciclo 14 (não tomado) o BTB não muda. | Texto revisado (§C). "BTB[12] ← 0x2C" aparece só no cartão do ciclo 9. |
| V-19 | 7 | ritmo | "Cada evento 3 s" não deixava 3,7 s para a legenda 07b. | Eventos em 74,6 / 77,4 / 80,2 s (2,8 s entre eles). 07b fica 3,8 s visível. |
| V-20 | 7 | clareza | "✗ em vermelho" usaria `SIG_KILL` (cinza) no ícone padrão. | Erro de previsão em `SIG_STALL` (vermelho), como pede o roteiro. ✓ em `SIG_OK`. |
| V-21 | 8 | ritmo | B-15: 17 palavras em 5 s. | Resumo encurtado (8 palavras) e entrada escalonada: 3,9 s e 2,8 s visíveis. |
| V-22 | 4, 5 | ritmo | 04b e 05c ficariam 3,6 s e 2,0 s visíveis (mínimos 4,0 e 3,7). | Eventos reordenados: 4,1 s e 4,0 s, mantendo ≥ 1,5 s entre eventos novos. |

## C. Revisão dos textos

Palavras são os tokens com letra ou dígito (`rainv.theme.count_words`). O
mínimo é `max(2 s, palavras/3)`. "Visível" é o tempo plenamente visível na
especificação. A largura foi medida com Inter/JetBrains Mono instaladas, no
tamanho especificado (36 px; 48 px no título e no resumo).

| Cena | Texto | Pal. | Mín. (s) | Visível (s) | Largura |
| --- | --- | --- | --- | --- | --- |
| 1 | "EP 02 · Fetch: buscar 4 e prever o caminho" (48 px) | 9 | 3,0 | 3,0 | 984 px |
| 2 | "A cada ciclo, o PC seleciona 4 instruções consecutivas." | 9 | 3,0 | 10,4 | 945 px |
| 2 | "Sem desvio previsto: próximo PC = PC + 16." | 7 | 2,3 | 6,2 | 741 px |
| 3 | **"Cada entrada guarda a instrução, PC e previsão feita no Fetch."** | 11 | 3,7 | 10,0 | 1060 px |
| 3 | **"Ciclo 3: só 1 vaga. Um grupo precisa de 4 — Fetch espera."** | 12 | 4,0 | 4,6 | 990 px |
| 4 | "Depois de 0x30, buscar 0x34 ou voltar para 0x2C?" | 9 | 3,0 | 10,4 | 863 px |
| 4 | "O desvio só é resolvido em Execute. O Fetch precisa adivinhar antes." | 12 | 4,0 | 4,1 | 1168 px |
| 5 | "BTB: este PC é um desvio? Para onde ele vai?" | 10 | 3,3 | 6,8 | 772 px |
| 5 | "Contador de 2 bits: ele costuma ser tomado?" | 8 | 2,7 | 7,0 | 759 px |
| 5 | "Previsto tomado = acerto no BTB E (contador ≥ 10 ou salto incondicional)." | 11 | 3,7 | 4,0 | 1246 px |
| 6 | "O grupo é cortado no primeiro desvio previsto tomado." | 9 | 3,0 | 7,5 | 928 px |
| 6 | "O PC salta direto para o alvo: 0x2C." | 8 | 2,7 | 10,6 | 601 px |
| 6 | **"Ciclo 12: a próxima volta já está na fila — sem bolha."** | 11 | 3,7 | 4,5 | 883 px |
| 7 | **"Resolvido em Execute, treina o contador; se tomado, também o BTB."** | 11 | 4,0 | 9,4 | ≈ 1300 px |
| 7 | "Quando a previsão erra, a CPU corrige o caminho (EP 04)." | 11 | 3,7 | 3,8 | 988 px |
| 8 | **"PC + 16 · fila de 8 · prever o caminho"** (48 px) | 8 | 2,7 | 3,9 | 835 px |
| 8 | "Próximo: Decode e Issue — quem pode ir agora?" | 8 | 2,7 | 2,8 | 824 px |

Textos alterados (em negrito), todos sem valor ou termo técnico novo:

| Antes (G1/G2) | Depois (G3) | Motivo |
| --- | --- | --- |
| "Cada entrada guarda a instrução, seu PC e a previsão feita no fetch." (13) | "Cada entrada guarda a instrução, PC e previsão feita no Fetch." (11) | B-14; "Fetch" com a grafia do nome do estágio, como no mini-mapa |
| "Ciclo 3: só 1 vaga. Um grupo precisa de 4 — o fetch espera." (13) | "Ciclo 3: só 1 vaga. Um grupo precisa de 4 — Fetch espera." (12) | B-14 |
| "Ciclo 12: a próxima volta do laço já está na fila — sem bolha." (13) | "Ciclo 12: a próxima volta já está na fila — sem bolha." (11) | B-14; "volta" já indica o laço (cena 4) |
| "Cada desvio resolvido em Execute treina o contador e o BTB." (11) | "Resolvido em Execute, treina o contador; se tomado, também o BTB." (11; o sujeito "desvio" vem da cena — a versão de 13 palavras excedia o limite, achado na implementação) | **fidelidade** (V-18): o BTB só é escrito quando o desvio é tomado |
| "PC + 16 · fila de 8 · prever antes de saber" (9) | "PC + 16 · fila de 8 · prever o caminho" (8) | B-15; retoma o título do episódio |

- Todos os textos cabem em **1 linha**: até 1300 px, para uma largura útil
  de R-CAP de até 1485 px (11 u). Todos têm ≤ 12 palavras. Nunca há mais de
  2 legendas visíveis ao mesmo tempo.
- "NT" e "T" aparecem só nos nomes dos estados do contador ("forte NT" …),
  ao lado de "prevê tomado". Isso define as abreviações na própria tela.
- Rótulos acrescentados ao texto exato do roteiro (linha "Rótulos:" de cada
  cena), sem afirmação nova.

## D. Fidelidade técnica (roteiro × RTL × traço)

| # | Afirmação na tela | RTL | Traço `t1_frontend.json` | Situação |
| --- | --- | --- | --- | --- |
| 1 | PC + 16 sem desvio previsto | `program_counter.v:13`, `front_end.v:82` (`advance_words = 4`) | `fetch.pc` 0x00 → 0x10 → 0x20 → 0x30 | ✅ |
| 2 | 4 palavras por ciclo | `instruction_fetch.v:22-31` | `x_fetch.slot_valid` = 1111 em c0–c3 | ✅ |
| 3 | Fila de 8 entradas, push só com ≥ 4 vagas | `instruction_queue.v:38` | ocupação no início de c0–c3 = 0, 4, 4, 7; `can_push` = 1, 1, 1, 0 | ✅ |
| 4 | Pops 4, 1, 1 (c1–c3) | `front_end.v:123`, `instruction_queue.v:44-46` | `x_queue.pop_amount` = 0, 4, 1, 1 | ✅ |
| 5 | Ponteiros circulares | `instruction_queue.v:80-81` | `tail`: 0 → 4 → 0 → 4; `head`: 0 → 0 → 4 → 5 | ✅ |
| 6 | Entrada = instrução + PC + previsão (97 bits) | `front_end.v:116-121` | `x_queue.entries` (ex.: célula 1 no c11 = 0x30, previsto tomado, alvo 0x2C) | ✅ |
| 7 | Desvio resolvido em EX, pelo menos 2 ciclos depois da busca | `central_processing_unit.v:102-107` | 0x30 entra na fila no fim do c7, é resolvido no c9 | ✅ |
| 8 | BTB: 16 entradas, índice `PC[5:2]`, tag `PC[31:6]`, campos válido/tag/alvo/tipo | `branch_target_buffer.v:46-49, 59-75` | `x_btb` no c10: [12] = (1, 0, 0x2C, 0) | ✅ |
| 9 | Contador de 2 bits, 64 entradas, índice `PC[7:2]`, reset 01, previsão = bit 1 | `branch_predictor.v:50-59, 64-73, 92-97` | `x_predictor.counters[12]` = 1 em c0–c9 | ✅ |
| 10 | Previsto tomado = acerto ∧ (contador ≥ 10 ∨ incondicional) | `branch_control.v:133-134` | c10–c12: `btb_hit` = 0010, `counter_taken` = 0010, `slot_taken` = 0010 | ✅ |
| 11 | Corte no primeiro tomado; entram L0 e L1 | `branch_control.v:139-147, 154` | `keep` = `push` = 0011 em c10–c12 | ✅ |
| 12 | PC ← alvo previsto, sem bolha | `branch_control.v:193-196` | `pc_load` = 1, `pc_load_value` = 0x2C em c10–c12; ocupação 0, 2, 3 | ✅ |
| 13 | Janela do c12 = 30 · 2C · 30 | `instruction_queue.v:48-57` | `window.pc` / `valid` no c12; `tests/central_processing_unit_tb.v:69-72` | ✅ |
| 14 | Treino no c9 (tomado, previsto NT): 01→10 e BTB[12] ← 0x2C | `branch_control.v:199-218` | `x_train` no c9: `predictor_update` e `btb_update` na lane 0, PC 0x30; contador 12 = 2 e BTB[12] válido a partir do c10 | ✅ |
| 15 | Treino no c13 (tomado, previsto T): 10→11 | idem | `x_train` no c13; contador = 3 no c14 | ✅ |
| 16 | Treino no c14 (não tomado, previsto T): 11→10; BTB não escrito | idem | `x_train` no c14: `predictor_update` = 0001, `btb_update` = 0000; contador = 2 no c15 | ✅ |

Restrições de conteúdo do pedido, conferidas na especificação:

| Restrição | Onde está garantida |
| --- | --- |
| O preditor não aparece como perfeito | Cena 7: dois erros e um acerto. Cena 5: "costuma". |
| O BTB não aparece como memória de instruções | Colunas válido/tag/alvo/tipo; a ROM é um elemento separado. |
| O contador não aparece como 1 bit | 4 estados com transições reais; a previsão vem do bit 1. |
| A fila não aparece como estágio | Moldura de buffer com ponteiros; caixa "Fila" mais baixa no mini-mapa; não está na contagem de estágios. |
| O fetch não aparece como ilimitado | 4 por ciclo; backpressure no ciclo 3. |
| A previsão não aparece como resolução | Cenas 4 e 7: a resolução é em Execute. |
| O EP04 não é antecipado | Nenhuma animação de flush ou de recuperação; só a menção "(EP 04)". |
| Nenhum evento antes do seu ciclo | M7: valores registrados mudam só no tique. Marcador do contador e escrita do BTB só no tique do fim do ciclo do treino. |

Termos fora de escopo ("histórico global", "gshare", "RAS", "2 níveis")
não aparecem em nenhum texto: o critério G do roteiro é conferido por teste.

## E. Dados e instrumentação

- **Problema:** o traço canônico `t1_canonical.json` não tinha o conteúdo
  da fila, os ponteiros, o BTB, os contadores, o corte nem o treino.
- **Solução:** o tracer de vídeo (`videos/tools/trace_tb.v`) ganhou o modo
  `+frontend`:
  - imprime uma linha "X" por ciclo, com leitura hierárquica dos sinais
    internos na mesma borda de descida;
  - não força nenhum sinal, e `src/` não muda;
  - sem `+frontend`, a saída é idêntica à anterior (conferido com `diff`).
- **Extração:** `extract_trace.py --frontend` grava
  `videos/data/t1_frontend.json` com os grupos `x_fetch`, `x_queue`,
  `x_train`, `x_predictor` e `x_btb` (formato em
  [videos/data/README.md](../videos/data/README.md#extensões-do-front-end---frontend-ep02)).
- **Conferências:**
  - `--check-tb` passa;
  - regenerar `t1_canonical.json` dá os mesmos bytes;
  - os grupos padrão de `t1_frontend.json` são iguais aos do canônico;
  - os testes conferem a tabela F do roteiro e o §1.3 de reference-traces.
- **Armadilha encontrada:** em hexadecimal, o Icarus imprime "X" em um
  dígito que mistura bits conhecidos e indefinidos. A tag da entrada 12
  saía `null`. Os registradores largos passaram a ser impressos em binário.

## F. Componentes

Reutilizados:

| Componente | Uso no EP02 |
| --- | --- |
| `RainVLogo`, `SeriesTitle`, `intro_animations` | abertura |
| `PipelineMiniMap` | navegação e encerramento |
| `ClockIndicator` | relógio |
| `VerilogPanel` | painéis Verilog, com âncora |
| `CaptionBand` | legendas |
| `InstrToken` | tokens |
| `BitMask` | máscara de push |
| `check_icon`, `cross_icon`, `lock_icon` | ícones |
| `Shake`, `CrossFade` | animações |

Novos, todos sem cópia do código do EP01:

| Componente | Onde | Responsabilidade |
| --- | --- | --- |
| `QueueBuffer` | `components/queue.py` | fila circular detalhada (horizontal, 8 células físicas, índices, ponteiros `head`/`tail`, ocupação/vagas, entradas de 3 faixas). `tick()` aplica pops e pushes de um ciclo do traço, com volta de 7 para 0; recusa estado incoerente |
| `CounterFSM` | `components/predictor.py` | 4 estados, arcos tomado/não tomado e laços. `next_state()` reproduz o `saturate` do RTL. `predict()` só lê o bit 1. `update(taken)` move o marcador pelo arco, e só quando chamado |
| `BTBTable` | `components/predictor.py` | subconjunto de linhas com índice, válido, tag, alvo e tipo; consulta por PC (índice `PC[5:2]`, tag `PC[31:6]`), acerto ou falha, linha selecionada; `update()` escreve uma linha |
| `ROMView`, `PCRegister`, `FetchSlots` | `components/fetch.py` | ROM com janela deslizante, registrador do PC (troca de valor), bloco Fetch de 4 lanes com consulta e corte |
| `FrontEndTrace` | `utils/frontend.py` | leitura de `t1_frontend.json`: slots, consulta, corte, push e pop, células válidas (derivadas de `head` e ocupação), contadores, BTB e treinos, com a classe de cada valor |

## G. Testes previstos para a implementação

Os testes a seguir ficam em `videos/tests/test_ep02*.py` e
`test_components.py`:

- **Dados:** `t1_frontend.json` tem os grupos padrão idênticos aos de
  `t1_canonical.json`. A tabela F do roteiro e o §1.3 de reference-traces
  são conferidos.
- **Componentes:** `CounterFSM.next_state` reproduz o `saturate` nos 8
  casos. A fila recusa push sem vagas e mantém `head`/`tail` no módulo 8.
  O BTB calcula índice e tag.
- **Cena:**
  - textos idênticos ao roteiro e rótulos presentes nele;
  - um método por cena;
  - nenhum literal técnico;
  - geometria dentro da área segura;
  - nenhum termo proibido.

## H. Pendências

| # | Pendência | Bloqueia |
| --- | --- | --- |
| P-1 | Escuta humana da narração do EP02 (o agente não ouve áudio) | G4 do EP02 |
| P-2 | Licença da trilha (a mesma do EP01; sem LICENSE no repositório) | publicação |
| P-3 | Commit das alterações (a tarefa proíbe commits) | proveniência do render |

Nenhuma pendência bloqueia a implementação.

## I. Autorização de implementação

O G3 está aprovado e a implementação do EP02 está autorizada, seguindo
[02-fetch-visual.md](videos/episodes/02-fetch-visual.md). O vídeo resultante
vai para o G4 com o estado **"G4 PENDENTE DE REVISÃO HUMANA"**.
