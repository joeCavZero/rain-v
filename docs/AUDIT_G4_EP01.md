# G4 — Revisão do vídeo renderizado: EP01

> Portão G4 do fluxo de [agents/README.md](agents/README.md) ("vídeo =
> roteiro = RTL?", checklist de [technical-validation.md §5](videos/technical-validation.md#5-checklist-por-vídeo-renderizado)).
> Este documento registra a implementação, as verificações automáticas e
> as evidências. **A revisão visual é humana e ainda não foi feita.**
>
> **Estado: G4 PENDENTE DE REVISÃO HUMANA** (ver §H). Atualizado em
> 2026-12-04 com o refinamento audiovisual (logotipo corrigido, narração
> pt-BR e trilha original): ver §I.

## A. Identificação

| Item | Valor |
| --- | --- |
| Episódio | EP01 — RAIN-V: quatro instruções por ciclo |
| Roteiro | [episodes/01-overview.md](videos/episodes/01-overview.md) (status `implementado`; G1/G2 em [AUDIT_G1_G2.md](AUDIT_G1_G2.md); G3 aprovado em [AUDIT_G3_EP01.md](AUDIT_G3_EP01.md)) |
| Especificação visual | [episodes/01-overview-visual.md](videos/episodes/01-overview-visual.md) |
| Implementação | `videos/src/rainv/scenes/ep01_overview.py`, classe `Ep01Overview` |
| Manifesto | `videos/episodes.toml`, `[episodes.01]` (`status = "implementado"`, `g3 = "aprovado"`, `g4 = "pendente"`) |
| Vídeo final | `videos/renders/final/rainv_ep01_final.mp4` (não versionado; regenerável), **com áudio** desde o refinamento (§I) |
| SHA-256 do vídeo | `71ba2b1d300dfcae09b85dd9a1ac678b29674b765cb0a810f974d9a4b5484b45` (versão com áudio, §I). Versão anterior, sem áudio: `d7065c35…76b91` |
| Data | 2026-12-04 |
| RTL | commit `2d61cd6` (traços T1/T4 com `rtl_dirty: false`); `src/` não foi alterado |
| Repositório no render | `01d6a99` + alterações não commitadas desta tarefa (nenhum commit foi feito) |
| Ambiente | CPython 3.12.3 · Manim Community 0.22.1 · FFmpeg 6.1.1 · Pillow 13.0.0 · Ubuntu 24.04 |
| Fontes | Inter 4.0 (sistema) e JetBrains Mono 2.304 (usuário). Nenhuma fonte substituta no render final |

## B. Implementação

### B.1 Arquivos

| Área | Arquivos |
| --- | --- |
| Episódio | `scenes/ep01_overview.py`: `CAPTIONS`/`LABELS` literais, 8 métodos `scene_NN_*` (cada um com `# Roteiro:`), geometria específica do EP01 como constantes nomeadas |
| Componentes | `components/`: pipeline (`LaneStack`, `Block`, `StageBlock`, `InstructionQueue`, `DataFlowArrow`, `PipelineView`, `PipelineMiniMap`), instruction (`InstrToken`, `ValueTag`), clock (`ClockIndicator`, `CycleCounter`, `IllustrativeSeal`), registers (`RegisterFile`, `BitMask`), verilog (`VerilogPanel`), caption (`CaptionBand`), icons, anim (`CrossFade`, `Shake`), brand (logotipo) |
| Utilitários | `layout.py`; `utils/timing.py` (`Timeline`), `utils/traces.py` (`TracePlayer`), `utils/rv32.py`, `utils/storyboard.py`, `utils/text.py` |
| Produção | `production/` (manifesto, mídia, durações, folha de contato, relatório, pipeline); `tools/produce.py`, `check_durations.py`, `contact_sheet.py`, `production_report.py` |
| Dados | `data/t1_canonical.json` regenerado com a ROM (`program`); novo `data/t4_benchmark.json` (`tools/extract_benchmark.py`); `trace.py` valida `program` e expõe `Trace.rom()` |
| Testes | `test_traces.py`, `test_timing.py`, `test_components.py`, `test_ep01.py`, `test_production.py`, `test_docs_links.py`; `test_data.py` ampliado |

### B.2 Convenções M1–M10 ([visual-style.md §7.1](videos/visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios))

| # | Onde | Implementação |
| --- | --- | --- |
| M1 | cena 5 (44,6 s) e novos fantasmas a cada tique | `InstrToken.appear()`: FadeIn + escala 0,95, 0,5 s; só os slots do grupo de fetch do traço |
| M2 | todos os tiques das cenas 5 e 6 | `InstrToken.morph()`: translação + troca de cor/modo, 0,7 s, todos juntos e **só** no tique; destino calculado pelo `TracePlayer`. Teste de não ultrapassagem: `test_player_uids_stable_and_in_order` |
| M3 | cena 5 (50,9 s) | `ValueTag`s 1–4 entre tiques, L0→L3 a cada 0,1 s, valores de `ex.result` do ciclo 2 |
| M4 | cena 6 (65,0 s) | cadeado em L1 + `Shake` 2× do token; L2–L3 a 30% + "esperam"; nada se move até o tique |
| M5 | — | não ocorre no EP01 (nenhum kill nos ciclos mostrados) |
| M6 | cena 5 (53,9 s e 57,9 s) | `retire_valid` acende em `SIG_OK` entre tiques; no tique que encerra o ciclo 3 os tokens descem ao banco e se dissolvem; células piscam `ST_MEMWB` com os valores de `wb.data` |
| M7 | 4 tiques da cena 5 e 1 da cena 6 | `ClockIndicator.tick()` (número 0,3 s + flanco `BRAND_CYAN`) e borda de cada bloco visível pisca (contorno sobreposto, 0,15 s) |
| M8 | cena 6 (62,0 s) | `ClockIndicator.jump_to(2)`: troca cruzada 0,5 s, **sem** flanco nem borda — o salto 4 → 2 não é animado como tique |
| M9 | cenas 5 e 6 | `BitMask.set_bits` anima só os bits que mudam; `VerilogPanel.highlight` (faixa entra da esquerda, demais linhas a 50%); os dois "x5" em `SIG_STALL` + seta curva sólida |
| M10 | cenas 5 e 6 | instruções reais fora de foco como fantasmas (só contorno `TEXT_DIM` a 30%, sem texto), seguindo o traço — p.ex. 7 fantasmas na Fila no ciclo 3, `0x20` entrando em L3 na cena 6 |

### B.3 Decisões e desvios em relação à especificação

| # | Item | Especificação | Implementado | Motivo |
| --- | --- | --- | --- | --- |
| D-1 | Cena 3: espera dos tokens antes das lanes | x = −2,4 | x = −2,8 | em −2,4 o token (1,6 u) cobriria os rótulos L0–L3 em x ≈ −1,65 |
| D-2 | Cena 8: escala do mini-mapa | 2,5 | 2,4 | a 2,5 o mini-mapa mede 13,70 u, mais que a área útil (13,22 u); a 2,4 mede 13,15 u (teste `test_outro_minimap_fits_safe_area`) |
| D-3 | Cena 4: legendas de bloco | Inter 30 (peso não especificado) | estilo `label` (Inter Medium 30) | única escala de 30 px sans do `theme.TYPE_SCALE`; não foi criado estilo novo |
| D-4 | Logotipo | redesenho vetorial de `docs/assets/rain-v-logo.png` para fundo escuro | `components/brand.py` (chip, "V" com barra ciano, 3 gotas; só cores `BRAND_*`). **Gotas e trilhas corrigidas no refinamento (§I.1)** | **nova proposta pendente de aprovação visual neste G4** |
| D-5 | Texto das instruções | tabela do roteiro | desmontagem da ROM gravada no traço (`rv32.decode`) | evita cópia manual; resultado idêntico ao roteiro (`add x5,x1,x2`, `beq x0,x0,0x24`) |
| D-6 | Cena 5: descida dos tokens ao banco (57,9 s) | "descem até o banco" | trajetória direta de Memory/Writeback até a célula (diagonal sobre a vista) | o banco fica em R-MID à esquerda (x ∈ [−6,2; −2,6]); avaliar no G4 |

Observação para o Architecture Analyst (sem efeito no EP01): a ROM de T1
em `0x34` desmonta como `jal x0, 0x34` (alvo absoluto = o próprio PC);
a tabela de [reference-traces.md §1](videos/reference-traces.md) mostra
`jal x0, 0` (deslocamento). As duas formas descrevem a mesma instrução;
só a notação difere. Essa instrução não aparece no EP01.

## C. Rastreabilidade

| Cena (tempo) | Conteúdo técnico | Origem | Verificação |
| --- | --- | --- | --- |
| 1 (0–4 s) | título | `CAPTIONS["01a"]` = roteiro | `test_captions_are_verbatim_from_storyboard` |
| 2–3 (4–26 s) | `addi x1..x4` (ilustrativo, selo) | ROM de T1 (pc 0x00–0x0C), grupo de fetch do ciclo 0 | `test_decode_addi`, `test_player_ep01_states` |
| 4 (26–44 s) | 4 estágios + Fila de 8 células, separada | `layout.PIPE_COLUMNS`, `QUEUE_DEPTH = 8` | `test_pipeline_view_queue_is_not_a_stage` |
| 5 (44–62 s) | ciclos 0→4: posições de cada instrução | `TracePlayer` sobre `t1_canonical.json` (modelo conferido a cada ciclo contra `queue.occupancy`, `window.pc`, `ex.*`, `mem.*`) | `test_player_*`, `test_t1_matches_reference_traces_table`, `test_t1_matches_cpu_testbench` |
| 5 | resultados 1, 2, 3, 4 em EX no ciclo 2 | `ex.result` do ciclo 2 | `test_t1_ep01_values` |
| 5 | `retire_valid` 0000 → 1111 enquanto o relógio mostra 3 | `retire.valid` dos ciclos 0 e 3 | idem |
| 5 | x1..x4 = 1, 2, 3, 4 só no tique que encerra o ciclo 3 | `register_writes(3)` (`wb.write_enable/rd/data`); nenhuma escrita antes (`register_writes(2) == {}`) | `test_player_register_writes_only_at_cycle3` |
| 5 | `central_processing_unit.v:293-294` | lido de `src/` em tempo de render, âncora `assign retire_valid = mem_valid;` | `test_verilog_snippet_anchor` |
| 6 (62–74 s) | janela do ciclo 2, `issue_valid = 0001`, RAW x5 L0→L1 | `window.pc`, `issue.valid`, `issue.raw_group` + decodificação da ROM (`raw_producer(2, 1) = (0, 5)`) | `test_player_issue_decision_cycle2` |
| 6 | ciclo 3: L0 em EX; demais sobem; `0x20` entra | `TracePlayer.state(3)` | `test_player_ep01_states` |
| 7 (74–85 s) | IPC 3,73 e 0,99 | `t4_benchmark.json`: 194/52 e 131/132, calculados na cena e conferidos com o texto do roteiro (a cena falha se divergirem) | `test_benchmark_t4`, `test_ipc_caption_matches_benchmark_data` |
| 8 (85–90 s) | resumo e próximo episódio | `CAPTIONS["08a"/"08b"]` | `test_captions_are_verbatim_from_storyboard` |

A cena não contém PCs, máscaras nem valores literais (`test_no_technical_literals_in_scene`).

## D. Verificações automáticas

| Verificação | Resultado |
| --- | --- |
| `videos/.venv/bin/python -m pytest` (de `videos/`) | **156 passed**, 0 skipped após o refinamento (eram 129; +6 do logotipo em `test_brand.py`, +21 de áudio em `test_audio.py`); inclui os MP4s de prévia e final com áudio |
| `sh scripts/test_cpu.sh` (RTL, sem alterações) | 10 testes da CPU passaram |
| `produce.py doctor` | ambiente pronto (Python 3.12.3, Manim 0.22.1, FFmpeg, Pillow, Inter + JetBrains Mono oficiais, cena importável, dados válidos) |
| `produce.py render 01` → validação | 1920×1080 · 30/1 fps · **90,000 s** · **2700 quadros** decodificados · h264/yuv420p · decodificação completa sem erros · faixa AAC 48 kHz estéreo de 90,000 s, −16,3 LUFS, −2,0 dBTP (§I.5) |
| Tempos por cena (planejado × quadros × Manim × MP4) | 8/8 cenas "ok"; início e fim de cada cena exatamente nos tempos do roteiro (0, 4, 14, 26, 44, 62, 74, 85, 90 s); nenhum evento atrasado; tempo do Manim = 90,0000 s |
| Reprodutibilidade | `produce.py render-all` renderizou o EP01 de novo: SHA-256 idêntico; 02–07 ignorados com o motivo ("não implementado") |
| `produce.py preview 01` | 854×480 · 30/1 fps · 90,000 s · 2700 quadros · mesmas 8/8 cenas "ok" |
| Textos | `CAPTIONS` e `LABELS` = roteiro (teste); legendas ≤ 12 palavras e ≤ 11 u (impostos por `CaptionBand`) |
| Cores | nenhuma cor fora de `rainv.theme` em componentes, cenas e layout (teste) |
| Links dos `.md` de `docs/` e `videos/` | todos resolvem (arquivo e âncora; `test_docs_links.py`) |
| Escopo | `git status`: nada alterado em `src/`, `tests/` (raiz) e `scripts/`; nenhum commit |

## E. Revisão visual (humana)

Observações do implementador sobre os quadros (não substituem o G4):

- Todos os textos legíveis na prévia 854×480; no máximo 2 linhas de legenda.
- A Fila aparece como coluna estreita de 8 células, nunca como 5º estágio.
- Ghosts presentes onde o traço tem instruções fora de foco.
- Transição 4→5 preservada: o diagrama da cena 4 continua, só chegam o
  relógio, o banco e a máscara.

Critérios para o revisor (cada um ⚠ pendente de revisão humana):

| # | Critério (01-overview-visual.md) | Situação |
| --- | --- | --- |
| E-1 | Cena 1: gotas, chip e "V" só em `BRAND_*`; título legível ≥ 2,0 s; logotipo aceitável (D-4, nova versão §I.1) | ⚠ pendente |
| E-2 | Cena 2: um token por vez na CPU; contador muda só quando um token sai; R-TOP livre | ⚠ pendente |
| E-3 | Cena 3: L0 em cima; 4 tokens com mesmo início e fim; "ciclos: 1" após "ciclos: 4"; desvio D-1 aceitável | ⚠ pendente |
| E-4 | Cena 4: só 1 legenda de bloco a 100% por vez; Fila visivelmente diferente; cores do §2.2 | ⚠ pendente |
| E-5 | Cena 5: banco muda só no tique que encerra o ciclo 3; `1111` só com o relógio em 3; fantasmas corretos; ≤ 3 destaques; trajetória de D-6 aceitável | ⚠ pendente |
| E-6 | Cena 6: no ciclo 2 nenhum token se move (decisão = ícones); só L0 vai a Execute e só no tique; sem troca de posição relativa; salto 4→2 sem tique | ⚠ pendente |
| E-7 | Cena 7: barras proporcionais (3,73/4 e 0,99/4); vírgula decimal; rodapé presente toda a cena | ⚠ pendente |
| E-8 | Cena 8: mini-mapa centralizado (escala 2,4, D-2); pausa final ≥ 2,67 s | ⚠ pendente |
| E-9 | Ritmo geral, legibilidade em celular, ausência de "slides estáticos" | ⚠ pendente |
| E-10 | Narração: voz natural, masculina, pt-BR, sem palavras cortadas, sem antecipar eventos; pronúncia de "RAIN-V" (§I.3) | ⚠ pendente |
| E-11 | Trilha: agradável, discreta, sem distrair; volume adequado com e sem fala; fades e ducking sem "bombeamento" (§I.4) | ⚠ pendente |

## F. Evidências

Arquivos gerados (em `videos/renders/`, ignorados pelo Git; regenerar com
`videos/tools/produce.py render 01`, `contact-sheet 01`, `report 01`):

| Evidência | Caminho |
| --- | --- |
| Vídeo final | `videos/renders/final/rainv_ep01_final.mp4` (6,7 MB com áudio, SHA-256 acima) |
| Sincronização (linha do tempo; quadro por fala) | `videos/renders/final/rainv_ep01_final_sync.png` (cópia versionada: [assets/audit/ep01-sincronizacao-audio.png](assets/audit/ep01-sincronizacao-audio.png)) · `rainv_ep01_final_narration.png` |
| Mixagem e medições | `videos/renders/audio/rainv_ep01_mix.wav` / `rainv_ep01_mix.json` |
| Logotipo antes/depois | [assets/audit/ep01-logo-antes-depois.png](assets/audit/ep01-logo-antes-depois.png); folha completa em `videos/renders/logo/logo_folha.png` (`tools/logo_sheet.py`) |
| Tempos do render final | `videos/renders/final/rainv_ep01_final.timing.json` |
| Folha de contato final (56 quadros nos instantes da especificação) | `videos/renders/final/rainv_ep01_final_contact.png` |
| Relatório de produção | `videos/renders/final/rainv_ep01_final_report.md` / `.json` |
| Prévia 854×480 + folha de contato + relatório | `videos/renders/previews/rainv_ep01_preview.*` |

Reproduzir as verificações:

```sh
videos/.venv/bin/python videos/tools/produce.py validate 01
videos/.venv/bin/python videos/tools/check_durations.py 01
(cd videos && .venv/bin/python -m pytest)
```

## G. Pendências

| # | Pendência | Bloqueia |
| --- | --- | --- |
| G-1 | Revisão visual humana dos critérios E-1…E-9 | aprovação do G4 |
| G-2 | Aprovação (ou correção) do logotipo vetorial (D-4), agora na versão corrigida de §I.1 | aprovação do G4 |
| G-3 | Aceite dos desvios D-1, D-2, D-3 e D-6 | aprovação do G4 |
| G-4 | Commit das alterações (a tarefa proibia commits; o render registra `01d6a99` + alterações locais) — após o commit, renderizar de novo para que o relatório cite um commit limpo | registro de proveniência |
| G-5 | Notação do `jal` em `reference-traces.md` (observação da §B.3) | não (EP01 não mostra a instrução) |
| G-6 | Episódios 02–07: G3 pendente; registrados como `planejado` no manifesto | não para o EP01 |
| G-7 | Escuta humana da narração e da trilha (E-10, E-11): o implementador não ouve o áudio; a verificação foi feita por medição e transcrição automática (§I.3–I.5) | aprovação do G4 |
| G-8 | Pronúncia da marca: "RAIN-V" lido como "Rêin vê" (léxico do `audio.toml`) | aprovação do G4 |
| G-9 | Licença da trilha original: o repositório não tem LICENSE; definir a licença do projeto (a trilha a segue) | publicação do vídeo |

## H. Estado

**G4 PENDENTE DE REVISÃO HUMANA.**

A implementação e as verificações automáticas estão completas e sem
falhas conhecidas. O G4 só pode ser aprovado por revisão humana; ao
aprovar, o revisor atualiza `g4 = "aprovado"` em `videos/episodes.toml`,
o status do roteiro (`publicado`) e esta seção.

## I. Refinamento audiovisual (2026-12-04): logotipo, narração e trilha

Pedido do responsável: corrigir as gotas do logotipo, acrescentar narração
masculina em pt-BR e uma trilha instrumental discreta, **sem alterar** o
conteúdo técnico, os exemplos de execução, os tempos das cenas ou a CPU.
Nada mudou na cena além do desenho do logotipo: textos, valores do traço,
tempos e as convenções M1–M10 são os mesmos (8/8 cenas "ok", 2700 quadros).

### I.1 Logotipo (D-4, nova proposta)

| Antes | Depois |
| --- | --- |
| Cada gota era um `Union` de círculo e triângulo. A operação booleana deixava uma **lua crescente vazada** entre o triângulo e o círculo, visível em todos os tamanhos. | Cada gota é **um único caminho fechado de curvas Bézier cúbicas** (`components/brand.py`, `drop()`): base em arco circular e flancos que saem tangentes ao círculo e sobem até a ponta, com 4° de abaulamento. A tangente é contínua em todas as emendas e a única quina é a ponta. |
| Trilhas retas terminando em anel fino. | Trilhas com a dobra diagonal e a via em anel cheio, como na referência. A gota central fica mais alta e ~8 % maior, como na referência. |

Chip, pinos, "V" e barra ciano não mudaram. Proporções das gotas medidas
na referência (`docs/assets/rain-v-logo.png`): altura ≈ 1,6 × largura.

- Comparação: [assets/audit/ep01-logo-antes-depois.png](assets/audit/ep01-logo-antes-depois.png).
- Inspeção em tamanho grande, no vídeo, pequeno (120 px) e com as gotas ampliadas, sobre `BG`:
  `videos/tools/logo_sheet.py` → `videos/renders/logo/logo_folha.png`.
- Testes (`tests/test_brand.py`): um subcaminho fechado, continuidade G1 com
  uma única quina (a ponta), simetria, base circular, gota central mais alta e
  só `BRAND_CYAN`.
- O componente é o mesmo para os episódios 02–07 (`RainVLogo`, `intro_animations`).
- **Estado: nova proposta visual, pendente de aprovação neste G4 (G-2).**

### I.2 Motor TTS e voz

- **Piper** (`piper-tts` 1.9.0, local) com a voz **`pt_BR-cadu-medium`**
  (dados CC0; modelo sha256 `d5a662e3…2499de`). `length_scale` 1,08,
  `noise_scale` 0,5 e `noise_w` 0,333.
- Voz masculina confirmada por medição: tom fundamental mediano de 138 Hz
  nas 22 falas.
- O edge-tts foi avaliado e descartado: usa um serviço remoto sem termos
  publicados para uso do áudio gerado.
- Comparação completa: [01-overview-narration.md §2](videos/episodes/01-overview-narration.md#2-voz).
- O Piper não é determinístico. As falas aprovadas são os WAVs versionados
  em `videos/audio/ep01/voice/`, com SHA-256 em `takes.json`. Mixagem e
  trilha são determinísticas: remixar e rejuntar deu o mesmo SHA-256 do MP4.

### I.3 Roteiro de narração

[docs/videos/episodes/01-overview-narration.md](videos/episodes/01-overview-narration.md)
(fonte: `videos/audio/ep01/audio.toml`).

- **Volume e encaixe:** 22 falas, 63,6 s de fala em 90 s. Cada fala começa
  depois do evento visual que comenta e termina antes do próximo evento
  que não pode atravessar. Nenhuma cena teve o tempo alterado; as falas que
  não cabiam foram encurtadas.
- **Conteúdo:** 4 estágios + fila; execução em ordem; máximo 4 ≠ IPCs
  medidos ("quase quatro", "menos de um"); registradores só depois do tique
  de 57,9 s. Coberto por `tests/test_audio.py::test_content_rules`.
- **Pronúncia:** léxico com "RAIN-V" → "Rêin vê" (⚠ pendente, G-8),
  "lane" → "lêin" e "L0" → "Éle zero".
- **Inteligibilidade:** a transcrição automática (Whisper small, uma vez)
  teve 4,9 % de erro médio de palavras, quase todo de algarismos. Nenhuma
  palavra ficou cortada. Resíduo: "vira estado" soa como "viraestado" (05d).

### I.4 Trilha

- **"RAIN-V — Estudo":** composição original do projeto, sintetizada por
  código (`videos/src/rainv/audio/music.py`), sem nenhum material de terceiros.
- **Estilo:** Dó maior, 96 BPM, I–V–vi–IV; pad, arpejo, baixo discreto,
  chimbal suave e sino na abertura e no encerramento.
- **Espectro:** sem conteúdo abaixo de 60 Hz; a energia fica concentrada
  entre 150 Hz e 2 kHz.
- **Licença: ⚠ pendente (G-9).** O repositório não tem LICENSE, e a faixa
  seguirá a licença do projeto. Atribuição não exigida.

### I.5 Mixagem e validação

Os parâmetros estão no `[mix]` de `audio.toml`, e o método em
[videos/audio/README.md](../videos/audio/README.md#mixagem).

| Medição (FFmpeg `ebur128`) | Valor |
| --- | --- |
| Loudness integrado do MP4 final | **−16,4 LUFS** (alvo −16 ± 1) · LRA 5,0 LU |
| Pico verdadeiro do MP4 (AAC) | **−1,7 dBTP** (teto −1,5); WAV da mixagem: −2,0 dBTP, pico de amostra −2,0 dBFS (sem clipping) |
| Trilha sob a fala × fala | trilha −37,1 LUFS; a fala fica **18,2 dB acima** |
| Trilha nos respiros | −29,9 LUFS |
| Ducking | −19 dB sob a fala (−14 dB na abertura e no encerramento); ataque 0,3 s, retorno 0,7 s; pausas < 1,5 s não levantam a trilha; variação máxima 26,7 dB/s, sem degraus |
| Fades | entrada de 1 s; saída de 2 s, terminando em 90,000 s |
| Limitador | redução máxima de 1,75 dB, só em picos isolados da voz |

O MP4 final tem 1920×1080, H.264, 30/1 fps, 90,000 s e 2700 quadros. A
faixa de áudio é AAC 48 kHz estéreo, com 90,000 s. A decodificação completa
não teve erros. Arquivo de 6,7 MB, SHA-256
`71ba2b1d300dfcae09b85dd9a1ac678b29674b765cb0a810f974d9a4b5484b45`.

A sincronização pode ser conferida em
[assets/audit/ep01-sincronizacao-audio.png](assets/audit/ep01-sincronizacao-audio.png),
que mostra cenas, eventos da especificação, falas com seus limites e a curva
de ganho da trilha. Há também `rainv_ep01_final_narration.png`, com um quadro
0,4 s depois do início de cada fala.

### I.6 Restante

Itens G-7 (escuta humana), G-8 (pronúncia) e G-9 (licença da trilha), na §G.
O logotipo continua proposta (G-2). **Nada aqui aprova o G4.**
