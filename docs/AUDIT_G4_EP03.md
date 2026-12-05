# G4 — Revisão do vídeo renderizado: EP03

> Portão G4 do fluxo de [agents/README.md](agents/README.md) ("vídeo = roteiro = RTL?", checklist de
> [technical-validation.md §5](videos/technical-validation.md#5-checklist-por-vídeo-renderizado)).
> Este documento registra a implementação, as verificações automáticas e as evidências.
> **A revisão visual e a escuta são humanas e ainda não foram feitas.** O agente que produziu o vídeo
> não ouve áudio; nada aqui aprova voz, pronúncia ou trilha.
>
> **Estado: G4 — PENDENTE DE REVISÃO HUMANA** (§10).

## 1. Identificação do vídeo

| Item | Valor |
| --- | --- |
| Episódio | EP03 — Decode e Issue: quem pode ir agora? |
| Roteiro | [episodes/03-decode-issue.md](videos/episodes/03-decode-issue.md) (G3 aprovado em [AUDIT_G3_EP03.md](AUDIT_G3_EP03.md)) |
| Especificação visual | [episodes/03-decode-issue-visual.md](videos/episodes/03-decode-issue-visual.md) |
| Narração | [episodes/03-decode-issue-narration.md](videos/episodes/03-decode-issue-narration.md) · fonte `videos/audio/ep03/audio.toml` |
| Implementação | `videos/src/rainv/scenes/ep03_decode_issue.py`, classe `Ep03DecodeIssue` |
| Manifesto | `videos/episodes.toml`, `[episodes.03]`: `status = "implementado"`, `g3 = "aprovado"`, `g4 = "pendente"`, dados `t1_decode_issue.json`, áudio `ep03/audio.toml` |
| Vídeo final | `videos/renders/final/rainv_ep03_final.mp4` (não versionado; regenerável com `produce.py render 03`) |
| SHA-256 | `7f73e87368f338397d9203e48a137cecc4c365e75ea3eb6b362db962f4aa9358` (8,2 MB) |
| Formato | 1920×1080 · 30/1 fps · **90,000 s** · **2700 quadros** · H.264 (yuv420p) · AAC 48 kHz estéreo, 90,000 s |
| Data | 2026-12-05 |
| RTL | `src/` não foi alterado; traço gerado por simulação do RTL atual (`rtl_dirty: false`, `2d61cd6`) |
| Repositório | `bb9a7ca` + alterações locais não commitadas (a tarefa proíbe commits) |
| Ambiente | CPython 3.12.3 · Manim Community 0.22.1 · FFmpeg 6.1.1 · Piper 1.9.0 · Icarus Verilog 12.0 |
| Fontes | Inter (sans) e JetBrains Mono (mono), sem fonte substituta |
| Identidade | mesma abertura (`RainVLogo`, `intro_animations`), mini-mapa, relógio, paleta `rainv.theme`, tokens, painéis Verilog e faixa de legendas do EP01/EP02; lane 0 em cima |

## 2. Correspondência com o roteiro

8 cenas, nos tempos exatos do roteiro (relatório de tempos: 8/8 "ok", nenhum evento atrasado):

| Cena | Tempo | Conteúdo | Ciclos (T1) |
| --- | --- | --- | --- |
| 1 Abertura | 0–4 s | logotipo, título, mini-mapa com Decode/Issue aceso | — |
| 2 Janela e decoders | 4–16 s | fila do ciclo 2 com a janela (4 entradas a partir de `head`), 4 decoders, `0x002082b3` nos 6 campos, `instruction_decoder.v:21-23` | 2 |
| 3 Oito leituras | 16–28 s | 8 chips rs1/rs2 → banco x0…x7, pulsos de volta, x0 "sempre 0", `register_bank.v:26-28` | 2 |
| 4 Todas independentes | 28–40 s | tabela decodificada, 6 comparações "≠", `raw_group` 0000, `issue_valid` 1111, tique: as 4 vão para Execute | 1 → 2 |
| 5 Dependência | 40–58 s | setas x5 (L0 → L1) e x6 (L1 → L2), "=" em (0,1) e (1,2), `raw_group` 0110, `beq` sem dependência, `dependency_checker.v:25-26` | 2 |
| 6 Emissão em prefixo | 58–74 s | "prontas" 1001, cadeia trava em L1, `issue_valid` 0001, "pronta, mas espera", `issue_unit.v:24-25`, tique: só L0 sai, as demais sobem em ordem | 2 → 3 |
| 7 A janela anda | 74–85 s | fila do ciclo 3 (ocupação 7), tique com pop 1 / push 0, máscaras 0010/0001 → 0000/1111, "emitidas por ciclo" 4 · 1 · 1 · 4, "máximo 4", descarte de 0x20/0x24, `issue_unit.v:39` | 3 → 4 |
| 8 Encerramento | 85–90 s | resumo, "Próximo: Execute — quatro ALUs e a hora da verdade" | — |

### O caso central `raw_group = 0110` (ciclo 2)

| Lane | PC | Instrução | rd | rs1 | rs2 | Dependência | `raw_group` | prontas | prefixo | `issue_valid` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| L0 | 0x10 | add x5, x1, x2 | x5 | x1 | x2 | — | 0 | 1 | passa | 1 |
| L1 | 0x14 | add x6, x5, x3 | x6 | **x5** | x3 | x5 de L0 | 1 | 0 | **trava** | 0 |
| L2 | 0x18 | add x7, x6, x4 | x7 | **x6** | x4 | x6 de L1 | 1 | 0 | — | 0 |
| L3 | 0x1C | beq x0, x0, 0x24 | — | x0 | x0 | nenhuma (`reg_write` = 0) | 0 | 1 | — | 0 |

Palavras na ordem do RTL (lane 3 à esquerda): `raw_group` = `0110` (L1 e L2), prontas = `1001`,
`consumed` = `0001`, `issue_valid` = `0001`, `issue_count` = 1, `pending_block` = `0000`, `stall` = 0.
Depois da decisão (ciclo 3): Execute recebe só 0x10; a fila tem 7 entradas (head 5, tail 4: 14 18 1C 20 24 28 2C),
e a janela do ciclo 3 é 14 18 1C 20 — as três bloqueadas, na mesma ordem, mais `addi x8`.

- **Textos:** `CAPTIONS` e `LABELS` são cópias literais do roteiro (teste). Todas as legendas têm ≤ 12 palavras e ≤ 11 u.
- **Legendas × traço:** "Ciclo 1", `issue_valid = 1111`, `raw_group = 0110`, `issue_valid = 0001 · issue_count = 1` e a nota de descarte são conferidos contra o traço (`test_ep03.py`).
- **Restrições:**

| Restrição | Como o vídeo a respeita |
| --- | --- |
| Emissão só em prefixo, nada ultrapassa | cadeia com cadeado em L1; `beq` pronto e esmaecido com "pronta, mas espera"; tique leva só L0 |
| Quatro máscaras distintas | colunas `raw_group`, "prontas", `issue_valid` e os elos da cadeia, lado a lado na altura das lanes |
| Nenhum "recurso" inventado | só operandos (`pending_block`, EP05) e dependência; 8 portas de leitura sem disputa |
| Stall é regra, não evento do T1 | painel `stall_request` + legenda no condicional |
| EP04 não é antecipado | só a nota "(EP 04)" sobre o descarte |
| Valores do traço intactos | nenhum valor editado; o carregamento recusa traço adulterado (teste) |

## 3. Dados técnicos utilizados

| Arquivo | Origem | Classe |
| --- | --- | --- |
| `videos/data/t1_decode_issue.json` (sha256 `aee8ad80…a978`) | `tools/extract_trace.py --frontend --decode` sobre `tools/trace_tb.v +frontend +decode` (Icarus, RTL sem alteração). Grupos padrão idênticos aos de `t1_canonical.json`, `x_*` do front-end idênticos aos de `t1_frontend.json`, e os novos `x_decode` e `x_issue` | **observado** |
| `rainv.utils.decode_issue` | comparações `j < l`, "prontas", prefixo, desmontagem e campos binários, sempre conferidos contra o sinal observado correspondente | **derivado** (tabela `PROVENANCE`) |

Tabela F do roteiro, conferida por teste:

| Ciclo | Janela | `raw_group` | prontas | `issue_valid` | `issue_count` |
| --- | --- | --- | --- | --- | --- |
| 1 | 00 04 08 0C | 0000 | 1111 | 1111 | 4 |
| 2 | 10 14 18 1C | 0110 | 1001 | 0001 | 1 |
| 3 | 14 18 1C 20 | 0010 | 1101 | 0001 | 1 |
| 4 | 18 1C 20 24 | 0000 | 1111 | 1111 | 4 |

Os arquivos `t1_canonical.json` e `t1_frontend.json` foram regenerados com o tracer novo e saíram **byte a byte
iguais** (o `+decode` só acrescenta a linha `D` quando pedido).

## 4. Componentes implementados

Reutilizados: `RainVLogo`/`intro_animations`, `PipelineMiniMap`, `ClockIndicator`, `InstrToken` (novo modo
`decode`), `StageBlock`, `QueueBuffer` (parâmetro novo `dest_color`, padrão inalterado), `BitMask`,
`VerilogPanel` (parâmetro novo `ligatures`, padrão inalterado), `DataFlowArrow`, `CaptionBand`, `Timeline`,
`Dim`, `later`, `CrossFade`.

Novos (`videos/src/rainv/components/decode.py`):

| Componente | O que garante |
| --- | --- |
| `DecodeTable` | uma linha por lane na altura de `layout.lane_y`; "—" para campo que não gera dependência; `set_fields` troca de ciclo animando só as células que mudam e desfaz as marcas (M9) |
| `CompareMatrix` | só as 6 comparações `j < l` do RTL |
| `MaskColumn` | um bit por lane, na altura da lane; rodapé com a palavra na ordem do RTL |
| `PrefixChain` | os elos acendem de L0 para baixo e param na primeira lane não consumida, com cadeado (M4) |
| `BinaryFields` | palavra de 32 bits nos campos do tipo R com nomes e significados |
| `RegisterReadPorts` | banco x0…x7, setas de leitura e pulsos de volta |

Módulo de dados novo: `videos/src/rainv/utils/decode_issue.py` (`DecodeIssueTrace`, `bits`, `prefix`, `fields`).

## 5. Resultados dos testes

| Verificação | Resultado |
| --- | --- |
| `videos/.venv/bin/python -m pytest` (em `videos/`) | **300 passed**, 0 falhas, 0 skipped (antes da fase: 261). Inclui `test_ep03.py` (39 testes) |
| `sh scripts/test_cpu.sh` | **10 testes da CPU passaram** (sem regressão; RTL intocado) |
| Testes atualizados | `test_production.py` e `test_audio.py`: os casos "episódio não implementado/sem áudio" passaram de 03 para 04, e "só 01 e 02 renderizáveis" virou "01–03" |
| `test_ep03.py` | textos, leitura, estrutura, literais, geometria, ciclos, Tabela F, fila, ordem dos bits, 0110, quatro máscaras, fórmula das comparações, prefixo, emissão nunca fora de ordem, bloqueadas preservadas, Execute = prefixo, stall, traço adulterado recusado, campos, ROM, 8 leituras, dados × `t1_frontend`/`t1_canonical`, `check_tb`, **JSON = simulação nova do RTL**, componentes, manifesto |
| `produce.py render 03` → validação | 1920×1080 · 30/1 · 90,000 s · 2700 quadros · h264/yuv420p · decodificação completa sem erros |
| `produce.py preview 03` | 854×480 · 30/1 · 2700 quadros · 8/8 cenas "ok" |
| `produce.py validate 03` / `report 03` | 8/8 "ok"; "Validações: OK · G4 PENDENTE DE REVISÃO" |
| `render-all` | elegibilidade conferida sem rodar (rodar rerenderizaria EP01/EP02): 01, 02 e 03 renderizáveis; 04–07 ignorados ("não implementado"). Teste `test_only_ep01_to_ep03_renderable` |
| EP01 / EP02 | MP4 finais não tocados: SHA-256 `1cf12de0…03ce` e `7130a12e…d938` (inalterados); falas sem mudança (hash dos WAVs igual antes e depois) |
| Escopo | `git status`: nada alterado em `src/`, `tests/` e `scripts/` da raiz; nenhum commit |

## 6. Evidências de renderização

| Evidência | Caminho |
| --- | --- |
| Vídeo final | `videos/renders/final/rainv_ep03_final.mp4` |
| Folha de contato | `videos/renders/final/rainv_ep03_final_contact.png` |
| Sincronização narração × trilha × cenas | `videos/renders/final/rainv_ep03_final_sync.png` |
| Um quadro por fala | `videos/renders/final/rainv_ep03_final_narration.png` |
| Tempos | `videos/renders/final/rainv_ep03_final.timing.json` |
| Relatório de produção | `videos/renders/final/rainv_ep03_final_report.md` / `.json` |
| Prévia | `videos/renders/previews/rainv_ep03_preview.mp4` |

Inspeção dos quadros pelo agente (folhas de contato e quadros extraídos das prévias e do final):

- nenhum objeto sobra de uma cena para outra (transições com um `FadeOut` por objeto, G-10 do EP02);
- textos sem sobreposição; legendas em no máximo 2 linhas; nada cortado na borda;
- máscaras legíveis: bits mono em células de 0,42 u, palavra do RTL no rodapé, "L3…L0" sob a primeira.

Problemas encontrados nas prévias e corrigidos antes do render final:

| # | Problema | Correção |
| --- | --- | --- |
| R-1 | Cena 2: o nome dos campos começava antes do fim da abertura binária (evento atrasado) | nomes em 10,1 s |
| R-2 | Cena 5: as setas de dependência terminavam na borda esquerda e cruzavam a célula `rd` do consumidor | da base de `rd` ao topo de `rs1` |
| R-3 | Cena 6: no tique para o ciclo 3, campos ficavam com o valor do ciclo 2 e alguns textos apagados (`CrossFade` e "desmarcar" animando o mesmo texto) | `DecodeTable` guarda os valores e as marcas; `set_fields` faz as duas coisas numa animação só |
| R-4 | "L3…L0" colidia com "j < l" e com o painel da cena 6 | sob a palavra; painel da cena 6 com topo em −1,2 |
| R-5 | Ligaduras da JetBrains Mono nos painéis (`!=` → ≠) | `ligatures=False` (marcação Pango `calt 0, liga 0`; `disable_ligatures` do Manim não desliga `calt`) |
| R-6 | Cena 7: "máximo 4" cortado na borda direita | abaixo do quadro |
| R-7 | Cena 5: a legenda 04b continuava na tela junto com 05a | legendas limpas no tique da cena 4 |
| R-8 | Moldura dos decoders encostava em "L0…L3" | x ∈ [−6,18; −3,82] |

A avaliação de legibilidade e estética é humana (§10).

## 7. Relatório de áudio

| Item | Valor |
| --- | --- |
| Voz | **voz R**: Piper 1.9.0, `pt_BR-cadu-medium`, `length_scale` 1,08 · `noise_scale` 0,5 · `noise_w` 0,333 · `sentence_silence` 0,22 — os mesmos valores do EP01/EP02 (teste). Nenhum outro motor usado |
| Falas | 18 falas, 50,7 s de fala em 90 s. Todas as cenas têm narração; todas cabem na janela (`end_by`, fim da cena, ≥ 0,35 s entre falas). Velocidade inalterada: 07b e 06c foram simplificadas para caber |
| Trilha | "RAIN-V — Estudo" (original, `music.py`), mesmos `[music]` e `[mix]` do EP02 |
| Mixagem | WAV: −16,2 LUFS · pico −2,0 dBTP · fala 18,1 dB acima da trilha (−36,7 LUFS sob a fala, −29,6 nos respiros) · limitador ≤ 1,7 dB |
| MP4 | AAC LC 48 kHz estéreo · −16,3 LUFS integrado · LRA 14,2 LU · pico verdadeiro −1,5 dBTP (no limite de −1,5) · pico de amostra −1,53 dBFS · sem clipping · correlação com a mixagem 0,9996, defasagem 0 ms |
| Observação | o LRA (14,2 LU) é maior que o do EP02 (7,6 LU): há menos fala (50,7 s contra 54,3 s) e mais respiros com a trilha em −11 dB. ⚠ conferir na escuta |
| Licença da trilha | **⚠ pendente** (a mesma do EP01/EP02): o repositório não tem LICENSE |

## 8. Verificação de pronúncia

`produce.py pronunciation 03 --asr-python …` → `videos/renders/pronuncia/ep03/relatorio.md` e
`demonstracao.wav`. Transcrição das 18 falas finais: `videos/renders/pronuncia/ep03/falas_asr.json`
(faster-whisper `small`, local, sem prompt inicial).

| Verificação | Resultado |
| --- | --- |
| Marca | RAIN-V → "Rêin Fáiv" (léxico da série), fonemas `xˈeĩn fˈaiv`; transcrita "Rain5". Status `candidata`: precisa de escuta humana |
| Termos | "Decode", "Issue", "RAW", `issue_count`, `issue_valid`, stall, x5/x6 e as máscaras **não são falados** (teste); "registradores" e "registrador zero" em português; "lane" (02b) pelo léxico (`lêin`, aprovada no EP01). RISC-V, Pipeline e IPC não aparecem na fala deste episódio |
| Transcrição | 13 falas exatas a menos de algarismos e pontuação. Resíduos: 01a "Rain5" (a marca); 02b "um por **lenho**" ("lane"); 04a "o que **o outro** escreve" ("outra"); 06b "segura seguintes" (sem "as"); 07b "saem **às** 4" (homófono) |
| Reescritas por causa da transcrição | 03a "Cada lane lê" → "Cada uma pede" (ouvida "Cada lenda é", depois "Cada lei impede"); 04a/05a/05c "lê" → "usa" ("leu", "lei é", "leva"); 05c "só usa o" → "usa só o" ("só o uso"); 07b "No ciclo quatro, saem quatro" → "Depois, saem as quatro" ("Musico 4"); 08a "e emitir" → ", emitir" ("e me tira") |

**O agente não ouve áudio.** A transcrição automática só aponta suspeitas; nenhuma pronúncia está aprovada.

## 9. Desvios da especificação

| # | Desvio | Motivo | Onde está registrado |
| --- | --- | --- | --- |
| D-1 | Painéis Verilog sem ligaduras (`ligatures=False`) | o código precisa aparecer como no arquivo | G3 V-16, visual §0.3 |
| D-2 | A cena 6 tem 4 falas curtas (06a–06d) em vez de 3; 06d ("Só a primeira sai.") acompanha a legenda 06c | as quatro máscaras precisam de uma fala cada, e as frases longas não cabiam | `audio.toml`, narração §3 |
| D-3 | A narração descreve as instruções pela posição ("a primeira", "a segunda") e não diz x5/x6 | inteligibilidade (registradores e máscaras ditos pelo TTS são ambíguos) | narração §1 |
| D-4 | A tabela da cena 4–6 mostra rd "—" para o `beq` (o campo rd da palavra vale 8) | `reg_write` = 0: o campo não gera dependência | visual §0.2, G3 V-09 |

## 10. Pendências de revisão humana

| # | Pendência | Bloqueia |
| --- | --- | --- |
| H-1 | Revisão visual completa do MP4 final: legibilidade das máscaras, ritmo, cores, composição das 8 cenas | **G4** |
| H-2 | Escuta das 18 falas, em especial "Rain Five" (01a, `candidata`), "lane" (02b), "o que outra escreve" (04a) e "segura as seguintes" (06b) | **G4** |
| H-3 | Escuta da trilha e da mixagem (LRA 14,2 LU; pico verdadeiro no limite de −1,5 dBTP) | **G4** |
| H-4 | Confirmar o salto M8 para trás no início da cena 4 (G3 P-1) e a coluna "prontas" derivada (G3 P-2) | G4 |
| H-5 | Aceite dos desvios D-1…D-4 | G4 |
| H-6 | Ligaduras nos painéis já renderizados do EP01/EP02 (G3 P-3): manter ou rerenderizar | fora do EP03 |
| H-7 | Licença da trilha | publicação |
| H-8 | Commit das alterações pelo responsável (proveniência do render) | proveniência |

### Estado

**G4 — PENDENTE DE REVISÃO HUMANA.**

O G4 só pode ser aprovado por revisão humana. Ao aprovar, o revisor:

1. muda `g4 = "aprovado"` em `videos/episodes.toml`;
2. atualiza o status do roteiro;
3. atualiza esta seção.
