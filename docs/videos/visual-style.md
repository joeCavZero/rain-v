# Identidade visual da série RAIN-V

Regras obrigatórias para todos os episódios. Valores em pixels referem-se ao
quadro final **1920 × 1080**. No Manim (quadro padrão de 14,22 × 8 unidades),
**1 unidade ≈ 135 px**.

## 1. Princípios

1. **Clareza antes de estética.** Cada quadro responde a uma pergunta; se
   não responde, sai.
2. **Poucos elementos simultâneos.** No máximo **3 blocos em destaque** e
   **2 linhas de texto explicativo** ao mesmo tempo. O resto fica em 30% de
   opacidade ou sai de cena.
3. **Movimento com significado.** Tudo que se move representa dado ou
   controle se movendo no hardware. Nada se move "para enfeitar".
4. **Três níveis sempre ligados**: instrução RISC-V → comportamento
   arquitetural → trecho de Verilog. Quando um trecho de Verilog aparece, o
   bloco do diagrama correspondente está visível e destacado.
5. **O texto na tela carrega a explicação**: cada episódio continua
   compreensível sem som. Ritmo de leitura: **≥ 1 s por 3 palavras**, mínimo
   2 s por legenda. A narração é **opcional e complementar** (decisão do
   responsável, 2026-12-04; o EP01 é o primeiro a tê-la, G4 pendente): não
   substitui nem altera legendas, nunca comenta um evento antes de ele
   aparecer e segue [`videos/audio/README.md`](../../videos/audio/README.md).
   Roteiros sem narração continuam válidos.

## 2. Paleta

Derivada do logotipo ([`docs/assets/rain-v-logo.png`](../assets/rain-v-logo.png)):
azul royal, ciano "gota" e grafite.

### 2.1 Base

| Token | Hex | Uso |
| --- | --- | --- |
| `BG` | `#0B1020` | fundo (azul-noite) |
| `SURFACE` | `#141B2E` | preenchimento de blocos inativos |
| `SURFACE_2` | `#1C2540` | blocos ativos, painéis de código |
| `GRID` | `#24304D` | grade de pipeline, divisórias |
| `TEXT` | `#E6EDF7` | texto principal |
| `TEXT_DIM` | `#8A97B0` | legendas secundárias, rótulos de bits |
| `BRAND_BLUE` | `#2F6BFF` | marca, títulos, logotipo |
| `BRAND_CYAN` | `#18C8E8` | marca, gotas, transições; barras de gráficos de desempenho (EP01, decisão G3) |

### 2.2 Estágios (mesma cor em **todos** os episódios)

| Estágio | Token | Hex | Rótulo na tela |
| --- | --- | --- | --- |
| IF | `ST_FETCH` | `#22D3EE` (ciano) | **Fetch** |
| Fila / janela | `ST_QUEUE` | `#60A5FA` (azul) | **Fila** / **Janela** |
| ID/IS | `ST_ISSUE` | `#A78BFA` (violeta) | **Decode/Issue** |
| EX | `ST_EXEC` | `#FB923C` (laranja) | **Execute** |
| MEM/WB | `ST_MEMWB` | `#34D399` (verde) | **Memory/Writeback** |

### 2.3 Semântica

| Token | Hex | Significado | Reforço não-cromático |
| --- | --- | --- | --- |
| `SIG_FORWARD` | `#FACC15` (amarelo) | caminho de forwarding | seta **tracejada** com pulso |
| `SIG_STALL` | `#F87171` (vermelho) | stall, hazard, bloqueio | ícone de cadeado / barra "‖" |
| `SIG_BRANCH` | `#F472B6` (rosa) | predição, desvio, redirect | seta curva; ícone "↷" |
| `SIG_KILL` | `#64748B` (cinza) | instrução anulada / bolha | token esmaecido + "✕" |
| `SIG_OK` | `#34D399` | acerto, aposentadoria | "✓" |
| `SIG_DATA` | `#E6EDF7` | valor de dado em trânsito | número em fonte mono |

Regra de acessibilidade: **nenhuma informação depende só da cor**. Cada cor
semântica tem forma, ícone ou rótulo associado. Contraste mínimo de texto
sobre `BG`: 4,5:1. Razões medidas (WCAG 2) sobre `#0B1020`: `TEXT` 16,1 ·
`TEXT_DIM` 6,4 · `BRAND_CYAN` 9,4 · `ST_FETCH` 10,5 · `ST_QUEUE` 7,5 ·
`ST_ISSUE` 7,0 · `ST_EXEC` 8,4 · `ST_MEMWB` 9,9 · `SIG_FORWARD` 12,4 ·
`SIG_STALL` 6,8 · `SIG_BRANCH` 7,2 · **`BRAND_BLUE` 4,2** · **`SIG_KILL` 4,0**.
`BRAND_BLUE` só em texto ≥ 48 px (títulos; limite 3:1 para texto grande);
`SIG_KILL` só em preenchimentos, contornos e no "✕" — texto de token anulado
usa `TEXT_DIM`.

## 3. Tipografia

| Uso | Fonte | Tamanho (px @1080p) | Peso |
| --- | --- | --- | --- |
| Título de episódio | Inter (fallback: sans-serif do sistema) | 72 | Bold |
| Título de cena | Inter | 48 | SemiBold |
| Texto explicativo | Inter | 36 | Regular |
| Rótulos de bloco | Inter | 30 | Medium |
| Código Verilog / Assembly | JetBrains Mono (fallback: DejaVu Sans Mono) | 30 (mín. 26) | Regular |
| Valores, bits, PCs | JetBrains Mono | 30 | Medium |
| Mínimo absoluto | — | **26** | — |

- **Tamanho em px = corpo (em) da fonte**, como em CSS. No Manim
  Community, `Text(font_size=f)` tem corpo de f/72 unidades, logo
  `f = px / 1,875` (36 px → `font_size=19.2`). Use sempre
  `rainv.theme.font_size(px)`; espessuras de linha: `rainv.theme.stroke(px)`
  (`stroke_width` 1 = 1,35 px @1080p). (Decisão G3.)
- **Fontes instaladas (verificado em 2026-12-04):** Inter 4.0 (OFL,
  pacote `fonts-inter`) e **JetBrains Mono 2.304** (SIL OFL 1.1, licença
  embutida nos `.ttf`; instalada no usuário em `~/.local/share/fonts/`,
  ver [`videos/README.md`](../../videos/README.md#fontes)). O fallback
  **DejaVu Sans Mono** (mesmo avanço de 0,60 em) só é aceito em prévias;
  `produce.py render` recusa o render final com fonte substituta. Arquivos
  de fonte não são versionados. `python -m rainv.fonts` informa a fonte
  efetivamente usada — a troca nunca é silenciosa.
- Texto explicativo: no máximo **12 palavras por linha**, 2 linhas.
- Português brasileiro; termos convencionais em inglês: Fetch, Decode,
  Issue, Execute, Forwarding, Writeback, stall, flush, lane, pipeline, BTB.
- Nomes de sinais e módulos **sempre em mono**, exatamente como no RTL
  (`issue_valid`, `kill_mask`).
- Números: PCs em hexadecimal com `0x` (`0x1C`); registradores `x5`;
  máscaras de 4 bits com a **lane 3 à esquerda** e rótulo "L3…L0" na
  primeira aparição de cada episódio.
- Legendas com várias linhas: aparecem na ordem do roteiro, sincronizadas
  com o evento que descrevem; no máximo 2 visíveis
  ([storyboard-template.md, regra 9](storyboard-template.md#regras-de-preenchimento)).
- Cena ilustrativa (não reproduz um traço): selo "ilustrativo" em 26 px
  `TEXT_DIM` no canto inferior esquerdo enquanto ela durar.

## 4. Componentes visuais padronizados

| Componente | Forma | Detalhes |
| --- | --- | --- |
| **Bloco de estágio** | retângulo arredondado (raio 0,12 u), borda 3 px na cor do estágio, preenchimento `SURFACE` | rótulo acima; ativo = preenchimento `SURFACE_2` + brilho da borda |
| **Token de instrução** | pílula 2,4 × 0,5 u, preenchimento 20% da cor do estágio atual, texto mono | conteúdo: `0x14 add x6,x5,x3` ou abreviado `add x6` quando pequeno; muda de cor ao mudar de estágio. Modos (G3): **neutro** (contorno `TEXT`, preenchimento `SURFACE_2`) em cenas ilustrativas sem estágios; **célula** (altura 0,30 u, mono 26) dentro da fila; **fantasma** (só contorno `TEXT_DIM` a 30%, sem texto) para instruções reais do ciclo que não são o foco — nunca para inventar ocupação |
| **Lane** | 4 faixas horizontais paralelas dentro de um estágio, rotuladas L0–L3 de cima para baixo | L0 (mais antiga) **sempre em cima** |
| **Banco de registradores** | tabela 2 colunas (`xN`, valor), mostrar só os registradores relevantes | célula escrita pisca em `ST_MEMWB` |
| **ALU** | trapézio clássico com entalhe, rótulo da operação no centro | entradas A (topo) e B (base) à esquerda, saída à direita |
| **Memória** | grade de palavras com endereço à esquerda | byte escrito destacado individualmente |
| **Fila** | 8 caixas em linha, ponteiros `head`/`tail` como triângulos | janela = 4 caixas a partir de `head` com contorno `ST_QUEUE`. Na vista do pipeline (lanes na horizontal), a fila é uma **coluna** de 8 células com a mais antiga em cima e sem lanes — não é um estágio; ponteiros só quando o episódio explica o buffer circular (EP02+) |
| **Barramento de dados** | linha 4 px `TEXT_DIM`; ativo = `SIG_DATA` | valor viaja como etiqueta mono sobre a linha |
| **Sinal de controle** | linha 2 px tracejada fina, cor semântica | rótulo do sinal em mono, 26 px |
| **Painel de código** | `SURFACE_2`, borda `GRID`, cantos 0,1 u, até 10 linhas (6–10 típico; trecho menor quando o roteiro aprovado o define, ex.: EP01 cena 5, 2 linhas) | linha relevante com faixa de destaque 15% da cor do estágio; demais linhas 50% de opacidade; nome do arquivo e linhas no topo (`issue_unit.v:24-33`) |
| **Relógio** | ícone de forma de onda + "ciclo N" no canto superior direito | avança com um "tique" a cada borda; só em cenas de traço. Cena ilustrativa: contador genérico "ciclos: N" (contagem), fora do canto do relógio e sem forma de onda |
| **Ícones** | ✓, ✕, cadeado, "‖", "↷", forma de onda | desenhados como vetores (polilinhas), não como glifos de fonte |
| **Diagrama de pipeline** | grade ciclos (colunas) × instruções (linhas); células coloridas por estágio | bolha = célula vazia com contorno tracejado; anulada = cinza com ✕ |

## 5. Layout de tela

```text
┌──────────────────────────────────────────────────────────────┐
│ [EP 03 · Decode/Issue]                      ⏱ ciclo 2        │ ← faixa superior (0,6 u)
│                                                              │
│                ÁREA PRINCIPAL (diagrama)                     │
│                   ~70% da altura                             │
│                                                              │
│ ┌──────────────────────────┐  ┌──────────────────────────┐   │
│ │ instrução / assembly     │  │ trecho Verilog (opcional)│   │ ← faixa inferior
│ └──────────────────────────┘  └──────────────────────────┘   │
│        Texto explicativo (máx. 2 linhas, centralizado)       │
└──────────────────────────────────────────────────────────────┘
```

- Margem de segurança: **0,5 u** (≈ 68 px) em todas as bordas.
- Regiões (y em unidades, origem no centro; decisão G3, usadas a partir do
  EP01): **R-TOP** [2,9; 3,5] mini-mapa à esquerda e relógio à direita ·
  **R-MAIN** [−0,75; 2,85] diagrama · **R-MID** [−2,6; −0,9] painéis
  (banco, máscaras, código, legendas de bloco, rodapé) · **R-CAP**
  [−3,5; −2,75] texto explicativo, até 2 linhas centradas, largura ≤ 11 u.
  O selo "ilustrativo" fica ancorado em (−6,61; −3,5).
- O painel de código aparece à direita **ou** ocupa a metade inferior; nunca
  cobre o bloco que explica.

## 6. Mapa de estágios persistente

Em todos os episódios aparece, no canto superior esquerdo ou como faixa,
o **mini-mapa do pipeline**: cinco retângulos pequenos `Fetch · Fila ·
Decode/Issue · Execute · Mem/WB` nas cores da §2.2. O estágio do episódio
fica aceso; os demais em 30%. Isso dá continuidade entre os vídeos.

Forma (G3): caixas com rótulo Inter 26 `TEXT` dentro, altura 0,4 u,
largura = rótulo + 0,3 u, intervalo 0,12 u, borda 2 px e preenchimento
20% da cor do estágio; a caixa **Fila** tem altura 0,28 u (não é
estágio). O mini-mapa é navegação: não conta no limite de 3 destaques e
não acompanha os ticks. No EP01 (visão geral) as 5 caixas ficam acesas.

## 7. Movimento e transições

| Situação | Animação | Duração |
| --- | --- | --- |
| Entrada de bloco | `FadeIn` + leve escala 0,95 → 1 | 0,4–0,6 s |
| Instrução avança um estágio | translação do token + troca de cor | 0,6–0,8 s (≈ 1 ciclo) |
| Borda de clock | "tique" do relógio + flash 0,15 s nas bordas dos registradores | 0,3 s |
| Valor viajando por barramento | etiqueta percorre a linha | 0,5–0,8 s |
| Forwarding | seta tracejada amarela desenhada (`Create`) + pulso no destino | 0,8 s |
| Stall | token treme 2× horizontalmente + cadeado vermelho | 0,6 s |
| Flush / kill | tokens afetados ficam cinza, ✕ aparece, depois `FadeOut` | 0,8 s |
| Destaque de linha de código | faixa de cor entra da esquerda | 0,4 s |
| Troca de cena | `FadeOut` do que não continua; o diagrama persistente permanece | 0,5 s |

Proibido: rotações gratuitas, zoom contínuo, partículas, efeitos 3D,
transições "wipe" sem relação com o conteúdo.

Velocidade: no máximo **um evento novo a cada 1,5 s**. Uma lista ou
grupo que entra em sequência rápida (itens a 0,2–0,5 s) conta como **um**
evento se terminar em ≤ 2 s. Ciclos de clock em diagramas animados:
1,2–2 s por ciclo para cenas detalhadas, 0,5 s por ciclo em "time-lapse".

Ritmo (esclarecimentos G3): a entrada de uma cena (até 0,6 s) é
transição, não evento; uma legenda que entra junto com o evento que ela
descreve forma **um** evento; um movimento que **repete** um padrão já
mostrado (2º, 3º, 4º token iguais) não é evento novo. Os 1,2–2 s por
ciclo valem para ciclos sem evento novo; um ciclo pode ficar parado mais
tempo para uma **pausa explicativa** quando nele entra um evento novo
(destaque, legenda, painel), respeitando 1,5 s entre eventos.

**Passagem do clock (obrigatória):** o `ClockIndicator` mostra o ciclo *c*
cujos valores estão na tela. O "tique" representa a borda de subida que
**encerra** *c*: no tique, o indicador passa a *c+1*, tokens trocam de
estágio e registradores/banco/RAM/preditor/BTB recebem os novos valores.
Valores combinacionais (resultado de EX, forwarding, leitura de load,
`kill_mask`, `issue_valid`) aparecem **entre** tiques, nunca no tique.

### 7.1 Convenções de movimento das instruções (G3, todos os episódios)

| # | Situação | Representação | Duração |
| --- | --- | --- | --- |
| M1 | **Entrada de instruções** (Fetch) | tokens surgem nas lanes de Fetch (FadeIn + escala 0,95→1), L0→L3 com intervalo ≤ 0,1 s; num ciclo de traço, só os slots válidos | 0,5 |
| M2 | **Avanço entre estágios** | no tique (M7): translação do token até a lane/célula de destino com troca contínua de cor para o novo estágio; todos os tokens que avançam no mesmo tique andam juntos (mesmo início e fim); ordem relativa nunca muda | 0,6–0,8 |
| M3 | **Execução paralela** | tokens da mesma borda movem-se em bloco; resultados (`ValueTag`) surgem **entre** tiques, L0→L3 com intervalo 0,1 | 0,6 |
| M4 | **Stall** | cadeado `SIG_STALL` na lane que espera + tremor horizontal 2× do token; as lanes seguintes vão a 30% com o rótulo "esperam"; nenhum token se move até o tique | 0,6 |
| M5 | **Flush / kill** | entre tiques (quando `kill_mask`/flush é calculado no traço), os tokens afetados ficam com contorno `SIG_KILL`, ✕ e texto `TEXT_DIM`; no tique que encerra o ciclo eles saem (FadeOut) em vez de avançar | 0,8 |
| M6 | **Conclusão (aposentadoria)** | `retire_valid` acende em `SIG_OK` entre tiques; no tique que encerra o ciclo, o token desce até o banco e se dissolve enquanto a célula do registrador pisca `ST_MEMWB` e mostra o valor | 0,7 |
| M7 | **Passagem de ciclo** | tique: o número do `ClockIndicator` troca (0,3 s), o flanco de subida da forma de onda pisca `BRAND_CYAN` e as bordas dos blocos piscam (0,15 s); M2 e M6 acontecem nesse instante, nunca fora dele | 0,3 |
| M8 | **Salto no traço** (troca de cena para outro ciclo) | o número do relógio troca por FadeOut/FadeIn cruzado, **sem** piscar a forma de onda (não é uma borda) | 0,5 |
| M9 | **Destaque de sinal/dado** | máscara: só os bits que mudam piscam; valor em trânsito: etiqueta mono percorre o barramento (0,5–0,8); linha de código: faixa 15% entra da esquerda (0,4); dependência RAW: os dois nomes de registrador em `SIG_STALL` + seta curva sólida entre eles (0,8) | conforme item |
| M10 | **Instruções fora de foco** | instruções reais do ciclo que não são o assunto aparecem como **fantasmas** (só contorno `TEXT_DIM` a 30%) e seguem o traço normalmente; nunca são omitidas a ponto de o estágio parecer vazio quando não está | — |

Nunca representar uma instrução como concluída (banco atualizado,
`retire_valid` aceso) antes do ciclo indicado no traço.

## 8. Abertura e encerramento padrão

- **Abertura (0–4 s)**: fundo `BG`; três gotas ciano caem, ao tocar a
  base formam o "V" do logotipo; título `RAIN-V` + `EP NN · <título>`.
  Reutilizada em todos os episódios (componente `SeriesIntro`).
- **Encerramento (últimos 4–5 s)**: frase-resumo do episódio, mini-mapa do
  pipeline com o estágio do episódio aceso e "Próximo: <título do próximo
  episódio>". No episódio 07: "Fim da série" + link do repositório (texto
  a definir pelo dono do projeto — ⚠ pendente).
