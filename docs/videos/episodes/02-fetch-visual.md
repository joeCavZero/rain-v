# EP 02 — Especificação visual (G3)

> Roteiro: [02-fetch.md](02-fetch.md) (G1/G2 aprovados; textos revisados no G3) ·
> Revisão: [AUDIT_G3_EP02.md](../../AUDIT_G3_EP02.md) · Dados:
> `videos/data/t1_frontend.json` (T1, RTL `2d61cd6`, tracer `+frontend`) ·
> Implementação: `videos/src/rainv/scenes/ep02_fetch.py`, classe `Ep02Fetch` ·
> Narração: [02-fetch-narration.md](02-fetch-narration.md).
>
> Mesmas convenções do EP01 ([01-overview-visual.md §0](01-overview-visual.md#0-quadro-regiões-e-unidades)):
> 1 u = 135 px; px = corpo da fonte; regiões R-TOP/R-MAIN/R-MID/R-CAP de
> [visual-style.md §5](../visual-style.md#5-layout-de-tela); movimento M1–M10
> de [visual-style.md §7.1](../visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios);
> tempo absoluto em segundos.

## 0. Quadro, elementos e dados

### 0.1 Regiões no EP02

| Região | y | Conteúdo no EP02 |
| --- | --- | --- |
| R-TOP | [2,9; 3,5] | mini-mapa (Fetch aceso, demais a 30%) desde a cena 1; `ClockIndicator` à direita nas cenas de traço 2, 3 e 6 |
| R-MAIN | [−0,75; 2,85] | vista de busca (PC, ROM, Fetch, Fila) nas cenas 2, 3, 4 e 6; BTB e contador nas cenas 5 e 7 |
| R-MID | [−2,6; −0,9] | painel Verilog (cenas 2, 3, 5, 6); cartões de treino (cena 7). Exceção: a coluna da ROM desce até y = −2,47 (só em x ≤ −3,5, onde R-MID fica vazia) |
| R-CAP | [−3,5; −2,75] | até 2 linhas (Inter 36 `TEXT`, centradas, largura ≤ 11 u); as legendas entram na ordem do roteiro, no máximo 2 visíveis |

Nenhuma cena do EP02 é ilustrativa (sem selo): 2, 3 e 6 são traço; 4 e 5
são estruturais com valores reais de T1; 7 é traço (§1.3 de reference-traces).

### 0.2 Vista de busca (cenas 2, 3, 4 e 6)

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Rótulo "PC" | alinhado à esquerda em x = −6,61, y = 2,55 | Inter Medium 30 `TEXT` |
| `PCRegister` | caixa 1,2 × 0,46 u centrada em (−5,35; 2,55) | borda `ST_FETCH` 3 px, `SURFACE`; valor mono 30 `TEXT` ("0x2C") |
| Rótulo "ROM" | alinhado à direita em x = −3,5, y = 2,55 | Inter 26 `TEXT_DIM` |
| `ROMView` | moldura x ∈ [−6,61; −3,5], y ∈ [−2,47; 2,22]; 16 linhas (PC 0x00…0x3C), linha *k* em y = 2,05 − 0,29·*k* | moldura `GRID` 2 px, `SURFACE`; endereço mono 26 `TEXT_DIM` em x = −6,5; instrução mono 26 `TEXT` (desmontagem de `program`) |
| Janela de busca | retângulo em volta das 4 linhas a partir do PC | `ST_FETCH` 3 px; desliza 4 linhas em 0,6 s no tique |
| `FetchSlots` (bloco Fetch) | x ∈ [−3,25; −1,05], y ∈ [0,45; 2,22]; 4 lanes de 0,36 u (intervalo 0,06), L0 em cima; rótulo "Fetch" Inter Medium 30 acima (y = 2,47) | moldura `ST_FETCH` 3 px; "L0"…"L3" mono 26 `TEXT_DIM` em x = −3,1; token 1,5 × 0,32 u mono 26 ("0x30 blt"), contorno/preenchimento `ST_FETCH` (20%) |
| `QueueBuffer` (Fila) | moldura x ∈ [−0,83; 6,61], y ∈ [0,57; 2,12]; 8 células físicas 0,84 × 1,1 u, célula *k* com borda esquerda em x = −0,75 + 0,92·*k*, y ∈ [0,65; 1,75]; índice físico "0"…"7" (mono 26 `TEXT_DIM`) em y = 1,97; rótulo "Fila" Inter Medium 30 em (−0,83; 2,37), alinhado à esquerda | moldura `ST_QUEUE` 3 px, `SURFACE`; célula vazia: contorno `GRID` |
| Entrada da fila | 3 faixas na célula: instrução (mnemônico, mono 26 `TEXT`, y = 1,47), PC (mono 26 `TEXT_DIM`, y = 1,15), previsão (faixa 0,26 u em y ∈ [0,72; 0,98]) | faixa de previsão vazia (`SURFACE_2`) = não previsto tomado; `SIG_BRANCH` 40% com "→0x2C" mono 26 = previsto tomado, com o alvo **gravado na entrada** |
| Ponteiros | triângulos 0,16 u apontando para cima em y ∈ [0,28; 0,44] sob a célula; "head" mono 26 `ST_QUEUE` em y = 0,08; "tail" mono 26 `ST_FETCH` em y = −0,18 | `head` = próxima a sair (Decode/Issue lê daqui); `tail` = próxima a ser escrita (Fetch escreve aqui). Com `head = tail` os dois rótulos ficam empilhados sob o mesmo triângulo |
| Ocupação | "ocupação: N · vagas: 8−N" mono 26 `TEXT`, alinhado à esquerda em (−0,75; −0,55) | "vagas" em `SIG_STALL` quando < 4 |
| Destino Decode/Issue | caixa 2,0 × 0,5 u em x ∈ [4,6; 6,6], y ∈ [2,22; 2,72] (acima da fila, à direita), rótulo "Decode/Issue" Inter 26 dentro | borda e rótulo `ST_ISSUE` a 30% (esmaecido: não é o assunto); as entradas lidas sobem da célula `head` até ela e somem |
| Painel Verilog | alinhado à esquerda em x = −3,35 (cenas 2 e 6: sob o bloco Fetch, que não desce de y = 0,45) ou x = −0,75 (cena 3), topo em y = −0,2 (cena 2), −1,35 (cena 3) ou −0,7 (cena 6) | `VerilogPanel` (âncora obrigatória), mono 30 como no EP01; larguras medidas: 9,2 u (cena 2), 6,1 u (cena 3), 9,6 u (cena 6) |

**Fila física, não fila deslizante.** As 8 células são as entradas do
`storage` de `instruction_queue.v`, na ordem física 0…7. Os tokens **não
andam** dentro da fila: no tique, a escrita ocupa as células a partir de
`tail` (com volta de 7 para 0) e a leitura libera as células a partir de
`head`; os triângulos andam. Uma célula só mostra conteúdo se estiver entre
`head` e `head + ocupação − 1` (módulo 8); o `storage` mantém lixo antigo
nas demais, e esse lixo nunca é desenhado.

### 0.3 Preditor (cenas 5 e 7)

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| `BTBTable` | título "BTB · 16 entradas" Inter Medium 30 em (−5,3; 2,55); colunas x ∈ [−5,3; −0,3]: "índice" 0,7 · "válido" 0,8 · "tag" 0,8 · "alvo" 1,1 · "tipo" 1,6 u; cabeçalho Inter 26 `TEXT_DIM` em y = 2,1; linhas 11, 12, 13, 14 em y = 1,4 / 1,0 / 0,6 / 0,2 (altura 0,4), "⋮" em y = 1,75 e −0,15 | grade `GRID` 2 px; valores mono 26 `TEXT`; campo de entrada nunca escrita: "—" `TEXT_DIM`; linha consultada com acerto: contorno `SIG_BRANCH` 3 px |
| PCs consultados | "0x2C", "0x30", "0x34", "0x38" mono 30 centrados em x = −6,25, na altura da linha do seu índice | setas finas (2 px `TEXT_DIM`) até a coluna "índice"; ✓ `SIG_OK` / ✕ `SIG_KILL` (vetoriais, 0,28 u) em x = −0,05 |
| Rodapé do BTB | "índice = PC[5:2] · tag = PC[31:6]" mono 26 `TEXT_DIM` em (−6,61; −0,55); "estado após o ciclo 9" Inter 26 `TEXT_DIM` em (−6,61; −0,9) | — |
| `CounterFSM` | título "Contador de 2 bits" Inter Medium 30 centrado no contador (y = 2,55); "64 contadores · índice = PC[7:2]" mono 26 `TEXT_DIM` em y = 2,2; 4 estados (círculos r = 0,36) em y = 1,15; cena 5: centro x = 3,75, espaçamento 1,35 (x = 1,73 / 3,08 / 4,43 / 5,78, deixando lugar para "acerto" ao lado do BTB); cena 7: centro x = 0, espaçamento 1,45; texto "00" "01" "10" "11" mono 30; nomes "forte NT" "fraco NT" "fraco T" "forte T" Inter 26 em y = 0,25 | arcos "tomado" por cima (→, `TEXT_DIM` 2 px) e "não tomado" por baixo (←); laço de 11 (tomado) à direita e de 00 (não tomado) à esquerda; fundo `SIG_BRANCH` 15% atrás de 10 e 11 com "prevê tomado" Inter 26 `SIG_BRANCH` em y = −0,15 |
| Marcador do contador | anel `BRAND_CYAN` 4 px (r = 0,46) no estado atual + "contador 12" Inter 26 em y = −0,55 sob o estado | **só muda no tique de uma atualização** (`x_train.predictor_update`), percorrendo o arco correspondente (0,8 s); a leitura (previsão) só acende o bit 1 do estado, sem mover o marcador |
| Cartões de treino (cena 7) | 3 cartões 3,9 × 1,6 u centrados em x = −4,2 / 0 / 4,2, y ∈ [−2,6; −1,0] | `SURFACE_2`, borda `GRID`; título Inter Medium 30; linhas Inter 26; ✓ `SIG_OK` ou ✕ `SIG_STALL` (erro) a 0,3 u no canto |

### 0.4 Origem de cada valor (observado × derivado × ilustrativo)

| Valor na tela | Origem | Classe |
| --- | --- | --- |
| `fetch_pc`, slots buscados, palavras da ROM | `fetch.pc`, `x_fetch.slot_valid`, `program` | observado |
| Texto das instruções ("blt x10, x11, 0x2C") | desmontagem de `program` (`rainv.utils.rv32`); alvo = PC + imediato | derivado |
| Ocupação, `head`, `tail`, quantidades de push/pop, conteúdo das entradas | `queue.occupancy`, `x_queue.*` | observado |
| Célula vazia × ocupada | `head`, `occupancy` (intervalo circular) | derivado |
| "vagas" | 8 − ocupação (`can_push` observado confirma ≥ 4 ou não) | derivado |
| Acerto no BTB, contador consultado, slot tomado, corte (`keep`), máscara de push, `pc_load` e valor | `x_fetch.*` | observado |
| Linhas 11–14 do BTB (válido, tag, alvo, tipo) | `x_btb.*` no ciclo 10 | observado |
| Índices "PC[5:2] = 12", "PC[7:2] = 12" | aritmética do PC (`branch_target_buffer.v`, `branch_predictor.v`) | derivado |
| Estados do contador 12 por ciclo; treinos nos fins dos ciclos 9, 13 e 14; escrita BTB[12] | `x_predictor.counters[12]`, `x_train.*` | observado |
| "real: tomado/não tomado", "previsto: …" | `x_train.taken`; `predicted_taken` da entrada que gerou a lane | observado |
| "≥ 2 ciclos" (cena 4) | regra do RTL (fila registrada + registrador ID/EX); confirmada no traço: 0x30 entra na fila no fim do ciclo 7 e é resolvido no ciclo 9 | derivado |
| "ciclo n", "n + 1", "n + 2" (cena 4) | linha do tempo genérica da regra | ilustrativo (sem selo: é regra estrutural, não um traço) |

Nada é digitado à mão no código da cena: PCs, máscaras, ocupações, estados e
alvos vêm de `t1_frontend.json` (`tests/test_ep02.py` procura literais).

## 1. Linha do tempo (absoluta)

| Cena | Início–fim | Natureza | Ciclos |
| --- | --- | --- | --- |
| 1 Abertura | 0,0–4,0 | abertura | — |
| 2 PC e ROM | 4,0–16,0 | traço | 0–2 |
| 3 Fila e backpressure | 16,0–30,0 | traço | 0–3 (salto M8 para o ciclo 0) |
| 4 O problema dos desvios | 30,0–42,0 | estrutural | — |
| 5 BTB e contador | 42,0–58,0 | estrutural + estado após o ciclo 9 | — |
| 6 Seguindo a previsão | 58,0–74,0 | traço | 10–12 (salto M8) |
| 7 Aprender com o resultado | 74,0–85,0 | traço (eventos) | 9, 13, 14 |
| 8 Encerramento | 85,0–90,0 | encerramento | — |

### Cena 1 — Abertura (00:00–00:04)

- **Composição:** `RainVLogo` + título "RAIN-V" + subtítulo "EP 02 · Fetch:
  buscar 4 e prever o caminho" (Inter SemiBold 48, 7,29 u), como no EP01;
  mini-mapa em R-TOP com "Fetch" aceso.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 0,00 | gotas e logotipo (`intro_animations`, a mesma animação do EP01) | 1,0 |
| 0,30 | título + subtítulo (FadeIn em grupo), **durante** a queda das gotas (o título fica abaixo do chip; não há sobreposição) | 0,4 |
| 1,40 | mini-mapa (FadeIn); Fetch aceso | 0,4 |
| 0,70–3,70 | subtítulo plenamente visível 3,0 s (9 palavras, mínimo 3,0 s) | — |
| 3,70 | FadeOut de logotipo e títulos (o mini-mapa fica) | 0,3 |

- **Aceitação:** mini-mapa permanece até o fim do vídeo; nenhuma outra caixa acesa.

### Cena 2 — PC e ROM (00:04–00:16) · traço, ciclos 0–2

- **Composição:** vista de busca (§0.2) **sem** a fila; painel
  `program_counter.v:10-14` (âncora `else if (redirect)`), destaque na linha
  `else if (enable)`; relógio "ciclo 0".
- **Estado inicial:** só o mini-mapa.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 4,00 | entrada: PC (0x00), ROM, bloco Fetch, relógio "ciclo 0", painel Verilog | 0,6 |
| 4,60 | janela de busca sobre 0x00–0x0C; 4 tokens surgem nas lanes L0–L3 (M1) + **legenda** "A cada ciclo, o PC seleciona 4 instruções consecutivas." | 0,5 |
| 7,00 | tique c0→c1 (M7): tokens saem do Fetch pela direita (FadeOut com deslocamento, rumo à fila da cena 3); PC 0x00→0x10 (troca de número 0,3); janela desce 4 linhas (0,6); "+16" (mono 26 `ST_FETCH`) pisca junto ao PC; novos tokens 0x10–0x1C (M1, 7,4) | 0,6 + 0,5 |
| 8,80 | destaque da linha `else if (enable)` (faixa 15%, 0,4) + **legenda** "Sem desvio previsto: próximo PC = PC + 16." | 0,4 |
| 11,00 | tique c1→c2: igual (PC 0x20, janela 0x20–0x2C, tokens 0x20–0x2C) — repetição | 1,1 |
| 12,10–15,40 | pausa | 3,3 |
| 15,40 | FadeOut das legendas, do painel e dos tokens | 0,6 |

- **Estado final:** PC 0x20, janela em 0x20–0x2C, relógio "ciclo 2", Fetch vazio.
- **Aceitação:** PC muda **só** nos tiques e sempre +16; a janela cobre
  exatamente 4 linhas; legendas plenamente visíveis ≥ 3,0 s (02a: 5,0 a 15,4)
  e ≥ 2,3 s (02b: 9,2 a 15,4).

### Cena 3 — A fila e o backpressure (00:16–00:30) · traço, ciclos 0–3

- **Composição:** vista de busca completa; painel `instruction_queue.v:38`
  (âncora `assign can_push`), uma linha; fila vazia, `head` = `tail` = 0.
- **Estado inicial:** estado final da cena 2.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 16,00 | salto para o ciclo 0 (M8): relógio "ciclo 0", PC 0x00, janela volta ao topo; entram a fila, os ponteiros, "ocupação: 0 · vagas: 8", o destino Decode/Issue e o painel | 0,6 |
| 16,60 | tokens 0x00–0x0C nas lanes (M1) | 0,5 |
| 17,40 | tique c0→c1: os 4 tokens viram entradas nas células 0–3 (`tail` 0→4); ocupação 4 · vagas 4; PC 0x10, janela desce; tokens 0x10–0x1C (M1, 17,8) | 0,7 |
| 19,00 | **legenda** "Cada entrada guarda a instrução, PC e previsão feita no Fetch." + anatomia: rótulos "instrução", "PC", "previsão" (Inter 26) sobre as células vazias 4–5, ligados por linhas finas às 3 faixas da célula 3 | 0,5 |
| 20,70 | anatomia sai (FadeOut 0,3) | 0,3 |
| 21,20 | tique c1→c2: 4 entradas saem das células 0–3 para Decode/Issue (`head` 0→4) e 4 entram nas células 4–7 (`tail` 4→0, volta ao início); ocupação 4 · vagas 4 | 0,7 |
| 22,80 | tique c2→c3: 1 entrada sai (célula 4, `head` → 5) e 4 entram nas células 0–3 (`tail` → 4); ocupação 7 · **vagas 1** (em `SIG_STALL`) | 0,7 |
| 24,40 | **stall do Fetch**: PC em `SIG_STALL` + cadeado (M4) e tremor dos tokens 0x30–0x3C; destaque `can_push = (DEPTH - occupancy) >= 4` + **legenda** "Ciclo 3: só 1 vaga. Um grupo precisa de 4 — Fetch espera." | 0,6 |
| 25,00–29,40 | pausa no ciclo 3 | 4,4 |
| 29,40 | FadeOut de fila, Fetch, tokens, painel, legendas e relógio (ROM e PC ficam) | 0,6 |

- **Estado final:** ROM, PC (0x30) e mini-mapa.
- **Aceitação:** pushes 4/4/4/0 e pops 0/4/1 exatamente como `x_queue`
  (ciclos 0–2, aplicados nos tiques); ocupação no início dos ciclos 0, 1, 2,
  3 = 0, 4, 4, 7; `tail` volta de 7 para 0; nenhuma entrada fora do
  intervalo `head`…`head + ocupação − 1`; nenhum token anda dentro da fila.

### Cena 4 — O problema dos desvios (00:30–00:42) · estrutural

- **Composição:** ROM da cena 3 com a linha 0x30 em `SIG_BRANCH` (demais a
  50%); duas setas na borda direita da ROM: "tomado" (curva `SIG_BRANCH`
  4 px, de 0x30 subindo para 0x2C) e "não tomado" (curva `TEXT_DIM`, de 0x30
  descendo para 0x34); "?" (Inter Medium 36 `SIG_BRANCH`) em (−2,6; −1,43);
  rótulos Inter 26 a partir de x = −2,35 (setas em laço pela direita da ROM, bojo 0,75 u). À direita (x ∈ [−0,2; 6,6], y ∈ [0,5; 2,3]),
  mini-pipeline: caixas "Fetch" · "Fila" (mais baixa) · "Decode/Issue" ·
  "Execute" nas cores de estágio, rótulos "ciclo n", "n + 1", "n + 2" sob
  Fetch, Decode/Issue e Execute; chave "≥ 2 ciclos".
- **Estado inicial:** estado final da cena 3.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 30,00 | linha 0x30 em destaque, demais linhas a 50%; PC sai | 0,6 |
| 30,60 | setas desenhadas (`Create`) + "?" + rótulos + **legenda** "Depois de 0x30, buscar 0x34 ou voltar para 0x2C?" | 0,8 |
| 32,10–33,70 | "?" pulsa 2× (escala 1→1,15→1; contínuo, não é evento novo) | — |
| 33,90 | mini-pipeline entra; token "blt" (`SIG_BRANCH`) em Fetch, "ciclo n" | 0,6 |
| 35,40 | token passa para Decode/Issue ("n + 1"), depois para Execute ("n + 2"), 0,7 s cada, 0,1 s de intervalo | 1,5 |
| 36,90 | chave "≥ 2 ciclos" + **legenda** "O desvio só é resolvido em Execute. O Fetch precisa adivinhar antes." (plenamente visível 37,3–41,4 = 4,1 s; mínimo 4,0) | 0,4 |
| 37,30–41,40 | pausa | 4,1 |
| 41,40 | FadeOut de tudo (mini-mapa fica) | 0,6 |

- **Aceitação:** nenhuma seta "escolhida" (a cena não resolve o desvio);
  nenhum ciclo concreto de T1 nos rótulos; o token não volta atrás.

### Cena 5 — BTB e contador de 2 bits (00:42–00:58) · estrutural + estado após o ciclo 9

- **Composição:** `BTBTable` à esquerda e `CounterFSM` à direita (§0.3); o
  contador entra **depois** do BTB (divisão sugerida no G1/G2: BTB 42–50,
  contador 50–58). Painel `branch_control.v:133-134` (âncora
  `assign slot_taken[g]`) centrado em x = 0, topo em y = −1,3 (largura
  medida 11,2 u, dentro da área segura de 13,2 u; altura 1,55 u).
- **Estado mostrado:** BTB e contadores **durante o ciclo 10** (depois do
  treino que a borda do fim do ciclo 9 aplicou), consultados pelos 4 slots
  do ciclo 10 (PC 0x2C).

| t (s) | Evento | Duração |
| --- | --- | --- |
| 42,00 | entrada do BTB: título, cabeçalho, linhas 11–14 (valores de `x_btb` no ciclo 10), "⋮", rodapé | 0,6 |
| 42,80 | PCs consultados 0x2C, 0x30, 0x34, 0x38 (L0→L3, 0,1 s) + **legenda** "BTB: este PC é um desvio? Para onde ele vai?" | 0,5 |
| 44,30 | 4 setas finas aos índices 11–14 (juntas, 0,5) e, em seguida, a linha 12 acende (`SIG_BRANCH`) com ✓ "acerto"; linhas 11, 13, 14: ✕ (inválidas) — um evento | 0,9 |
| 46,80 | alvo "0x2C" e tipo "condicional" da linha 12 pulsam (escala 1→1,08→1) | 0,6 |
| 48,40–49,60 | pausa | 1,2 |
| 49,60 | BTB vai a 60% de opacidade (continua legível) | 0,4 |
| 50,00 | entrada do contador (estados, nomes, arcos "tomado"/"não tomado", faixa "prevê tomado") + marcador em **01** "contador 12" + **legenda** "Contador de 2 bits: ele costuma ser tomado?" (a legenda do BTB sai) | 0,6 |
| 51,50 | treino do fim do ciclo 9: marcador 01→10 pelo arco "tomado" (0,8), com o rótulo "tomado" pulsando | 0,8 |
| 53,00 | previsão: bit 1 do estado 10 acende; BTB volta a 100%, linha 12 e estado 10 pulsam juntos; painel `slot_taken` + **legenda** "Previsto tomado = acerto no BTB E (contador ≥ 10 ou salto incondicional)." (plenamente visível 53,4–57,4 = 4,0 s; mínimo 3,7) | 0,6 |
| 53,60–57,40 | pausa | 3,8 |
| 57,40 | FadeOut de tudo (mini-mapa fica) | 0,6 |

- **Aceitação:** 4 consultas em paralelo e **um** acerto (linha 12, alvo
  0x2C, tipo condicional, tag 0); linhas 11, 13, 14 sem valores inventados
  ("—"); o marcador sai de 01 **só** no evento de treino e pelo arco certo;
  a previsão não move o marcador; o contador tem 4 estados (não 1 bit); o
  BTB nunca guarda instruções (só válido, tag, alvo, tipo).

### Cena 6 — Seguindo a previsão (00:58–01:14) · traço, ciclos 10–12

- **Composição:** vista de busca (§0.2) completa; painel
  `branch_control.v:193-196` (âncora `assign pc_load`); fila vazia com
  `head` = `tail` = 0 (estado observado no início do ciclo 10); sob o bloco
  Fetch, `BitMask` "push" (mono 30) em y = −0,15 e legenda "L3…L0" (mono 26
  `TEXT_DIM`) em y = −0,42; "não entram" (Inter 26 `TEXT_DIM`) em y = 0,15.
- **Estado inicial:** só o mini-mapa.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 58,00 | entrada + salto (M8) para "ciclo 10": PC 0x2C, ROM, janela 0x2C–0x38, tokens 0x2C addi · 0x30 blt · 0x34 jal · 0x38 nop nas lanes, fila vazia, ponteiros em 0, "ocupação: 0 · vagas: 8", painel | 0,6 |
| 59,00 | consulta (BTB e contador, explicados na cena 5): L1 (0x30) acende `SIG_BRANCH` (acerto + contador `10`); L0, L2, L3 sem mudança | 0,5 |
| 60,60 | corte: tokens L2 e L3 ficam `SIG_KILL` com ✕ e "não entram"; máscara "push 0011" (só os bits que mudam piscam) + **legenda** "O grupo é cortado no primeiro desvio previsto tomado." | 0,6 |
| 62,40 | destaque `fetch_enable && (\|first_taken)` e `predicted_fetch_target`; o alvo previsto viaja como etiqueta "0x2C" (`SIG_BRANCH`, M9) do token 0x30 até o lado do PC (uma seta cruzaria os rótulos "Fetch" e "ROM") + **legenda** "O PC salta direto para o alvo: 0x2C." | 0,8 |
| 64,00 | tique c10→c11: 0x2C e 0x30 entram nas células 0 e 1 (faixa de previsão da célula 1 em `SIG_BRANCH` "→0x2C"); `tail` 0→2; ocupação 2; tokens cortados saem; PC recarregado com 0x2C (borda pisca `SIG_BRANCH`); novos tokens já consultados (L1 rosa, L2–L3 cortados): repetição | 0,7 |
| 67,00 | tique c11→c12: 1 entrada sai (célula 0 → Decode/Issue, `head` → 1), 2 entram (células 2–3, `tail` → 4); ocupação 3; repetição na busca | 0,7 |
| 68,50 | janela: contorno `ST_QUEUE` 4 px nas 4 posições a partir de `head` (células 1–4; a 4ª vazia) + "Janela" + **legenda** "Ciclo 12: a próxima volta já está na fila — sem bolha." (a legenda 06a sai) | 0,5 |
| 69,00–73,40 | pausa no ciclo 12 | 4,4 |
| 73,40 | FadeOut de tudo (mini-mapa fica) | 0,6 |

- **Aceitação:** a cada ciclo entram **2** slots (`0011`), a previsão
  `0010` fica gravada só na entrada do 0x30; ocupação no início dos ciclos
  10, 11, 12 = 0, 2, 3; pops 0 (c10) e 1 (c11) aplicados nos tiques; janela
  do ciclo 12 = 0x30 · 0x2C · 0x30; o PC nunca aparece com outro valor.

### Cena 7 — Aprender com o resultado (01:14–01:25) · traço

- **Composição:** `CounterFSM` da cena 5 centrado em x = 0 (x ∈ [−2,95;
  2,95]), mesma altura, marcador em **01** com "contador 12"; cartões de
  treino em R-MID.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 74,00 | entrada do contador (marcador em 01) | 0,6 |
| 74,60 | cartão 1 "fim do ciclo 9" · "real: tomado" · "previsto: não tomado" · ✕ · "01 → 10" · "BTB[12] ← 0x2C" + marcador 01→10 + **legenda** "Resolvido em Execute, treina o contador; se tomado, também o BTB." | 0,8 |
| 77,40 | cartão 2 "fim do ciclo 13" · "real: tomado" · "previsto: tomado" · ✓ · "10 → 11" + marcador 10→11 | 0,8 |
| 80,20 | cartão 3 "fim do ciclo 14" · "real: não tomado" · "previsto: tomado" · ✕ · "11 → 10" + marcador 11→10 + **legenda** "Quando a previsão erra, a CPU corrige o caminho (EP 04)." | 0,8 |
| 81,00–84,40 | pausa | 3,4 |
| 84,40 | FadeOut de tudo (mini-mapa fica) | 0,6 |

- **Aceitação:** os três eventos e as transições vêm de `x_train` e
  `x_predictor` (ciclos 9, 13, 14); dois erros e um acerto (o preditor não é
  perfeito); nenhuma animação de recuperação (fica para o EP04); "BTB[12] ←"
  só no ciclo 9 (no ciclo 14 o desvio não foi tomado e o BTB não é escrito).

### Cena 8 — Encerramento (01:25–01:30)

| t (s) | Evento | Duração |
| --- | --- | --- |
| 85,00 | mini-mapa vai ao centro (escala 2,4, como no EP01), Fetch aceso | 0,6 |
| 85,40 | **resumo** "PC + 16 · fila de 8 · prever o caminho" (Inter SemiBold 48) | 0,4 |
| 86,50 | "Próximo: Decode e Issue — quem pode ir agora?" (Inter 36) | 0,4 |
| 89,70 | FadeOut final | 0,3 |

- **Aceitação:** resumo plenamente visível 3,9 s (8 palavras, mínimo 2,7);
  "Próximo…" 2,8 s (8 palavras, mínimo 2,7); termina em 90,0 s.

## 2. Continuidade

- O mini-mapa nasce na cena 1 e fica em R-TOP até a cena 8.
- Cenas 2 → 3: mesmos PC, ROM e bloco Fetch; a fila é acrescentada e o
  relógio salta para o ciclo 0 (M8).
- Cenas 3 → 4: ROM e PC ficam; a linha 0x30 vira o assunto.
- Cenas 5 → 7: o mesmo `CounterFSM` (geometria e cores) é reconstruído no
  centro.
- Cena 6 reconstrói a vista da cena 3 (mesma geometria), agora no ciclo 10.

## 3. Sincronização futura com a narração

Cada legenda e cada evento novo deixam ≥ 1,5 s de respiro, e as pausas
longas (cena 3: 25,0–29,4; cena 6: 69,0–73,4; cena 7: 81,0–84,4) comportam
uma fala sem mover nenhum tempo. As falas e seus limites (`end_by`) ficam em
[02-fetch-narration.md](02-fetch-narration.md) e em
`videos/audio/ep02/audio.toml`. Nenhuma fala menciona um valor antes de ele
aparecer na tela.
