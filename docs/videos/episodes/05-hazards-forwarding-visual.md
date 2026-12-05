# EP 05 — Especificação visual (G3)

> Roteiro: [05-hazards-forwarding.md](05-hazards-forwarding.md) (G1/G2 aprovados; revisado no G3) ·
> Revisão: [AUDIT_G3_EP05.md](../../AUDIT_G3_EP05.md) · Dados:
> `videos/data/t1_forwarding.json` (T1, 19 ciclos) e `videos/data/t2_forwarding.json` (T2, programa
> `hazards`, 40 ciclos), RTL `2d61cd6`, tracer `+frontend +decode +execute +forward` ·
> Implementação: `videos/src/rainv/scenes/ep05_hazards_forwarding.py`, classe `Ep05HazardsForwarding` ·
> Componentes: `videos/src/rainv/components/forwarding.py` · Narração:
> [05-hazards-forwarding-narration.md](05-hazards-forwarding-narration.md).
>
> Convenções do EP01–EP04 ([01-overview-visual.md §0](01-overview-visual.md#0-quadro-regiões-e-unidades)):
> 1 u = 135 px; tamanho da fonte em px; regiões R-TOP/R-MAIN/R-MID/R-CAP de
> [visual-style.md §5](../visual-style.md#5-layout-de-tela); movimento M1–M10
> de [visual-style.md §7.1](../visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios);
> tempo absoluto em segundos. **A lane 0 fica em cima** em todas as vistas.

## 0. Quadro, elementos e dados

### 0.1 Regiões no EP05

| Região | y | Conteúdo no EP05 |
| --- | --- | --- |
| R-TOP | [2,9; 3,5] | mini-mapa (Decode/Issue e Execute acesos) desde 3,7 s; na cena 3 em diante, à direita, o selo do programa ("programa T1" / "programa hazards (T2)") e o `ClockIndicator` |
| R-MAIN | [−0,75; 2,85] | grade instrução × ciclo (cena 2); `ForwardingDatapath` — janela, Execute, Memory/Writeback e banco (cenas 3–7); tabela-resumo (cena 8) |
| R-MID | [−2,6; −0,9] | os dois `OperandMux` (rs1, rs2) com as setas de forwarding; painéis Verilog; legendas auxiliares ("0 = escrita mais jovem → 7 = mais antiga", "q < p…") |
| R-CAP | [−3,5; −2,75] | até 2 linhas (Inter 36 `TEXT`, centradas), na ordem do roteiro |

Natureza das cenas: 2–3 são **traço T1** (ciclos 2–4 e 3); 4–7 são **traço T2** (ciclos 5, 5 → 6 → 7 e 9);
8 é resumo; 1 e 9 são abertura e encerramento. Nenhuma cena é ilustrativa: a troca de programa é dita
na tela (selo em R-TOP) e o relógio salta (M8) em vez de "inventar" ciclos.

### 0.2 Grade instrução × ciclo (cena 2) — `HazardGrid`

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Tokens das 2 instruções (`add x5, x1, x2`, `add x6, x5, x3`) | centrados em x = −5,0; linhas em y = 1,6 / 0,55 | `InstrToken` (estágio `ST_ISSUE`) |
| Colunas dos ciclos 2, 3, 4 | x = −2,3 / 0,0 / 2,3; cabeçalho "ciclo N" acima (mono 26 `TEXT_DIM`) | — |
| Célula | 2,1 × 0,74 u; nome do estágio (Inter 26) e, quando há, uma nota menor abaixo ("espera · mesmo grupo"); o texto só encolhe, nunca cresce | preenchimento da cor do estágio a 25 %, borda da cor do estágio |
| Estrela "x5 no banco" | à direita da célula Mem/WB do ciclo 4 (+0,18 u), raio 0,14; rótulo +0,3 u à direita | `ST_MEMWB` |
| Anel "precisa de x5" | contorno da célula Decode/Issue do ciclo 3 (linha 2); rótulo em (0,0; −0,53) | `SIG_STALL` 4 px |
| Lacuna | tracejado do anel até y = −0,25, seta horizontal até x da estrela, tracejado de volta à estrela | `SIG_STALL` 3 px |

### 0.3 Caminho de dados do forwarding (cenas 3–7) — `ForwardingDatapath`

| Elemento | Geometria | Estilo |
| --- | --- | --- |
| Molduras dos estágios | Decode/Issue x ∈ [−6,15; −2,75]; Execute x ∈ [−2,55; 1,05]; Memory/Writeback x ∈ [1,35; 4,95]; todas y ∈ [−0,5; 2,4] | contorno da cor do estágio 2 px, cabeçalho Inter 30 alinhado à esquerda em y = 2,64 |
| Lanes | `ROW_Y` do EP03 (L0 em cima); rótulos "L0"…"L3" em x = −6,55 | mono 26 `TEXT_DIM` |
| Tokens | centrados em x = −4,95 (janela), −1,4 (Execute), 2,5 (Mem/WB) | `InstrToken`; fora de foco: `Dim` 0,45 |
| Resultado em voo | caixa em x = 0,25 (Execute) / 4,15 (Mem/WB): o dado que a fonte oferece (`source_data`); "—" quando a lane é válida mas não escreve; lane vazia: nada | mono 26 `TEXT` |
| Número da fonte | círculo em x = 0,82 (Execute, fontes 3…0 de cima para baixo: L0 = 3) e 4,72 (Mem/WB, L0 = 7 … L3 = 4) | apagado: `GRID`; aceso: `SIG_FORWARD` (ou `SIG_STALL` para a fonte que bloqueia) |
| Banco | x ≥ 5,3, topo 2,45, células 0,64 × 0,46 u, só os registradores do caso (x3/x5; x5/x6; x8/x9) | `RegisterFile`; escrita na borda (M6) |
| `OperandMux` rs1 / rs2 | rótulo "rs1 · x5" em x = −6,55; saída em x = −4,6; mux (girado, saída à esquerda) em x = −3,8; entrada "banco" em x = −2,72; y = −1,5 / −2,22 | entrada escolhida `SIG_FORWARD`; banco rejeitado: `Dim` + risco horizontal (`strike`) |
| Seta de forwarding (`forward_path`) | ortogonal: número da fonte → calha à direita do estágio (x = 1,2 / 5,1) → canal (y = −0,6 / −0,76) → descida (x = −1,95 / −1,6) → entrada encaminhada do mux | `SIG_FORWARD` 4 px |
| Coluna `issue_valid` | `MaskColumn` em x = −3,3; "L3…L0" em x = −4,2 no rodapé; "stall" em x = −2,62 | bit 1: `SIG_OK` |
| Cadeado | colado à direita do token bloqueado (buff 0,04) | `lock_icon` `SIG_STALL` |
| Bolha | token tracejado "bolha" na lane de Execute que ficou vazia | `TEXT_DIM` |
| Painéis Verilog | topo em y = −0,95, x = −1,35 (cena 5: x = −2,1) | `VerilogPanel(ligatures=False)`, destaque `SIG_FORWARD` (cena 5: `SIG_STALL`) |

### 0.4 Origem de cada valor

| Valor na tela | Origem | Classe |
| --- | --- | --- |
| Estágios da grade (cena 2) e "espera · mesmo grupo" | `window`/`issue.valid`, `raw_group` (T1), `ex.pc`, `mem.pc` | observado |
| "fim do ciclo 4" (estrela) | 1ª escrita de x5 no banco (`x_regfile` muda entre 4 e 5) | observado |
| Tokens e resultados em voo | `window.pc`, `ex.pc`/`ex.valid`, `mem.pc`/`mem.valid`; `x_forward.data/write` por fonte | observado |
| Números das fontes | `source_index(stage, lane)` = `LANE = 3 − g` (`central_processing_unit.v:140`) | estrutural |
| Banco nas entradas dos muxes | `x_forward.bank_rs1/bank_rs2` (= `x_regfile`, conferido) | observado (conferido) |
| Valor encaminhado e fonte | `x_forward.rs1_value`, `hit_rs1` + a 1ª fonte da prioridade (recalculada e conferida) | observado (conferido) |
| "superada" | `x_forward.superseded` (recalculado a partir de `write`/`rd`) | observado (conferido) |
| "dado: ?" / "endereço" | `has_data` = 0 (load em Execute, derivado de `x_exec.instruction`); resultado 0x100 = endereço | observado |
| `issue_valid`, "stall", "bolha", "mesma janela" | `issue.valid`, `stall`, `ex.valid` do ciclo seguinte, `window.pc` igual | observado |
| 0xAA em Execute (ciclo 7) | `ex.result` = `alu_result` (0x55 + 0x55 conferido) | observado (conferido) |
| x5 = 7 (ciclo 6) e x5 = 0x55 (ciclo 7) | `x_regfile` | observado |

Nenhum valor é digitado à mão no código da cena: `_derive` acha cada caso no traço (1ª dependência no grupo
de T1; 1ª espera por load de 1 ciclo que para a janela inteira em T2; 1ª espera com prefixo emitido) e
`_check_captions` confere os números das legendas (`tests/test_ep05.py` procura literais).

### 0.5 As cinco coisas que a cena 5 distingue

| Coisa | Onde (T2) | Como aparece |
| --- | --- | --- |
| instrução bloqueada | `add x6, x5, x5`, janela L0, ciclo 5 | cadeado ao lado; tremor (stall_shake) |
| prefixo emitível | vazio no ciclo 5 (a bloqueada é a L0); L0–L1 no ciclo 9 (cena 7) | `issue_valid` 0000 / 0011 |
| fila preservada | `sw x6`, `addi x8`, `nop` atrás dela, esmaecidas | "mesma janela" após o tique |
| bolha | Execute L0 no ciclo 6 | token "bolha" |
| resultado encaminhado | 0x55 da fonte 7 (Mem/WB L0) no ciclo 6 | seta amarela até os 2 muxes |

Execute e Mem/WB **continuam** no stall: o `lw` passa a Mem/WB e o `addi x5, x0, 7` escreve no banco.
A CPU não é mostrada parada.

## 1. Linha do tempo (absoluta)

| Cena | Início–fim | Natureza | Ciclos |
| --- | --- | --- | --- |
| 1 Abertura | 0,0–4,0 | abertura | — |
| 2 O valor ainda não chegou | 4,0–14,0 | traço T1 | 2, 3, 4 (grade) |
| 3 Forwarding de dois lugares | 14,0–28,0 | traço T1 | 3 |
| 4 Oito fontes, a mais jovem vence | 28,0–40,0 | traço T2 | 5 (troca de programa, salto M8 3 → 5) |
| 5 Load-use: esperar 1 ciclo | 40,0–54,0 | traço T2 | 5 → 6 (tique) |
| 6 O 7 fica para trás | 54,0–68,0 | traço T2 | 6 → 7 (tique) |
| 7 Só quem depende espera | 68,0–77,0 | traço T2 | 9 (salto M8 7 → 9) |
| 8 Resumo | 77,0–85,0 | resumo | — |
| 9 Encerramento | 85,0–90,0 | encerramento | — |

### Cena 1 — Abertura (00:00–00:04)

| t | Evento | Duração |
| --- | --- | --- |
| 0,00 | gotas e logotipo (`intro_animations`) | — |
| 0,30 | subtítulo 01b | 0,4 |
| 3,70 | logotipo e título saem; o mini-mapa entra no mesmo instante | 0,3 |

### Cena 2 — O valor ainda não chegou (00:04–00:14) · T1, ciclos 2–4

| t | Evento | Duração |
| --- | --- | --- |
| 4,00 | tokens `add x5, x1, x2` e `add x6, x5, x3` | 0,6 |
| 4,80 | coluna "ciclo 2": Decode/Issue · Decode/Issue "espera · mesmo grupo" | 0,4 + 0,4 |
| 5,80 | coluna "ciclo 3": Execute · Decode/Issue | 0,4 + 0,4 |
| 6,80 | coluna "ciclo 4": Mem/WB · Execute; estrela "x5 no banco" | 0,4 + 0,4 |
| 7,80 | anel em `add x6`, ciclo 3, "precisa de x5" + legenda 02a | 0,5 |
| 10,00 | lacuna (tracejado + seta até a estrela) + legenda 02b | 0,3–0,6 |
| 13,40 | tudo sai (mini-mapa fica) | 0,6 |

### Cena 3 — Forwarding de dois lugares (00:14–00:28) · T1, ciclo 3

| t | Evento | Duração |
| --- | --- | --- |
| 14,00 | molduras, relógio "ciclo 3", "programa T1"; números das fontes | 0,6 |
| 14,60 | conteúdo do ciclo 3: janela, `add x5` em Execute (3), quatro `addi` em Mem/WB (1, 2, 3, 4); banco x3 = 0, x5 = 0 | 0,5 |
| 15,60 | muxes rs1 · x5 e rs2 · x3 (banco 0 nos dois); lanes L1–L3 da janela esmaecem + legenda 03a | 0,6 |
| 17,80 | fonte 3 acende; seta Execute → mux rs1; saída 3; banco 0 riscado | 0,8 + 0,4 |
| 20,40 | fonte 5 acende; seta Mem/WB L2 → mux rs2; saída 3; "mesmo ciclo" + legenda 03b | 0,8 + 0,4 |
| 23,00 | painel `forwarding_unit.v:35-37`, destaque da 37 | 0,6 |
| 27,40 | legendas, muxes, setas, conteúdo e banco saem (molduras e relógio ficam) | 0,6 |

### Cena 4 — Oito fontes, a mais jovem vence (00:28–00:40) · T2, ciclo 5

| t | Evento | Duração |
| --- | --- | --- |
| 28,00 | varredura das fontes 0 → 7 (acende/apaga) + "0 = escrita mais jovem → 7 = mais antiga" + legenda 04a | ≈ 1,6 |
| 31,00 | selo → "programa hazards (T2)"; relógio salta para 5 (M8); conteúdo do ciclo 5; banco x5 = 0, x6 = 0 | 0,5 |
| 32,80 | fontes 3 (`lw x5`, 0x100) e 4 (`addi x5, x0, 7`, 7) acesas + legenda 04b | 0,4 |
| 34,80 | fonte 4: ✕, 7 riscado e esmaecido, "superada" | 0,4–0,6 |
| 36,00 | painel `central_processing_unit.v:158-160`, destaque da 160; "q < p: q é mais jovem que p" | 0,6 |
| 39,40 | painel, legendas auxiliares e legendas saem (conteúdo fica) | 0,6 |

### Cena 5 — Load-use: esperar 1 ciclo (00:40–00:54) · T2, ciclo 5 → 6

| t | Evento | Duração |
| --- | --- | --- |
| 40,00 | "endereço" e "dado: ?" sob o resultado do `lw` + legenda 05a | 0,5 |
| 42,20 | muxes rs1 · x5 e rs2 · x5 (banco 0; nenhuma entrada encaminhada); L1–L3 da janela esmaecem | 0,6 |
| 44,60 | coluna `issue_valid` = 0000, "L3…L0", cadeado ao lado de `add x6` (tremor), "stall" + legenda 05b | 0,5 |
| 46,40 | painel `central_processing_unit.v:162-163`, destaque da 163 | 0,6 |
| 48,80 | **tique 5 → 6**: `lw` desliza para Mem/WB L0 (0x55); `addi x5`, `sw x21`… saem pela direita; bolha em Execute L0; banco x5 ← 7 (M6); a janela não muda; marcas, painel, coluna e muxes saem | 0,7 |
| 49,80 | "mesma janela" + contorno da janela pisca | 0,6 |

### Cena 6 — O 7 fica para trás (00:54–01:08) · T2, ciclo 6 → 7

| t | Evento | Duração |
| --- | --- | --- |
| 54,00 | muxes rs1 · x5 e rs2 · x5 com banco = 7; "valor antigo" sob x5 no banco + legenda 06a | 0,6 |
| 56,60 | fonte 7 acende; duas setas Mem/WB L0 → muxes; saídas 0x55; os dois 7 riscados + legenda 06b | 0,8 + 0,4 |
| 59,60 | cadeado sai; coluna `issue_valid` = 0001 | 0,5 |
| 61,00 | painel `forwarding_unit.v:37-38`, destaque da 37 | 0,6 |
| 63,40 | **tique 6 → 7**: bolha sai; `add x6` desliza para Execute L0 (0xAA); `lw` sai pela direita; banco x5 ← 0x55 (só agora) | 0,7 |
| 64,40 | resultado 0xAA pisca + legenda 06c | 0,6 |
| 67,40 | legendas e conteúdo saem | 0,6 |

### Cena 7 — Só quem depende espera (01:08–01:17) · T2, ciclo 9

| t | Evento | Duração |
| --- | --- | --- |
| 68,00 | relógio salta 7 → 9 (M8); banco troca para x8, x9; conteúdo do ciclo 9 | 0,5 |
| 69,40 | fonte 2 (`lw x8`, Execute L1) acesa em `SIG_STALL`; ✕ na fonte 6 (`addi x8`, superada); `issue_valid` = 0011; cadeado em `add x9` (L2); L3 esmaece, "espera (em ordem)" + legenda 07a | 0,4–0,6 |
| 76,40 | tudo sai (mini-mapa fica) | 0,6 |

### Cena 8 — Resumo (01:17–01:25)

| t | Evento | Duração |
| --- | --- | --- |
| 77,00 | cabeçalhos "Situação / Solução / Custo", régua, linha 1 (forwarding · 0 ciclos) | 0,5 |
| 79,60 | linha 2 (espera 1 ciclo + forwarding · 1 ciclo) | 0,5 |
| 82,00 | linha 3 (stall · 1 ciclo) | 0,5 |
| 84,40 | tudo sai (mini-mapa fica) | 0,6 |

### Cena 9 — Encerramento (01:25–01:30)

| t | Evento | Duração |
| --- | --- | --- |
| 85,00 | mini-mapa cresce 2,4× para o centro; resumo 09a entra em 85,4 | 0,6 / 0,4 |
| 86,50 | "Próximo: Memory e Writeback" + pulso no bloco Mem/WB | 0,4 / 0,6 |
| 89,70 | FadeOut final | 0,3 |

## 2. Continuidade

- O mini-mapa nasce em 3,7 s e fica em R-TOP até a cena 9.
- O `ForwardingDatapath` nasce na cena 3 e fica até a cena 7; só o conteúdo muda.
- Cena 3 → 4: as molduras ficam; o conteúdo de T1 sai antes, para que a troca de programa (selo + salto do relógio) seja o único corte.
- Cena 4 → 5 → 6: o mesmo ciclo 5 e o mesmo conteúdo; os tiques (M7) são os únicos momentos em que estágios e banco mudam.
- Cena 6 → 7: salto M8 7 → 9 do mesmo programa (o relógio mostra os ciclos pulados).
- Transições: um `FadeOut` por objeto (`fade_all_except`), a correção G-10 do EP02.

## 3. Sincronização com a narração

Cada legenda e cada evento novo deixam ≥ 1,5 s de respiro. As falas e seus limites (`end_by`) ficam em
[05-hazards-forwarding-narration.md](05-hazards-forwarding-narration.md) e em `videos/audio/ep05/audio.toml`.
Nenhuma fala menciona um valor antes de ele aparecer na tela; nenhuma fala cita nome de sinal ou valor
em hexadecimal.
