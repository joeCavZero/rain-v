# G4 — Revisão do vídeo renderizado: EP04

> Portão G4 do fluxo de [agents/README.md](agents/README.md) ("vídeo = roteiro = RTL?", checklist de
> [technical-validation.md §5](videos/technical-validation.md#5-checklist-por-vídeo-renderizado)).
> Este documento registra a implementação, as verificações automáticas e as evidências.
> **A revisão visual e a escuta são humanas e ainda não foram feitas.** O agente que produziu o vídeo
> não ouve áudio. Nada aqui aprova voz, pronúncia ou trilha.
>
> **Estado: G4 — PENDENTE DE REVISÃO HUMANA** (§11).

## 1. Resultado do G3

O G3 foi aprovado documentalmente antes da implementação: [AUDIT_G3_EP04.md](AUDIT_G3_EP04.md), com
[04-execute-visual.md](videos/episodes/04-execute-visual.md). A revisão registrou 12 conflitos (C-01…C-12) e
20 decisões cena a cena (V-01…V-20). As principais:

- durações redistribuídas (cena 7 de 9 → 13 s);
- penalidade com duas medidas: chegada 3 ciclos depois e 2 ciclos vazios;
- cena 4 estrutural;
- `beq` sem resultado ("—");
- `redirect` desconectado não é citado;
- painel `branch_recovery.v` 48–49 em vez de 43–49.

Durante a implementação, a especificação ganhou a geometria final (colunas das lanes, diagrama centrado, zoom e
painel previsto × real em x ≥ 2,0) e os tempos reais da cena 7 (tiques em 79,4 e 80,2; chaves em 81,0). O
roteiro ganhou o rótulo "ciclo" da grade. Nenhuma decisão do G3 foi revertida.

| Item | Valor |
| --- | --- |
| Episódio | EP04 — Execute: quatro ALUs e a hora da verdade |
| Roteiro | [episodes/04-execution.md](videos/episodes/04-execution.md) |
| Especificação visual | [episodes/04-execute-visual.md](videos/episodes/04-execute-visual.md) |
| Narração | [episodes/04-execute-narration.md](videos/episodes/04-execute-narration.md) · fonte `videos/audio/ep04/audio.toml` |
| Implementação | `videos/src/rainv/scenes/ep04_execute.py`, classe `Ep04Execute`; componentes em `videos/src/rainv/components/execute.py` |
| Manifesto | `videos/episodes.toml`, `[episodes.04]`: `status = "implementado"`, `g3 = "aprovado"`, `g4 = "pendente"`, dados `t1_execute.json`, áudio `ep04/audio.toml` |
| RTL | `src/` sem alteração; o traço vem de simulação do RTL atual (`rtl_dirty: false`, `2d61cd6`) |
| Repositório | `4865149` + alterações locais não commitadas (a tarefa proíbe commits) |

## 2. Cenas

8 cenas nos tempos exatos do roteiro. O relatório de tempos dá 8/8 "ok", sem evento atrasado.

| Cena | Tempo | Conteúdo | Ciclos (T1) |
| --- | --- | --- | --- |
| 1 Abertura | 0–4 s | logotipo, título, mini-mapa com Execute aceso | — |
| 2 Anatomia de uma lane | 4–17 s | entradas rs1/PC/rs2/imm → muxes (`alu_src_pc`, `alu_src_imm`) → ALU → mux de resultado (ALU / PC+4 / imm, `wb_sel`) → resultado; branch unit com `taken`/`target`; `operand_selection.v:22-23`; pulso de dados | — |
| 3 Quatro somas em paralelo | 17–30 s | o diagrama vira a lane L0; 4 lanes: `addi x1…x4`, A = 0, B = 1…4, ADD, resultados 1 2 3 4 juntos; `ex_valid` 1111; `arithmetic_logic_unit.v:101-103` | 2 |
| 4 Nem todo resultado vem da ALU | 30–40 s | tabela de tipos (ALU / endereço via ALU / PC + 4 / imediato) com mux único; `execution_lane.v:70-72`; nota AUIPC | — |
| 5 A branch unit | 40–54 s | salto M8 2 → 5; `add x7` 6 + 4 = 10, `beq` "—", `addi x8` 99, `addi x9` 9; L0/L2/L3 a 50 %; zoom "branch unit · L1": rs1 = x0 = 0, rs2 = x0 = 0 → "=" → `taken = 1`; PC 0x1C + imm 8 → 0x24; `branch_unit.v:32-33` e `:41` | 5 |
| 6 Previsto × real | 54–72 s | Previsto 0x20 (tracejado, "não tomado · BTB vazio") × Real 0x24 (sólido); ≠ e ✕; `branch_recovery.v:48-49`; `kill_mask` em coluna 0 0 1 1 / "1100" / "L3…L0"; M5 em L2 e L3; setas de escrita: passa em L0/L1, barra em L2/L3; `branch_recovery.v:70-72`; fila 0x28/0x2C descartadas; PC 0x30 → 0x24; "0x24 será buscado de novo"; tique: L0/L1 seguem para Mem/WB, L2/L3 saem | 5 → 6 |
| 7 Custo e segurança | 72–85 s | cartões de `addi x8`: Em Execute (ciclo 5 · lane 2) → Resultado calculado (99) → Anulada (`kill_mask`) → Escrita em x8: não ("Mem/WB, ciclo 6: válida = 0"); banco no estado final x7 = 10, x8 = 0, x9 = 9; `central_processing_unit.v:252`; grade Fetch / Decode/Issue / Execute × ciclos 5–8 com tiques 6 → 7 → 8; "2 ciclos sem instrução em Execute"; "3 ciclos depois" | 6 → 8 |
| 8 Encerramento | 85–90 s | resumo e "Próximo: Hazards e Forwarding" | — |

### O caso central `kill_mask = 1100` (ciclo 5)

| Pergunta | Na tela | Evidência no traço |
| --- | --- | --- |
| 1. Quem está em Execute? | L0 `add x7, x6, x4` · L1 `beq x0, x0, 0x24` · L2 `addi x8, x0, 99` · L3 `addi x9, x0, 9` | `ex.pc` = 18 1C 20 24, `ex.valid` 1111 |
| 2. Qual lane tem o desvio? | L1, token rosa, conector até "branch unit · L1" | `branch_type[1]` = BEQ; `mispredict_lane` = 1 |
| 3. Previsão | "Previsto 0x20 · não tomado · BTB vazio" | `predicted_taken[1]` = 0; BTB sem entrada válida no ciclo 1, quando 0x1C foi buscado |
| 4. Resultado real | "Real 0x24 · tomado · calculado em Execute" | `taken[1]` = 1, `target` 0x24 = 0x1C + 8 |
| 5. Divergência | ≠ e ✕ vermelhos; "A previsão errou." | `lane_mispredict` = [0, 1, 0, 0]; `mispredict` = 1 |
| 6. Quem é anulado? | L2 e L3: contorno cinza, ✕, texto apagado | `kill_mask` = [0, 0, 1, 1] = `kill_from(lane_mispredict)` |
| 7. Leitura da ordem dos bits | coluna com um bit na altura de cada lane (L0 em cima); palavra "1100" no rodapé com "L3…L0" | `bits([0,0,1,1])` = "1100": a lane 3 é o bit da esquerda |
| 8. Recuperação | fila 0x28/0x2C descartadas; PC ← 0x24; tique: L0 e L1 seguem, L2 e L3 saem; Execute vazio no ciclo 6 | `issue_valid` 0011 descartado; `pc_load` 0x24; ocupação 0 e `ex.valid` 0000 no ciclo 6 |

A instrução anulada passa por quatro estados, mostrados separados:

| Estado | Como aparece |
| --- | --- |
| presente no pipeline | token L2 no ciclo 5; cartão "Em Execute" |
| invalidada | bit 1 de `kill_mask`; M5; cartão "Anulada" |
| resultado calculado | o 99 continua visível, apagado; cartão "Resultado calculado" |
| escrita arquitetural | **não acontece**: seta termina em barra; cartão "Escrita em x8: não"; banco x8 = 0 |

Em nenhum momento o vídeo mostra x8 recebendo 99 e voltando a 0.

### Recuperação, ciclo a ciclo

| Ciclo | Fetch | Decode/Issue | Execute |
| --- | --- | --- | --- |
| 5 (detecção) | espera (`fetch_enable` = 0); no fim do ciclo, PC ← 0x24 | 0x28, 0x2C emitidas → **descartadas** | `beq` resolvido: mispredict, `kill_mask` 1100 |
| 6 | 0x24 (push 4) | vazia (fila esvaziada) | **bolha** |
| 7 | 0x34 | 0x24–0x2C emitidas (`issue_valid` 0111) | **bolha** |
| 8 | espera | 0x30–0x3C | **0x24** chega (lane 0) |

A instrução correta chega a Execute **3 ciclos depois** da resolução (5 → 8), com **2 ciclos vazios** em
Execute (6 e 7). Não foi acrescentada nenhuma bolha além das do traço (`penalty(5)` exige Execute vazio em
cada ciclo intermediário).

## 3. Dados

| Arquivo | Origem | Classe |
| --- | --- | --- |
| `videos/data/t1_execute.json` (sha256 `a6d3b1fd…d6f3`) | `tools/extract_trace.py --program t1_canonical --cycles 19 --check-tb --frontend --decode --execute` sobre `tools/trace_tb.v +frontend +decode +execute` (Icarus 12.0, RTL sem alteração). Grupos comuns idênticos aos de `t1_decode_issue.json`; novos `x_exec`, `x_recovery`, `x_mem`, `x_regs` | **observado** |
| `rainv.utils.execute` | ALU recalculada (14 operações), seleção por `wb_sel`, previsão × resolução, `kill_from`, penalidade, escritas por registrador. Tudo conferido contra os sinais observados no carregamento | **derivado** (tabela `PROVENANCE`) |

Instrumentação: só `videos/tools/trace_tb.v` (linha `E`, ativada por `+execute`, leitura hierárquica sem forçar
nada) e `videos/tools/extract_trace.py` (`--execute`). `t1_canonical.json`, `t1_frontend.json` e
`t1_decode_issue.json`, regenerados com o tracer novo, saíram **byte a byte iguais**.

## 4. Componentes

| Componente | Função |
| --- | --- |
| `alu_shape`, `mux_shape` | silhuetas de ALU e mux |
| `ExecutionLaneDiagram` | anatomia de uma lane, construída em etapas, com pulso de dados |
| `ExecuteLanes` | 4 lanes compactas (L0 em cima): token, A, B, operação, resultado ("—" sem destino); `fill_*`, `kill` (M5, resultado mantido apagado), `tick_out` (efetivas para a direita, anuladas FadeOut) |
| `BranchZoom` | comparação e somador do alvo |
| `PredictionPanel` | Previsto (tracejado `SIG_BRANCH`) × Real (sólido `ST_EXEC`) × divergência (≠, ✕ `SIG_STALL`) |
| `KillMask` | `MaskColumn` do EP03 com bits `SIG_KILL`, palavra do RTL no rodapé e `write_gates`: a escrita passa ou termina em barra |
| `LifeCards` | cartões da instrução anulada |
| `CycleGrid` | estágios × ciclos, com chaves |

O comportamento padrão de `MaskColumn`, `InstrToken`, `RegisterFile` e `VerilogPanel` não mudou.

## 5. Evidências

| Evidência | Caminho |
| --- | --- |
| Vídeo final | `videos/renders/final/rainv_ep04_final.mp4` |
| Folha de contato (60 quadros nos instantes da especificação) | `videos/renders/final/rainv_ep04_final_contact.png` |
| Sincronização narração × trilha × cenas | `videos/renders/final/rainv_ep04_final_sync.png` |
| Um quadro por fala | `videos/renders/final/rainv_ep04_final_narration.png` |
| Tempos | `videos/renders/final/rainv_ep04_final.timing.json` |
| Relatório de produção | `videos/renders/final/rainv_ep04_final_report.md` / `.json` |
| Prévia | `videos/renders/previews/rainv_ep04_preview.mp4` |
| Pronúncia | `videos/renders/pronuncia/ep04/relatorio.md`, `demonstracao.wav`, `falas_asr.json` |

O agente inspecionou os quadros nas folhas de contato e nos quadros extraídos das prévias e do final:

- nenhum objeto sobra de uma cena para outra;
- os textos não se sobrepõem e nada é cortado na borda;
- as legendas ocupam no máximo 2 linhas;
- a máscara fica na altura das lanes;
- o relógio é coerente: 2, salto para 5, tiques 6, 7 e 8.

Problemas encontrados nas prévias e corrigidos antes do render final:

| # | Problema | Correção |
| --- | --- | --- |
| R-1 | Eventos atrasados nas cenas 3 e 7 (as animações passavam do instante seguinte) | escalonamento menor na cena 3; tiques da cena 7 em 79,4 e 80,2 |
| R-2 | O ✕ das lanes anuladas cobria a célula A | colunas deslocadas (A −3,05 … resultado −0,3) e ✕ junto ao token |
| R-3 | Os cabeçalhos "resultado" e "kill_mask" se tocavam | máscara em x = 1,0 |
| R-4 | "ADD" encostava no entalhe da ALU compacta | ALU de 0,9 u, texto deslocado |
| R-5 | O diagrama da cena 2 estava deslocado para a esquerda | +0,7 u em x |
| R-6 | "taken = 1" encostava na moldura do zoom; o ✕ da fila tocava o 2º token | saídas do zoom recuadas; tokens da fila em 2,8 / 4,75 |
| R-7 | Setas com várias quinas não aceitavam ponta (`add_tip`) | polilinha + seta no último segmento |

A avaliação de legibilidade e estética é humana (§11).

## 6. Testes

| Verificação | Resultado |
| --- | --- |
| `videos/.venv/bin/python -m pytest` (em `videos/`) | **329 passed**, 0 falhas, 0 skipped (antes da fase: 300). Inclui `test_ep04.py` (29 testes) |
| Os 12 testes pedidos | `test_01_lane_order_l0_on_top`, `test_02_instructions_in_execute`, `test_03_operation_results`, `test_04_branch_result`, `test_05_prediction`, `test_06_divergence`, `test_07_meaning_of_1100`, `test_08_no_write_to_x8`, `test_09_recovery`, `test_10_empty_cycles_and_arrival`, `test_11_json_equals_fresh_simulation` (Icarus presente: executado), `test_12_no_out_of_order_execution` |
| Demais testes do EP04 | legendas literais, limites de leitura, rótulos do roteiro, legendas = traço, voz/trilha/mixagem iguais ao EP03, narração sem nomes de sinal, nada de "desfeito"/`redirect`, uma cena por método, durações, sem literais técnicos, geometria, componentes na área segura, linhas dos painéis, traço adulterado recusado (`kill_mask` e ALU), grupos comuns = `t1_decode_issue`, `check_tb`, manifesto |
| Testes atualizados | `test_production.py`, `test_audio.py`, `test_ep03.py`: "não implementado / sem áudio" passou de 04 para 05; renderizáveis = 01–04 |
| `sh scripts/test_cpu.sh` | **10 testes da CPU passaram** (RTL intocado) |
| `render-all` | elegibilidade conferida sem rodar (rodar rerenderizaria EP01–03): 01, 02, 03 e 04 renderizáveis; 05–07 "não implementado" |
| Escopo | `git status`: nada alterado em `src/`, `tests/` e `scripts/` da raiz; nenhum commit |

Nota sobre `test_12`: no T1, os PCs de uma mesma janela nem sempre crescem (o laço volta de 0x30 para 0x2C).
Por isso o teste confere a ordem de programa: cada lane é a instrução que segue a anterior no fluxo previsto
pelo Fetch. Também confere que as lanes válidas formam um prefixo e que a anulação só atinge lanes mais jovens.

## 7. MP4

| Item | Valor |
| --- | --- |
| Arquivo | `videos/renders/final/rainv_ep04_final.mp4` (não versionado; regenerável com `produce.py render 04`) |
| SHA-256 | `0943910c64be46c59dd9c1f131a993a03e2ae88ce5123b855129e4237d08a9fb` (8,5 MB) — re-render de 2026-12-05 após a correção do mini-mapa na abertura (antes: `8fd55199…2f58`) |
| Vídeo | 1920×1080 · 30/1 fps · **90,000 s** · **2700 quadros** · H.264 yuv420p |
| Áudio | AAC 48 kHz estéreo, 90,000 s |
| Decodificação | completa, sem erros (`ffmpeg -f null`) |
| Determinismo | dois renders finais seguidos (antes e depois de uma refatoração sem efeito visual) deram o mesmo SHA-256; o hash mudou só com a correção visual abaixo |
| Correção pós-entrega | apontada pelo dono: a barra de estágios (Fetch · Fila · Decode/Issue · Execute · Mem/WB) aparecia solta sobre o logotipo desde 1,4 s. Agora o mini-mapa entra aos 3,7 s, junto com a saída do logotipo (`scene_01_abertura`; spec `04-execute-visual.md` cena 1). Quadros 0,8–3,5 s conferidos sem a barra |
| Outros episódios | os MP4 finais do EP01–03 não foram tocados: `1cf12de0…03ce`, `7130a12e…d938`, `7f73e873…9358` (iguais antes e depois); WAVs das falas do EP01–03 iguais (md5 conferido) na entrega da Fase 9; ⚠ depois disso os WAVs do EP01–03 foram apagados do disco e o EP01 foi regerado do cache TTS por `test_cli_narration_checks_without_regenerating` (ver relatório da correção) |

## 8. Pronúncia

`produce.py pronunciation 04 --asr-python …` gera `videos/renders/pronuncia/ep04/relatorio.md` e
`demonstracao.wav`. A transcrição das 22 falas finais está em `videos/renders/pronuncia/ep04/falas_asr.json`
(faster-whisper `small`, local, sem prompt inicial).

| Verificação | Resultado |
| --- | --- |
| Marca | RAIN-V → "Rêin Fáiv" (léxico da série), fonemas `xˈeĩn fˈaiv`; transcrita "Rem 5". Status `candidata`: precisa de escuta humana |
| Termos | `kill_mask`, `ex_valid`, `wb_sel`, os hexadecimais, "1100", Fetch, branch, load/store, JAL/LUI e a sigla ALU **não são falados** (teste). "lane"/"lanes" usam o léxico (`lêin`, `lêins`) |
| Transcrição | 14 falas exatas, descontados algarismos e pontuação. Resíduos: 01a "Rem 5" (a marca); 02a "Cada **LEM**", 03a "as quatro **leis**", 06c "As **lentes**", 08a "4 **lens**" ("lane(s)", a mesma leitura do EP01–03); 03a "No **SICO** 2" ("ciclo"); 03c "cada **linha**" ("lane") |
| Reescritas por causa da transcrição | 05c "este desvio" → "o desvio" (ouvido "e se desvio"); 06a "ele não saltava" → "não haveria salto" ("soltava"); 06e "seguem" → "continuam" ("séries"); 07d "A certa" → "A correta" (ambígua com "acerta") |
| Pausas, siglas, frases longas | nenhuma fala passa de 4,2 s; sem pergunta (sem entonação interrogativa a conferir); nenhuma sigla soletrada; pausas ≥ 0,35 s entre falas |

**O agente não ouve áudio.** A transcrição automática só aponta suspeitas; nenhuma pronúncia está aprovada.

## 9. Mixagem

| Item | Valor |
| --- | --- |
| Voz | **voz R**: Piper 1.9.0, `pt_BR-cadu-medium`, `length_scale` 1,08 · `noise_scale` 0,5 · `noise_w` 0,333 · `sentence_silence` 0,22. São os valores do EP01–03 (teste), nenhuma fala com `pace` próprio, nenhum outro motor |
| Falas | 22 falas, 57,1 s de fala em 90 s. Todas as cenas têm narração, e todas as falas cabem na janela (`end_by`, fim da cena, ≥ 0,35 s entre falas). Para caber sem acelerar a voz, 03b, 04c, 07b e a penalidade (dividida em 07c + 07d) foram simplificadas |
| Trilha | "RAIN-V — Estudo" (original, `music.py`), com `[music]` e `[mix]` idênticos aos do EP03 (teste) |
| Mixagem | WAV: −16,2 LUFS · pico −2,0 dBTP · fala 18,1 dB acima da trilha (−37,0 LUFS sob a fala, −30,3 nos respiros) · limitador ≤ 1,2 dB |
| MP4 | −16,2 LUFS integrado · **LRA 6,3 LU** · pico verdadeiro −1,6 dBTP · pico de amostra −1,61 dBFS · sem clipping |
| Sincronia | correlação de cada uma das 22 falas com a faixa do MP4 ≥ 0,99, defasagem 0 ms em todas |
| Dinâmica | o LRA (6,3 LU) é menor que o do EP03 (14,2 LU) e próximo do EP02 (7,6 LU). O EP04 tem mais fala (57,1 s contra 50,7 s) e respiros mais curtos com a trilha em −11 dB. A igualdade não foi forçada; ⚠ conferir na escuta |
| Licença da trilha | **⚠ pendente** (a mesma do EP01–03): o repositório não tem LICENSE |

## 10. Desvios da especificação

| # | Desvio | Motivo | Onde |
| --- | --- | --- | --- |
| D-1 | A seta "PC ← 0x24" sai da caixa "Real" e não do token do `beq` | a seta atravessaria as colunas A/B/op da lane 1; "Real" é o alvo calculado pela branch unit da lane 1 | visual §0.3 |
| D-2 | A grade da cena 7 mostra a faixa de PCs ("0x24–0x2C", "0x30–0x3C") e não cada PC | 4 PCs em mono 26 não cabem na célula de 1,8 u sem reduzir a fonte abaixo de 26 px | visual §0.3 |
| D-3 | O `kill_mask` passa a 0000 no tique do ciclo 6 antes do fade da cena | é o valor observado no ciclo 6 (M7: valores registrados mudam no tique) | cena 6 |
| D-4 | A ALU do `beq` mostra "ADD" com 0 + 0 | é o que o RTL faz (`alu_op` = 0); o resultado aparece como "—" porque não tem destino | G3 C-07 |
| D-5 | O painel previsto × real continua na tela durante o ciclo 6, até o fim da cena | registro do que aconteceu no ciclo 5; o relógio mostra 6 | cena 6 |

## 11. Pendências humanas

| # | Pendência | Bloqueia |
| --- | --- | --- |
| H-1 | Revisão visual completa do MP4 final: legibilidade das lanes, da máscara e da grade; ritmo, cores e composição das 8 cenas | **G4** |
| H-2 | Escuta das 22 falas, em especial "Rain Five" (01a, `candidata`), "lane(s)" (02a, 03a, 03c, 06c, 08a), "ciclo dois" (03a) | **G4** |
| H-3 | Escuta da trilha e da mixagem (LRA 6,3 LU, contra 14,2 no EP03) | **G4** |
| H-4 | Confirmar as decisões do G3: durações (P-1), as duas medidas da penalidade (P-2), cena 4 estrutural (P-3), operandos por encaminhamento sem explicação (P-4) | G4 |
| H-5 | Aceite dos desvios D-1…D-5 | G4 |
| H-6 | Licença da trilha | publicação |
| H-7 | Commit das alterações pelo responsável (proveniência do render) | proveniência |

### Estado

**G4 — PENDENTE DE REVISÃO HUMANA.**

O G4 só pode ser aprovado por revisão humana. Ao aprovar, o revisor:

1. muda `g4 = "aprovado"` em `videos/episodes.toml`;
2. atualiza o status do roteiro;
3. atualiza esta seção.
