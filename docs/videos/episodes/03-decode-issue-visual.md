# EP 03 — Especificação visual (G3)

> Roteiro: [03-decode-issue.md](03-decode-issue.md) (G1/G2 aprovados; textos revisados no G3) ·
> Revisão: [AUDIT_G3_EP03.md](../../AUDIT_G3_EP03.md) · Dados:
> `videos/data/t1_decode_issue.json` (T1, RTL `2d61cd6`, tracer `+frontend +decode`) ·
> Implementação: `videos/src/rainv/scenes/ep03_decode_issue.py`, classe `Ep03DecodeIssue` ·
> Narração: [03-decode-issue-narration.md](03-decode-issue-narration.md).
>
> Mesmas convenções do EP01 e do EP02 ([01-overview-visual.md §0](01-overview-visual.md#0-quadro-regiões-e-unidades)):
> 1 u = 135 px; px = corpo da fonte; regiões R-TOP/R-MAIN/R-MID/R-CAP de
> [visual-style.md §5](../visual-style.md#5-layout-de-tela); movimento M1–M10
> de [visual-style.md §7.1](../visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios);
> tempo absoluto em segundos. **Lane 0 em cima** em todas as vistas.

## 0. Quadro, elementos e dados

### 0.1 Regiões no EP03

| Região | y | Conteúdo no EP03 |
| --- | --- | --- |
| R-TOP | [2,9; 3,5] | mini-mapa (Decode/Issue aceso, demais a 30 %) desde a cena 1; `ClockIndicator` à direita nas cenas 2–7 |
| R-MAIN | [−0,75; 2,85] | fila + decoders (cena 2); portas de leitura e banco (cena 3); tabela decodificada, matriz de comparações, colunas de máscara e bloco Execute (cenas 4–6); fila, máscaras e "emitidas por ciclo" (cena 7) |
| R-MID | [−2,6; −0,9] | campos binários (cena 2), painéis Verilog (cenas 2, 3, 5, 6, 7), rótulo auxiliar `pending_block` (cena 6), nota de descarte (cena 7) |
| R-CAP | [−3,5; −2,75] | até 2 linhas (Inter 36 `TEXT`, centradas, largura ≤ 11 u), na ordem do roteiro |

Natureza das cenas: 2 e 4–7 são **traço** (T1, ciclos 1–4); 3 é estrutural
com os endereços de leitura do ciclo 2 (sem valores); 1 e 8 são abertura e
encerramento. Nenhuma cena é ilustrativa (sem selo).

### 0.2 Vista de decisão (cenas 4, 5 e 6)

Todas as linhas ficam nas alturas `layout.lane_y(0…3)` = 2,025 / 1,275 /
0,525 / −0,225 — as mesmas lanes do bloco Execute ao lado: uma lane da
janela e a lane de Execute em que ela entra estão sempre na mesma altura.

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Rótulos "L0"…"L3" | x = −6,4 | mono 26 `TEXT_DIM` |
| `InstrToken` modo `decode` | 2,2 × 0,46 u centrado em x = −5,0 | estágio `ST_ISSUE` (contorno e 20 % de preenchimento), mono 26 |
| `DecodeTable` (campos) | colunas rd / rs1 / rs2 em x = −3,4 / −2,75 / −2,1; célula 0,58 × 0,46 u; cabeçalho mono 26 `TEXT_DIM` em y = 2,62 | `SURFACE`, borda `GRID` 2 px; valor mono 26 `TEXT`; campo não usado "—" `TEXT_DIM` |
| Marca de dependência | célula `rd` do produtor e `rs1`/`rs2` do consumidor | borda `SIG_STALL` 3 px, preenchimento 18 %, texto `SIG_STALL` |
| Seta de dependência | `DataFlowArrow(kind="dependency")` da base da célula `rd` do produtor ao topo da célula lida pelo consumidor, curva 0,6 rad | `SIG_STALL` |
| `CompareMatrix` | colunas "L0" "L1" "L2" (produtora *j*) em x = −1,25 / −0,75 / −0,25; linha = consumidora *l*; só as 6 células *j* < *l* (0,42 u); rodapé "j < l" mono 26 em y = −0,725 | vazia: `GRID`; "=" `SIG_STALL` (borda 3 px, 20 %); "≠" `TEXT_DIM` |
| `MaskColumn` `raw_group` | coluna em x = 0,55, célula 0,42 u na altura de cada lane; cabeçalho mono 26 em y = 2,62; rodapé com a **palavra do RTL** (lane 3 à esquerda) em y = −0,725 e "L3…L0" Inter 26 `TEXT_DIM` logo abaixo | bit 1: `SIG_STALL` 35 %; bit 0: `GRID` |
| `MaskColumn` "prontas" | x = 1,75 (cena 6) | bit 1: `SIG_OK` 35 % |
| `MaskColumn` `issue_valid` | x = 3,0 | bit 1: `SIG_OK` 35 % |
| `PrefixChain` | elos verticais (4 px) entre as células de `issue_valid`; cadeado M4 (0,3 u) 0,42 u à direita da 1ª célula que trava | elo `GRID` → `SIG_OK` quando o anterior passa |
| Bloco Execute | `StageBlock("exec")` em x ∈ [4,0; 6,6], 4 lanes | `ST_EXEC`; o grupo do ciclo anterior fica fora de foco (M10, "fantasma") |
| "pronta, mas espera" | centrado em (−5,0; −0,725) | Inter 26 `SIG_STALL` |

### 0.3 Vistas das cenas 2, 3 e 7

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| `QueueBuffer` (cena 2) | a fila do EP02 (mesma geometria), sem o destino | moldura `ST_QUEUE`; janela = contorno nas 4 células a partir de `head`, rótulo "Janela" Inter 26 `ST_QUEUE` acima |
| Moldura dos decoders | x ∈ [−6,18; −3,82], y ∈ [−0,6; 2,85] (4 lanes + 0,375 u), rótulo "Decode/Issue" acima | `ST_ISSUE` 3 px, `SURFACE` |
| `BinaryFields` | palavra de L0 em binário, alinhada à esquerda em x = −6,4, y = −1,55; campos funct7 · rs2 · rs1 · funct3 · rd · opcode (do bit 31 ao 0); nome acima (+0,38), significado abaixo (−0,38) | moldura `GRID` 0,42 u; bits mono 26; significados `BRAND_CYAN` |
| Chips de leitura (cena 3) | 8 chips 0,62 × 0,26 u em x = −3,1, ±0,15 u da linha da lane (rs1 em cima, rs2 embaixo); cabeçalho "rs1/rs2" | `SURFACE_2`, borda `GRID` |
| `RegisterReadPorts` | banco x0…x7 em coluna (0,8 × 0,3 u, intervalo 0,04) em x = 1,0, topo 2,4, "⋮" abaixo; título "Banco de registradores" | setas finas `TEXT_DIM` 2 px de cada chip ao seu registrador; pulsos `SIG_DATA` de volta; x0 em `BRAND_CYAN` com "sempre 0" |
| `QueueBuffer` (cena 7) | mesma fila, x0 = −5,2; destino "Execute" (`ST_EXEC`, 30 %) | ponteiros e ocupação como no EP02 |
| `BitMask` `raw_group` / `issue_valid` | horizontais (célula 0,36 u), centradas em (3,4; 1,55) e (5,6; 1,55), legenda "L3…L0" | mesmo estilo do EP02 |
| "emitidas por ciclo" | título em y = 0,72; "ciclo" e 1 2 3 4 em y = 0,3 (x = 3,3 / 4,2 / 4,8 / 5,4 / 6,0); contagens em y = −0,12; "máximo 4" Inter 26 `TEXT_DIM` abaixo, alinhado à esquerda com o título | 4 em `SIG_OK`, < 4 em `SIG_STALL` |
| Nota de descarte | alinhada à direita em x = 6,61, y = −0,95 | Inter 26 `TEXT_DIM` |
| Painéis Verilog | alinhados à esquerda em x = −6,4 (cena 2: x = 0,4), topo em y = −1,0 (cena 6: −1,2; cena 7: −1,2) | `VerilogPanel` com âncora; **`ligatures=False`**: `!=`, `==` e `<=` aparecem como no arquivo |

### 0.4 Origem de cada valor (observado × derivado × ilustrativo)

| Valor na tela | Origem | Classe |
| --- | --- | --- |
| PCs da janela, palavra de cada lane | `window.pc`, `x_decode.word` (= ROM, conferido) | observado |
| Texto das instruções | desmontagem da palavra (`rainv.utils.rv32`) | derivado |
| rd / rs1 / rs2 da tabela, "—" | `x_decode.rd/rs1/rs2`, `uses_rs1/uses_rs2`, `reg_write` (rd = "—" se `reg_write` = 0 ou rd = x0: não gera dependência) | observado |
| Campos binários e significados | bits da palavra (`instruction_decoder.v:18-23`); "OP" = grupo do opcode 0110011 | derivado |
| 8 leituras da cena 3 | `uses_rs*` e `rs*` das 4 lanes | observado |
| "=" / "≠" da matriz | fórmula de `dependency_checker.v:25-30` sobre os campos observados; o OU de cada linha é conferido contra `raw_group` | derivado (conferido) |
| `raw_group` | `issue.raw_group` | observado |
| "prontas" | `valid & ~pending_block & (~raw_group | illegal)`, os termos de cada `consumed[i]` **sem** a cadeia; o prefixo dela é conferido contra `x_issue.consumed` | derivado (conferido) |
| `issue_valid`, `issue_count`, `stall` | `issue.valid`, `x_issue.count`, `issue.stall` | observado |
| `pending_block` = 0000 | `x_issue.pending_block` (a cena 6 recusa renderizar se não for 0000) | observado |
| Fila: head, tail, ocupação, pop/push | `queue.*`, `x_queue.*` | observado |
| Grupo em Execute no ciclo seguinte | `ex.pc`/`ex.valid` de c + 1 (= prefixo emitido, conferido) | observado |
| "0x20 e 0x24 são descartadas no ciclo 5" | `branch.kill_mask` = 1100 do mispredict do ciclo 5 sobre `ex.pc` | observado |
| "máximo 4" | largura do RTL (`LANES` = 4) | estrutural |

Nada é digitado à mão no código da cena: ciclos, PCs, campos e máscaras vêm
de `t1_decode_issue.json` (`tests/test_ep03.py` procura literais).

### 0.5 As quatro máscaras (cenas 5–6)

A cena 6 mostra lado a lado, na altura de cada lane, as máscaras que o
roteiro distingue. Exemplo: ciclo 2.

| Máscara | Onde | L0 | L1 | L2 | L3 | Palavra (RTL) |
| --- | --- | --- | --- | --- | --- | --- |
| dependência no grupo (`raw_group`) | coluna x = 0,55 | 0 | 1 | 1 | 0 | `0110` |
| candidatas individualmente prontas | coluna "prontas", x = 1,75 | 1 | 0 | 0 | 1 | `1001` |
| restrição de prefixo (`consumed`) | elos + cadeado entre as células de `issue_valid` | passa | trava | — | — | — |
| emissão final (`issue_valid`) | coluna x = 3,0 | 1 | 0 | 0 | 0 | `0001` |

## 1. Linha do tempo (absoluta)

| Cena | Início–fim | Natureza | Ciclos |
| --- | --- | --- | --- |
| 1 Abertura | 0,0–4,0 | abertura | — |
| 2 A janela e os decoders | 4,0–16,0 | traço | 2 |
| 3 Oito leituras ao mesmo tempo | 16,0–28,0 | estrutural, com os endereços do ciclo 2 (sem valores) | 2 |
| 4 Ciclo 1: todas independentes | 28,0–40,0 | traço | 1 → 2 (salto M8 para trás no início; tique no fim) |
| 5 Ciclo 2: dependência dentro do grupo | 40,0–58,0 | traço | 2 |
| 6 Emissão em prefixo | 58,0–74,0 | traço | 2 → 3 (tique) |
| 7 A janela anda | 74,0–85,0 | traço | 3 → 4 (tique) |
| 8 Encerramento | 85,0–90,0 | encerramento | — |

### Cena 1 — Abertura (00:00–00:04)

| t | Evento | Duração |
| --- | --- | --- |
| 0,00 | gotas e logotipo (`intro_animations`, a mesma do EP01/EP02) | — |
| 0,30 | título "RAIN-V" + subtítulo 01b | 0,4 |
| 1,40 | mini-mapa com Decode/Issue aceso | 0,4 |
| 3,70 | logotipo e título saem | 0,3 |

### Cena 2 — A janela e os decoders (00:04–00:16) · ciclo 2

| t | Evento | Duração |
| --- | --- | --- |
| 4,00 | fila do ciclo 2 (head 4, tail 0, ocupação 4), relógio "ciclo 2", moldura dos 4 decoders com L0…L3 | 0,6 |
| 4,60 | contorno "Janela" nas 4 entradas a partir de `head` + legenda 02a | 0,5 |
| 6,00 | as 4 entradas viram 4 tokens nos decoders, L0 (head) em cima, escalonadas 0,12 s (M1) | 0,8 + 0,36 |
| 8,00 | destaque do token L0 e palavra hexa "0x002082b3" | 0,5 |
| 8,80 | a palavra se abre nos 6 campos binários | 1,2 |
| 10,10 | nomes dos campos + legenda 02b | ~1,1 |
| 11,20 | significados (x2, x1, add, x5, OP) + painel `instruction_decoder.v:21-23` | 0,6 |
| 12,60 | destaque das 3 linhas do painel | 0,4 |
| 15,40 | legendas, fila, janela, campos e painel saem | 0,6 |

### Cena 3 — Oito leituras ao mesmo tempo (00:16–00:28) · ciclo 2

| t | Evento | Duração |
| --- | --- | --- |
| 16,00 | banco x0…x7 + 8 chips (rs1/rs2 de cada lane) | 0,6 |
| 16,90 | 8 setas simultâneas até o banco + legenda 03a | 0,8 |
| 19,00 | pulsos de volta (os valores chegam; sem números: o roteiro mostra endereços) | 0,7 |
| 20,40 | painel `register_bank.v:26-28`, destaque da linha 26 | 0,6 + 0,4 |
| 22,60 | x0 em `BRAND_CYAN` + "sempre 0", setas de x0 recoloridas, destaque da linha 28 + legenda 03b | 0,4 |
| 27,40 | tudo sai, menos mini-mapa e relógio | 0,6 |

### Cena 4 — Ciclo 1: todas independentes (00:28–00:40) · ciclos 1 → 2

| t | Evento | Duração |
| --- | --- | --- |
| 28,00 | relógio salta para "ciclo 1" (M8); tabela decodificada, bloco Execute e matriz vazia entram | 0,6 |
| 28,80 | as 6 comparações: todas "≠" | 1,0 |
| 30,00 | coluna `raw_group` = 0000 com "L3…L0" + legenda 04a | 0,5 |
| 33,00 | coluna `issue_valid` = 1111 + legenda 04b | 0,5 |
| 36,00 | tique 1 → 2 (M7): as 4 vão para Execute, cada uma na sua lane; os campos trocam para o ciclo 2; colunas, sinais e legendas saem | 0,7 |

### Cena 5 — Ciclo 2: dependência dentro do grupo (00:40–00:58) · ciclo 2

| t | Evento | Duração |
| --- | --- | --- |
| 40,00 | grupo do ciclo 1 em Execute fica fantasma (M10); matriz vazia e coluna `raw_group` zerada | 0,5 |
| 40,80 | marca rd x5 (L0) e rs1 x5 (L1) + seta + legenda 05a | 0,3 + 0,8 |
| 43,00 | marca rd x6 (L1) e rs1 x6 (L2) + seta | 0,3 + 0,8 |
| 45,00 | as 6 comparações: "=" em (L0, L1) e (L1, L2) | 1,0 |
| 46,80 | `raw_group` acende L1 e depois L2 (só o que muda, M9) → 0110; legenda 05b em 47,3 | 0,8 |
| 50,00 | linha do `beq` pisca (rd "—", lê x0, nenhum "=") | 0,8 |
| 51,60 | painel `dependency_checker.v:25-26`, destaque da linha 26; "j < l" pulsa | 0,6 + 0,8 |
| 57,40 | legendas e painel saem | 0,6 |

### Cena 6 — Emissão em prefixo (00:58–01:14) · ciclos 2 → 3

| t | Evento | Duração |
| --- | --- | --- |
| 58,00 | matriz a 50 %; coluna "prontas" vazia | 0,5 |
| 58,60 | "prontas" = 1001 (L0 e o `beq`) | 0,5 |
| 60,00 | coluna `issue_valid` vazia + elos da cadeia | 0,5 |
| 60,80 | a cadeia corre: L0 passa e acende, L1 trava (cadeado); legenda 06a; rodapé → 0001 | ~1,4 |
| 62,60 | L1 treme (M4); L2 e L3 a 30 %; "pronta, mas espera"; a célula "prontas" do `beq` pulsa | 0,4–0,8 |
| 64,40 | legenda 06b | 0,4 |
| 65,80 | rótulo `pending_block: … (EP 05)` + painel `issue_unit.v:24-25`, destaque da linha 25 | 0,6 + 0,4 |
| 67,40 | legenda 06c | 0,4 |
| 70,00 | tique 2 → 3: só add x5 vai para Execute (L0); add x6, add x7 e `beq` sobem uma lane, na ordem (M2); `addi x8` entra em L3; campos do ciclo 3; colunas, cadeia, setas e matriz saem | 0,7 |
| 73,40 | tudo sai, menos mini-mapa e relógio | 0,6 |

### Cena 7 — A janela anda (01:14–01:25) · ciclos 3 → 4

| t | Evento | Duração |
| --- | --- | --- |
| 74,00 | fila do ciclo 3 (head 5, tail 4, ocupação 7, vagas 1) com destino Execute, janela, máscaras horizontais (0010 / 0001), "emitidas por ciclo" 4 · 1 · 1 | 0,6 |
| 74,60 | legenda 07a | 0,4 |
| 76,60 | tique 3 → 4: sai 1 (pop = `issue_count`), nada entra (Fetch parado); a janela anda uma célula | 0,7 |
| 77,60 | máscaras do ciclo 4 (0000 / 1111) e a célula "4" | 0,4 |
| 78,80 | nota "0x20 e 0x24 são descartadas no ciclo 5: o beq desvia (EP 04)" | 0,5 |
| 80,40 | painel `issue_unit.v:39-39` (`stall_request`), destaque + legenda 07b | 0,6 + 0,4 |
| 84,40 | tudo sai, menos o mini-mapa | 0,6 |

### Cena 8 — Encerramento (01:25–01:30)

| t | Evento | Duração |
| --- | --- | --- |
| 85,00 | mini-mapa cresce 2,4× para o centro (y = −0,3); resumo 08a entra em 85,4 | 0,6 / 0,4 |
| 86,50 | "Próximo: Execute — quatro ALUs e a hora da verdade" + pulso no bloco Decode/Issue | 0,4 / 0,6 |
| 89,70 | FadeOut final | 0,3 |

## 2. Continuidade

- O mini-mapa nasce na cena 1 e fica em R-TOP até a cena 8; o relógio, da cena 2 à 7.
- Cenas 2 → 3: os decoders e os tokens ficam; a fila sai e o banco entra.
- Cena 3 → 4: salto M8 **para trás** (ciclo 2 → ciclo 1): o ciclo independente vem antes, como contraste. O relógio mostra o salto.
- Cena 4 → 5: o tique do fim da cena 4 já leva ao ciclo 2: a cena 5 começa sem salto, com o grupo do ciclo 1 em Execute (fantasma, M10).
- Cenas 5 → 6: mesma tabela, mesma matriz (esmaecida), mesmas setas.
- Cena 6 → 7: o tique do fim da cena 6 leva ao ciclo 3; a cena 7 troca para a vista da fila, no mesmo ciclo.
- Transições: um `FadeOut` por objeto (`fade_all_except`), a correção G-10 do EP02.

## 3. Sincronização com a narração

Cada legenda e cada evento novo deixam ≥ 1,5 s de respiro. As 18 falas e
seus limites (`end_by`) ficam em
[03-decode-issue-narration.md](03-decode-issue-narration.md) e em
`videos/audio/ep03/audio.toml`. Nenhuma fala menciona um valor antes de ele
aparecer na tela: 04a depois das comparações (28,8), 05a depois da primeira
seta (40,8), 06a depois da coluna "prontas" (58,6), 07b depois da célula do
ciclo 4 (77,6).
