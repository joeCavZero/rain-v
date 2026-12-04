# EP 01 — Especificação visual (G3)

> Complementa o roteiro [01-overview.md](01-overview.md) (texto, tempos e
> fatos técnicos continuam lá; em caso de conflito, o roteiro vale para
> **conteúdo** e este documento vale para **forma**). Revisão G3 em
> [AUDIT_G3_EP01.md](../../AUDIT_G3_EP01.md), 2026-12-04.
> Regras gerais: [visual-style.md](../visual-style.md) (inclui as convenções de
> movimento M1–M10 da §7.1). Dados: `videos/data/t1_canonical.json`
> (= [reference-traces.md §1.1](../reference-traces.md#11-tabela-ciclo-a-ciclo)).

## 0. Quadro, regiões e unidades

1920×1080, 16:9, **30 fps**, fundo `BG`. Coordenadas em unidades Manim
(origem no centro; 1 u = 135 px; quadro x ∈ [−7,11; 7,11], y ∈ [−4; 4]).
Área útil (margem 0,5 u): x ∈ [−6,61; 6,61], y ∈ [−3,5; 3,5]. Tamanhos de
texto em px @1080p = corpo (em) da fonte; `rainv.theme.font_size(px)`
converte.

| Região | y | Conteúdo no EP01 |
| --- | --- | --- |
| **R-TOP** faixa superior | [2,9; 3,5] | mini-mapa à esquerda (x a partir de −6,61); `ClockIndicator` à direita (termina em x = 6,61) |
| **R-MAIN** área principal | [−0,75; 2,85] | diagrama (rótulos de estágio no topo, blocos em y ∈ [−0,6; 2,4]) |
| **R-MID** faixa intermediária | [−2,6; −0,9] | legendas de bloco (cena 4); banco, máscara e código (cena 5); rodapé (cena 7) |
| **R-CAP** faixa de legendas | [−3,5; −2,75] | até 2 linhas de texto explicativo (Inter 36, `TEXT`, centradas, entrelinha 1,25 em, largura ≤ 11 u) |
| Selo "ilustrativo" | canto inferior esquerdo, ancorado em (−6,61; −3,5) | cenas 2 e 3 (Inter 26, `TEXT_DIM`; 0,86 u de largura, não toca R-CAP: a legenda mais larga do EP01 tem 8,3 u) |

A linha mais antiga fica em cima ao longo de todo o episódio: lane *i* tem
centro y = 2,025 − 0,75·*i* (L0 = 2,025; L1 = 1,275; L2 = 0,525;
L3 = −0,225) sempre que o diagrama de estágios está na tela.

### 0.1 Vista do pipeline (cenas 4 e 5)

Quatro `StageBlock` e uma `InstructionQueue` compacta, mesma altura
(3,0 u, y ∈ [−0,6; 2,4]), intervalos de 0,4 u com seta de barramento
(4 px, `TEXT_DIM`) da esquerda para a direita:

| Coluna | x | Largura | Interior | Rótulo (Inter Medium 30, `TEXT`, centrado 0,25 u acima) | Cor |
| --- | --- | --- | --- | --- | --- |
| Fetch | [−6,2; −3,8] | 2,4 | 4 lanes (0,6 u de altura, 0,15 u de intervalo, contorno `GRID` 2 px) | "Fetch" | `ST_FETCH` |
| Fila | [−3,4; −1,8] | 1,6 | 8 células (0,356 u), entrada mais antiga (*head*) **em cima** | "Fila" | `ST_QUEUE` |
| Decode/Issue | [−1,4; 1,0] | 2,4 | 4 lanes | "Decode/Issue" | `ST_ISSUE` |
| Execute | [1,4; 3,8] | 2,4 | 4 lanes | "Execute" | `ST_EXEC` |
| Memory/Writeback | [4,2; 6,6] | 2,4 | 4 lanes | "Memory/Writeback" | `ST_MEMWB` |

- Rótulos de lane "L0"…"L3" (mono 26, `TEXT_DIM`) à esquerda do Fetch,
  x = −6,45, alinhados aos centros de lane.
- Bloco **inativo**: preenchimento `SURFACE`, borda 3 px na cor do estágio.
  **Ativo**: preenchimento `SURFACE_2` + borda com brilho (`stroke_opacity` 1 e
  contorno externo de 6 px a 25%). No máximo **um** bloco ativo por vez
  no EP01, mais a janela (cena 5) — nunca mais de 3 destaques.
- A Fila **não** é um estágio: é desenhada como coluna de células, mais
  estreita, sem lanes (no texto: "4 estágios"). A ordem das células é
  lógica (head em cima), não o índice físico do buffer circular; os
  ponteiros head/tail só aparecem do EP02 em diante.

### 0.2 Tokens de instrução (`InstrToken`)

| Modo | Geometria | Texto | Onde |
| --- | --- | --- | --- |
| neutro | pílula 1,6 × 0,5 u, contorno `TEXT` 2 px, preenchimento `SURFACE_2` | mono 30 `TEXT` ("addi x1") | cenas 2–3 (CPU genérica: **sem** cor de estágio) |
| lane | pílula 1,4 × 0,5 u, contorno 2 px na cor do estágio, preenchimento 20% da mesma cor | mono 30 `TEXT` ("addi x1") | cena 5 em Fetch/Execute/Memory/Writeback |
| célula | retângulo 1,4 × 0,30 u, mesmas cores | mono 26 `TEXT` | cena 5 dentro da Fila |
| completo | pílula 2,1 × 0,5 u | mono 30 `TEXT` ("add x5,x1,x2") | cena 6 |
| fantasma | mesma geometria do modo do lugar, **só contorno** `TEXT_DIM` 2 px a 30%, sem texto | — | outras instruções de T1 presentes no ciclo (não são o foco) |

`ValueTag` (resultado em EX): chip 0,5 × 0,4 u, `SURFACE_2`, contorno
`GRID` 2 px, número mono 30 `SIG_DATA`, 0,15 u à direita do token, dentro
da lane. Ícones (✓, cadeado, forma de onda) são **vetoriais** (polilinhas),
não glifos de fonte.

### 0.3 Elementos persistentes

| Elemento | Forma | Vida |
| --- | --- | --- |
| `PipelineMiniMap` | 5 caixas em linha a partir de x = −6,61, y = 3,2: altura 0,4 u (a da Fila: 0,28 u), largura = rótulo + 0,3 u, intervalo 0,12 u; rótulos Inter 26 `TEXT` "Fetch · Fila · Decode/Issue · Execute · Mem/WB"; borda 2 px + preenchimento 20% da cor do estágio | nasce no fim da cena 4; na cena 8 vai ao centro. No EP01 (visão geral) as 5 caixas ficam acesas; não acompanham os ticks |
| `ClockIndicator` | forma de onda (2 períodos, 0,6 × 0,25 u, `TEXT_DIM` 2 px) + "ciclo N" (mono 30 `TEXT`), alinhado à direita em x = 6,61, y = 3,2 | só nas cenas de traço 5 e 6 |
| Contador genérico | "ciclos: N" (mono 30 `TEXT`) **sob** o bloco CPU, sem forma de onda e fora de R-TOP | só nas cenas ilustrativas 2 e 3 |

## 1. Linha do tempo (absoluta)

Durações das cenas iguais às do roteiro: 4 + 10 + 12 + 18 + 18 + 12 + 11 + 5 = **90 s**.
"Plenamente visível" = do fim do FadeIn ao início do FadeOut; é essa a
medida comparada com `max(2 s, palavras/3)` (tabela em
[AUDIT_G3_EP01.md §C](../../AUDIT_G3_EP01.md#c-revisão-dos-textos)).
Cada evento novo está a ≥ 1,5 s do anterior (a entrada de cena conta como
transição; grupos rápidos ≤ 2 s contam como um evento; um movimento que
**repete** o padrão já mostrado não é evento novo — visual-style §7).

### Cena 1 — Abertura (00:00–00:04)

- **Estado inicial:** quadro vazio (`BG`). **Natureza:** abertura.
- **Composição:** versão vetorial simplificada do logotipo
  ([`docs/assets/rain-v-logo.png`](../../assets/rain-v-logo.png), só como
  referência): chip = quadrado arredondado 1,8 u (raio 0,25, contorno
  `BRAND_BLUE` 6 px) centrado em (0; 1,1); três gotas `BRAND_CYAN` em
  x = −0,45, 0, 0,45 (a do meio mais alta, como no logotipo); "V" dentro do
  chip: dois traços `BRAND_BLUE` e a barra paralela `BRAND_CYAN`. Título
  "RAIN-V" (Inter Bold 72; "RAIN-" em `TEXT`, "V" em `BRAND_BLUE`) em
  y = −0,9; subtítulo "EP 01 · Quatro instruções por ciclo" (Inter SemiBold
  48, `TEXT`) em y = −1,8. O grafite do logotipo não é usado (invisível
  sobre `BG`).

| t (s) | Evento | Duração |
| --- | --- | --- |
| 0,00 | gotas caem de y = 4,6 até o topo do chip, com início escalonado de 0,15 s (aceleração `rush_into`) | 0,7 cada; termina 1,0 |
| 0,85 | ao tocar, cada gota vira uma trilha `BRAND_CYAN` 4 px que entra no chip (`Create`) e o "V" aparece (FadeIn + escala 0,95→1); contorno do chip desenhado junto | 0,5 |
| 1,00 | título e subtítulo: FadeIn (grupo) | 0,4 |
| 1,40–3,50 | pausa: tudo legível (subtítulo: 6 palavras, mínimo 2,0 s; em tela 2,1 s) | 2,1 |
| 3,50 | FadeOut de tudo | 0,5 |

- **Estado final:** `BG` vazio.
- **Aceitação:** gotas, chip e "V" só em `BRAND_*`; título legível ≥ 2,0 s;
  nenhum elemento fora da área útil.

### Cena 2 — Uma instrução por vez (00:04–00:14) · ilustrativa

- **Composição:** à esquerda, "programa": 4 linhas mono 30 `TEXT`
  `addi x1, x0, 1` … `addi x4, x0, 4`, alinhadas à esquerda em x = −6,2, y = 1,2 / 0,6 / 0,0 / −0,6.
  No centro, bloco "CPU": retângulo arredondado 3,6 × 1,2 u centrado em
  (0,4; 0,3), borda `TEXT_DIM` 3 px, preenchimento `SURFACE`, uma lane
  interna (3,4 × 0,6, contorno `GRID`); rótulo "CPU" (Inter Medium 30) acima.
  À direita, coluna de saída x ∈ [3,6; 6,2] com 4 vagas nas mesmas alturas
  do programa. Contador genérico "ciclos: 0" em (0,4; −0,8). Selo
  "ilustrativo". Tokens no modo **neutro** (sem cor de estágio).
- **Estado inicial:** `BG` vazio.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 4,00 | entrada do grupo: programa, CPU + rótulo, contador "ciclos: 0", selo | 0,5 |
| 4,50 | token `addi x1` nasce sobre a linha 1 (a linha passa a `TEXT_DIM`), entra na lane (0,5), atravessa (0,5), sai para a vaga 1 (0,5); ao sair, contador → "ciclos: 1" (troca de número 0,3) | 1,5 |
| 6,00 | `addi x2`, igual (contador → 2) — repetição | 1,5 |
| 7,50 | `addi x3` (→ 3) + **legenda** "Uma CPU escalar conclui no máximo 1 instrução por ciclo." (FadeIn 0,4) | 1,5 |
| 9,00 | `addi x4` (→ 4) — repetição | 1,5 |
| 10,50–13,50 | pausa: 4 tokens concluídos à direita, "ciclos: 4" | 3,0 |
| 13,50 | FadeOut da legenda | 0,5 |

- **Estado final:** programa esmaecido, CPU, 4 tokens na coluna de saída,
  "ciclos: 4", selo.
- **Aceitação:** um token por vez dentro da CPU; o contador muda só quando
  um token sai; nada em R-TOP (o canto do relógio fica livre); legenda
  ≥ 3,3 s plenamente visível (tem 5,6 s).

### Cena 3 — Quatro lanes (00:14–00:26) · ilustrativa

- **Composição:** mesma da cena 2; a CPU vira `LaneStack(4)` de 3,6 × 3,0 u
  centrada em (0,4; 0,3) com rótulos "L0"…"L3" (mono 26 `TEXT_DIM`) à
  esquerda, em x = −1,6. Tokens neutros aguardam à esquerda da entrada de
  cada lane (x = −2,4).
- **Estado inicial:** estado final da cena 2.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 14,00 | os 4 tokens voltam da saída às linhas do programa; contador → "ciclos: 0" | 0,6 |
| 14,60 | `ReplacementTransform` CPU → `LaneStack(4)` (o rótulo "CPU" permanece acima); ao mesmo tempo cada token vai para a entrada da sua lane (L0 = `addi x1` … L3 = `addi x4`); contador desce para (0,4; −1,6) | 1,0 |
| 16,10 | **legenda 1** "O RAIN-V é superescalar 4-wide: até 4 instruções por ciclo." | 0,4 |
| 17,60 | os 4 tokens atravessam **juntos** e saem para a coluna de saída (alinhados às lanes); contador → "ciclos: 1" ao saírem | 1,5 |
| 21,10 | **legenda 2** "L0 é sempre a mais antiga." + rótulo "L0" passa a `TEXT`, token `addi x1` e linha 1 do programa recebem pulso (escala 1→1,06→1) | 0,6 |
| 21,10–25,50 | pausa | 4,4 |
| 25,50 | FadeOut de tudo | 0,5 |

- **Estado final:** `BG` vazio.
- **Aceitação:** L0 em cima; os 4 tokens se movem com o mesmo início e fim;
  "ciclos: 1" depois de "ciclos: 4" (contraste visível em sequência);
  legenda 1 ≥ 3,3 s plenamente visível (tem 9,0 s), legenda 2 ≥ 2,0 s (tem 4,0 s).

### Cena 4 — O pipeline (00:26–00:44) · estrutural

- **Composição:** vista do pipeline (§0.1) construída da esquerda para a
  direita. Legenda de cada bloco em R-MID, centrada sob o bloco, Inter 30
  `TEXT`, até 2 linhas (quebras fixas abaixo); larguras medidas ≤ 2,05 u
  (cabem nas colunas de 2,4 u; "guarda até 8" = 1,30 u na coluna de 1,6 u).
- **Estado inicial:** `BG` vazio. Sem relógio (cena estrutural).

| t (s) | Evento | Duração |
| --- | --- | --- |
| 26,00 | Fetch: FadeIn + escala 0,95→1, rótulo, lanes, rótulos L0–L3; bloco **ativo**; legenda "busca 4 instruções" | 0,5 |
| 29,00 | seta Fetch→Fila (`Create` 0,4) + Fila (8 células) ativa; Fetch volta a inativo; legenda anterior → 30%; legenda "guarda até 8" | 0,5 |
| 32,00 | seta + Decode/Issue; legenda "decodifica e decide / quem pode ir" | 0,5 |
| 35,00 | seta + Execute; legenda "calcula e resolve / desvios" | 0,5 |
| 38,00 | seta + Memory/Writeback; legenda "acessa memória e / grava registradores" | 0,5 |
| 41,00 | FadeOut das 5 legendas; todos os blocos inativos (diagrama completo, nítido) | 0,5 |
| 42,50 | uma **cópia** do diagrama encolhe até o `PipelineMiniMap` (R-TOP, esquerda); o diagrama original permanece | 1,0 |
| 43,50–44,00 | pausa | 0,5 |

- **Estado final:** diagrama completo inativo + mini-mapa.
- **Aceitação:** em qualquer quadro, só 1 legenda de bloco a 100%; cada
  legenda plenamente visível por 2,5 s (mínimo 2,0); 4 blocos de estágio e a Fila
  visivelmente diferente (células, mais estreita); cores = §2.2 do
  visual-style.

### Cena 5 — Quatro aposentadorias no mesmo ciclo (00:44–01:02) · traço T1, ciclos 0–4

- **Composição:** vista do pipeline (§0.1) em tamanho cheio, mini-mapa,
  `ClockIndicator`. Em R-MID: `RegisterFile` horizontal em x ∈ [−6,2; −2,6]
  (cabeçalho "x1 x2 x3 x4" mono 26 `TEXT_DIM`; valores mono 30 `TEXT`;
  células 0,9 × 0,5 u); `BitMask` em x ∈ [−2,2; 0,8] (nome `retire_valid`
  mono 26 `TEXT_DIM` acima, 4 células de bit de 0,45 u com a lane 3 à
  esquerda, "L3…L0" Inter 26 `TEXT_DIM` abaixo); `VerilogPanel` em
  x ∈ [1,4; 6,6] (cabeçalho `central_processing_unit.v:293-294` mono 26
  `TEXT_DIM`, 2 linhas mono 30).
- **Dados** (`t1_canonical.json`; todos conferidos com reference-traces):

| Ciclo | Fetch | Fila (head em cima) | Execute | Memory/Writeback | Banco (x1–x4) |
| --- | --- | --- | --- | --- | --- |
| 0 | 4 `addi` (00–0C) | vazia | — | — | 0 0 0 0 (reset) |
| 1 | 4 fantasmas (10–1C) | 4 `addi` = janela | — | — | 0 0 0 0 |
| 2 | 4 fantasmas (20–2C) | 4 fantasmas (10–1C) | 4 `addi` → 1, 2, 3, 4 | — | 0 0 0 0 |
| 3 | vazio (parado) | 7 fantasmas (14–2C) | 1 fantasma em L0 (10) | 4 `addi`; `retire_valid = 1111` | 0 0 0 0 |
| 4 | vazio (parado) | 6 fantasmas (18–2C) | 1 fantasma em L0 (14) | 1 fantasma em L0 (10) | **1 2 3 4** |

| t (s) | Evento | Duração |
| --- | --- | --- |
| 44,00 | entrada: `ClockIndicator` "ciclo 0"; `RegisterFile` com 0 0 0 0; `BitMask` `retire_valid` 0000 | 0,6 |
| 44,60 | **c0**: 4 tokens `addi x1`…`addi x4` (modo lane, `ST_FETCH`) surgem nas lanes de Fetch; Fetch ativo | 0,5 |
| 46,40 | **tick → ciclo 1** (M7): tokens vão para as células 0–3 da Fila (modo célula, `ST_QUEUE`); 4 fantasmas surgem em Fetch; Fila ativa, Fetch inativo | 0,7 |
| 47,90 | contorno da **janela** (`ST_QUEUE` 4 px) em volta das células 0–3 + rótulo "Janela" (Inter 26 `ST_QUEUE`) logo abaixo do contorno; Decode/Issue ativo | 0,5 |
| 49,40 | **tick → ciclo 2**: `addi` saem da janela, atravessam Decode/Issue e entram nas lanes de Execute (modo lane, `ST_EXEC`); fantasmas avançam (Fetch → células 0–3) e 4 novos fantasmas surgem em Fetch; Execute ativo | 0,7 |
| 50,90 | resultados (combinacionais, entre ticks): `ValueTag` 1, 2, 3, 4 surgem L0→L3 (intervalo 0,1) | 0,6 |
| 52,40 | **tick → ciclo 3**: `addi` (com valores) → Memory/Writeback (`ST_MEMWB`); fantasma 10 → Execute L0; Fila com 7 fantasmas; Fetch vazio; rótulo "Janela" sai | 0,7 |
| 53,90 | `retire_valid` 0000 → **1111** (as 4 células acendem juntas em `SIG_OK` com "1") + **legenda 1** "Ciclo 3: as quatro instruções terminam juntas."; Memory/Writeback ativo | 0,4 |
| 55,90 | `VerilogPanel` (FadeIn 0,5) e, em seguida, faixa de destaque da linha 293 (`ST_MEMWB` 15%, entra da esquerda, 0,4) | 0,9 |
| 57,90 | **tick → ciclo 4**: os 4 `addi` descem de Memory/Writeback até as células x1–x4 e se dissolvem (0,7); células piscam `ST_MEMWB` (0,15) e mostram 1 2 3 4; `BitMask` sai (descrevia o ciclo 3); fantasmas assumem o estado do ciclo 4; **legenda 2** "Terminar = aposentar: o resultado vira estado da CPU." | 0,7 |
| 57,90–61,50 | pausa | 3,6 |
| 61,50 | FadeOut de tudo, exceto mini-mapa e `ClockIndicator` | 0,5 |

- **Estado final:** mini-mapa + "ciclo 4".
- **Aceitação:** os resultados aparecem só no ciclo 2 e **entre** ticks; o
  banco muda só no tick que encerra o ciclo 3 (relógio passa a 4) — nunca
  antes; `retire_valid = 1111` só enquanto o relógio mostra 3; cada
  fantasma corresponde a uma instrução real do ciclo mostrado (tabela
  acima); painel de código visível só com Memory/Writeback destacado;
  ≤ 3 destaques (MW ativo + máscara/banco + linha de código).

### Cena 6 — Em ordem, sempre (01:02–01:14) · traço T1, ciclos 2–3

- **Composição (aproximação na janela):** "Janela" (contorno `ST_QUEUE`
  4 px, rótulo Inter 26 `ST_QUEUE` acima) em x ∈ [−4,7; −1,5] com 4 tokens
  completos (`ST_QUEUE` 20%) nas alturas de lane; rótulos L0–L3 em
  x = −5,1; Decode/Issue em x ∈ [−0,9; 1,5] (ativo); Execute em
  x ∈ [2,3; 4,7] (inativo) com 4 **fantasmas** (os `addi`, em EX no ciclo 2);
  setas de barramento entre eles.
- **Dados (ciclo 2):** L0 `add x5,x1,x2`, L1 `add x6,x5,x3`, L2
  `add x7,x6,x4`, L3 `beq x0,x0,0x24`; `raw_group = 0110`;
  `issue_valid = 0001`. **Ciclo 3:** janela `add x6`, `add x7`, `beq`,
  fantasma (0x20); Execute L0 = `add x5`.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 62,00 | FadeIn da composição; relógio salta 4 → "ciclo 2" (M8: troca cruzada sem tique) | 0,6 |
| 63,50 | dependência: os dois "x5" (destino em L0, fonte em L1) mudam para `SIG_STALL` (0,3); seta curva sólida `SIG_STALL` 3 px do "x5" de L0 ao "x5" de L1 (`Create` 0,8) | 1,1 |
| 65,00 | decisão (grupo ≤ 2 s): ✓ `SIG_OK` na lane L0 de Decode/Issue (0,3); cadeado `SIG_STALL` na lane L1 + tremor do token L1 (M4, 0,6); tokens L2–L3 a 30% e "esperam" (Inter 30 `TEXT_DIM`) nas lanes L2–L3 de Decode/Issue (0,4) + **legenda 1** "Se uma instrução precisa esperar, as seguintes esperam também." | 1,3 |
| 68,00 | **tick → ciclo 3**: `add x5` vai da janela à lane L0 de Execute (`ST_EXEC`); fantasmas de Execute saem pela direita (FadeOut); `add x6`, `add x7`, `beq` sobem uma lane, em ordem, e voltam a 100%; fantasma (0x20) entra em L3; ✓, cadeado, "esperam", seta e cores de "x5" saem (0,3); Execute ativo; **legenda 2** "Sem ultrapassagens: isso é execução em ordem (in-order)." | 0,7 |
| 68,00–73,50 | pausa | 5,5 |
| 73,50 | FadeOut de tudo, exceto mini-mapa; `ClockIndicator` sai | 0,5 |

- **Estado final:** só o mini-mapa.
- **Aceitação:** no ciclo 2 nenhum token se move (decisão = ícones); só L0
  vai para Execute e só no tick; nenhum token troca de posição relativa;
  L3 (`beq`, sem dependência) espera mesmo assim; a dependência de L2 (x6)
  existe no traço (`raw_group` bit 2) mas não é desenhada — simplificação
  aceita, o rótulo "esperam" continua verdadeiro.

### Cena 7 — IPC depende do programa (01:14–01:25) · dados T4

- **Composição:** gráfico em R-MAIN: eixo horizontal x ∈ [−2,8; 5,2]
  (2,0 u por unidade de IPC) em y = −0,6, marcas "0"…"4" (mono 26
  `TEXT_DIM`); linha vertical tracejada (`TEXT_DIM` 2 px) em IPC = 4 com
  "máximo teórico" (Inter 26 `TEXT_DIM`) acima; barras de 0,6 u de altura
  em y = 1,2 (`independent`) e y = 0,2 (`raw_chain`), preenchimento
  `BRAND_CYAN` 80%; nomes dos programas mono 30 `TEXT`, alinhados à direita
  em x = −3,1; valores mono 30 `TEXT` 0,15 u após o fim da barra. Rodapé
  (Inter 26 `TEXT_DIM`, centrado) em y = −2,45. Sem relógio.

| t (s) | Evento | Duração |
| --- | --- | --- |
| 74,00 | entrada: eixo, marcas, linha do máximo, nomes, rodapé | 0,6 |
| 74,60 | **legenda 1** "IPC = instruções concluídas por ciclo. O máximo do RAIN-V é 4." | 0,4 |
| 76,10 | barra `independent` cresce de 0 a 3,73; "3,73" aparece ao fim | 1,0 + 0,3 |
| 77,60 | barra `raw_chain` cresce até 0,99; "0,99" | 1,0 + 0,3 |
| 79,10 | **legenda 2** "Instruções independentes: 3,73 · Cadeia de dependências: 0,99" | 0,4 |
| 79,10–84,50 | pausa | 5,4 |
| 84,50 | FadeOut do gráfico, legendas e rodapé | 0,5 |

- **Aceitação:** comprimentos proporcionais (3,73/4 e 0,99/4 do eixo);
  vírgula decimal; rodapé presente durante toda a cena.

### Cena 8 — Encerramento (01:25–01:30)

| t (s) | Evento | Duração |
| --- | --- | --- |
| 85,00 | mini-mapa vai ao centro (y = −0,3) com escala 2,5; "4 lanes · 4 estágios · sempre em ordem" (Inter SemiBold 48 `TEXT`) em y = 1,2 | 0,5 |
| 86,50 | "Próximo: Fetch — buscar 4 e prever o caminho" (Inter 36 `TEXT`) em y = −1,8 + pulso na caixa Fetch do mini-mapa | 0,4 |
| 86,90–89,70 | pausa (2,8 s ≥ 2,67) | 2,8 |
| 89,70 | FadeOut para `BG` | 0,3 |

## 2. Continuidade

| Item | Regra no EP01 |
| --- | --- |
| Ordem das lanes | L0 em cima em todas as cenas com lanes (2–6) |
| Cores de estágio | só a partir da cena 4; cenas 2–3 usam tokens neutros (a CPU genérica não tem estágios) |
| Identidade dos tokens | os mesmos 4 `addi` das cenas 2–3 reaparecem na cena 5 (agora com cor de estágio) |
| Diagrama | o da cena 4 permanece na cena 5 sem reposicionar; o mini-mapa nasce dele |
| Relógio | só nas cenas de traço (5–6); ilustrativas usam "ciclos: N"; salto 4→2 entre 5 e 6 sinalizado (M8) |
| Tempo representado | movimento de estágio só no tick; valores combinacionais entre ticks; banco atualizado no tick que encerra o ciclo |

## 3. Aceitação global (para o G4)

- Soma 90 s; cada cena ± 1 s dos tempos acima; vídeo 87–93 s.
- Textos idênticos ao roteiro (inclui rótulos listados em "Texto na tela").
- Contact sheet a 854×480: todo texto legível; ≤ 3 destaques; ≤ 2 linhas
  em R-CAP; nada fora da área útil.
- Nenhum valor exibido sem origem em `t1_canonical.json` ou na seção F do
  roteiro.
