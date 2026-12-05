# G4 — Revisão do vídeo renderizado: EP02

> Portão G4 do fluxo de [agents/README.md](agents/README.md) ("vídeo = roteiro = RTL?", checklist de
> [technical-validation.md §5](videos/technical-validation.md#5-checklist-por-vídeo-renderizado)).
> Este documento registra a implementação, as verificações automáticas e as evidências.
> **A revisão visual e a escuta são humanas e ainda não foram feitas.** O agente que produziu o vídeo
> não ouve áudio; nada aqui aprova voz, pronúncia ou trilha.
>
> **Estado: G4 PENDENTE DE REVISÃO HUMANA** (§10).

## 1. Identificação do vídeo

| Item | Valor |
| --- | --- |
| Episódio | EP02 — Fetch: buscar 4 e prever o caminho |
| Roteiro | [episodes/02-fetch.md](videos/episodes/02-fetch.md) (G3 aprovado em [AUDIT_G3_EP02.md](AUDIT_G3_EP02.md)) |
| Especificação visual | [episodes/02-fetch-visual.md](videos/episodes/02-fetch-visual.md) |
| Narração | [episodes/02-fetch-narration.md](videos/episodes/02-fetch-narration.md) · fonte `videos/audio/ep02/audio.toml` |
| Implementação | `videos/src/rainv/scenes/ep02_fetch.py`, classe `Ep02Fetch` |
| Manifesto | `videos/episodes.toml`, `[episodes.02]`: `status = "implementado"`, `g3 = "aprovado"`, `g4 = "pendente"`, dados `t1_frontend.json`, áudio `ep02/audio.toml` |
| Vídeo final | `videos/renders/final/rainv_ep02_final.mp4` (não versionado; regenerável com `produce.py render 02`) |
| SHA-256 | `7130a12e781023eb814925359bd556ab411690baaea38fd3cc8a765fcfe0d938` (9,6 MB) |
| Formato | 1920×1080 · 30/1 fps · **90,000 s** · **2700 quadros** · H.264 (yuv420p) · AAC 48 kHz estéreo, 90,000 s |
| Data | 2026-12-04 |
| RTL | `src/` não foi alterado; traço gerado por simulação do RTL atual (`rtl_dirty: false`) |
| Repositório | `642e175` + alterações locais não commitadas (a tarefa proíbe commits) |
| Ambiente | CPython 3.12.3 · Manim Community 0.22.1 · FFmpeg 6.1.1 · Piper 1.9.0 |
| Fontes | Inter (sans) e JetBrains Mono (mono), as mesmas do EP01. O render final não usou nenhuma fonte substituta |
| Identidade | Abertura com o mesmo `RainVLogo` e a mesma animação do EP01 (logotipo corrigido, aprovado no G4 do EP01), mesmo mini-mapa, paleta `rainv.theme`, mesma faixa de legendas |

## 2. Correspondência com o roteiro

O vídeo tem 8 cenas, nos tempos exatos do roteiro (relatório de tempos: 8/8 "ok", nenhum evento atrasado):

| Cena | Tempo | Conteúdo | Ciclos (T1) |
| --- | --- | --- | --- |
| 1 Abertura | 0–4 s | logotipo, título, mini-mapa com Fetch aceso | — |
| 2 PC e ROM | 4–16 s | PC, ROM, janela de 4 instruções, PC + 16, `program_counter.v:10-14` | 0–2 |
| 3 Fila | 16–30 s | fila circular de 8 células com `head`/`tail`, anatomia da entrada, ocupação 0 → 4 → 4 → 7, **stall** com 1 vaga, `instruction_queue.v:38` | 0–3 |
| 4 Desvios | 30–42 s | o problema: "0x34 ou 0x2C?"; mini-pipeline com "≥ 2 ciclos" | estrutural |
| 5 BTB e contador | 42–58 s | consulta do BTB (linhas 11–14; acerto na 12), contador de 2 bits (4 estados), treino do fim do ciclo 9 (01 → 10), previsão (bit 1), `branch_control.v:133-134` | estado após c9 |
| 6 Previsão | 58–74 s | consulta do ciclo 10, corte de L2/L3 (máscara `push` 0011), alvo 0x2C levado ao PC, entradas com "→0x2C", janela `30 2C 30` no ciclo 12, `branch_control.v:193-196` | 10–12 |
| 7 Treino | 74–85 s | cartões dos ciclos 9, 13 e 14: real × previsto, 01 → 10 → 11 → 10, `BTB[12] ← 0x2C` só quando tomado | 9, 13, 14 |
| 8 Encerramento | 85–90 s | resumo "PC + 16 · fila de 8 · prever o caminho", "Próximo: Decode e Issue" | — |

- **Textos:** `CAPTIONS` e `LABELS` são cópias literais do roteiro, verificadas por teste. Todas as legendas têm ≤ 12 palavras e ≤ 11 u; a `CaptionBand` recusa qualquer uma maior.
- **Legendas × traço:** "Ciclo 3", "só 1 vaga", "Ciclo 12", 0x30, 0x34 e 0x2C são conferidos contra os valores derivados do traço (`test_ep02.py`).
- **Restrições técnicas do G3:**

| Restrição | Como o vídeo a respeita |
| --- | --- |
| Preditor não perfeito | cartões 1 e 3 com ✕ vermelho (erro de previsão) |
| BTB não é memória de instruções | colunas válido/tag/alvo/tipo, sem instrução |
| Contador de 2 bits | 4 estados `00`–`11` e transições de `saturate` |
| Fila não é estágio | "Fila" com `head`/`tail`; o mini-mapa e a narração não a chamam de estágio |
| Fetch não é ilimitado | stall com 1 vaga |
| Previsão não é resolução | a resolução só aparece em Execute (cena 4) e no treino (cena 7) |
| EP04 não é antecipado | só "a CPU corrige o caminho (EP 04)" |

## 3. Dados técnicos utilizados

| Arquivo | Origem | Classe |
| --- | --- | --- |
| `videos/data/t1_frontend.json` (sha256 `d9d72431…9e34`) | `tools/extract_trace.py --frontend` sobre `tools/trace_tb.v +frontend` (Icarus, RTL sem alteração). Contém os grupos padrão, idênticos byte a byte aos de `t1_canonical.json` (teste), mais os grupos `x_fetch`, `x_queue`, `x_train`, `x_predictor` e `x_btb` | **observado** |
| `rainv.utils.frontend` | Calcula a partir do traço: células válidas da fila (intervalo circular), vagas, desmontagem das instruções e índices `PC[5:2]`, `PC[7:2]` e `PC[31:6]` | **derivado** (tabela `PROVENANCE`) |
| Cena 4 ("≥ 2 ciclos") | regra estrutural do RTL (fila registrada + ID/EX), confirmada no traço | estrutural |
| Nada | nenhum valor ilustrativo; nenhum PC, estado ou máscara digitado no código da cena (teste `test_no_technical_literals_in_scene_code`) | — |

Valores-chave conferidos por teste:

- **Tabela F do roteiro:** `fetch_pc`, slots empurrados, ocupação e próximo PC dos ciclos 0–3 e 10–12.
- **Fila:** ponteiros `head`/`tail` coerentes com push/pop a cada ciclo. A fila esvazia nos flushes dos ciclos 5, 9, 14 e 17. As entradas mantêm a ordem do Fetch. A janela do ciclo 12 é `30 2C 30`.
- **Contador 12** (reference-traces §1.3): `01` nos ciclos 0–9, `10` em 10–13, `11` no 14 e `10` em 15–18.
- **BTB[12]:** inválido até o ciclo 9. A partir do 10: tag 0, alvo 0x2C, tipo condicional.
- **Treinos do desvio 0x30:**

  | Ciclo | Real | Previsto | Contador | BTB |
  | --- | --- | --- | --- | --- |
  | 9 | T | NT | 1 → 2 | escrito |
  | 13 | T | T | 2 → 3 | escrito |
  | 14 | NT | T | 3 → 2 | sem escrita |

  Cada um vale só a partir do ciclo seguinte: nada aparece antes do seu ciclo.

## 4. Componentes implementados

Componentes reutilizados sem cópia de código do EP01:

| Componente | Uso no EP02 |
| --- | --- |
| `RainVLogo` / `intro_animations` | abertura |
| `PipelineMiniMap` | mini-mapa e encerramento |
| `InstrToken` | novo modo `slot` |
| `ClockIndicator` | relógio |
| `VerilogPanel` | trechos de Verilog |
| `BitMask` | máscara `push` |
| `CaptionBand` | legendas |
| ícones | ✓ ✕ e cadeado |
| `Timeline` | tempos absolutos |

Componentes novos:

| Componente | Arquivo | O que garante |
| --- | --- | --- |
| `PCRegister`, `ROMView`, `FetchSlots` | `components/fetch.py` | PC, ROM com janela de 4 linhas, 4 lanes do Fetch |
| `QueueBuffer`, `QueueEntry`, `EntryData` | `components/queue.py` | 8 células físicas com `head`/`tail`, volta circular, ocupação e vagas. `tick()` recusa push sem 4 vagas (`can_push`), mais de 4 por ciclo, pop sem entrada e estado incoerente com o traço. A entrada tem 3 faixas: instrução, PC e previsão |
| `CounterFSM` | `components/predictor.py` | 4 estados, arcos tomado/não tomado e laços de saturação. `predict()` só lê o bit 1 e não muda o estado; `train()` percorre o arco de `saturate` |
| `BTBTable` | `components/predictor.py` | consulta por índice `PC[5:2]`, acerto/falha, alvo, tipo, linha selecionada, `write_entry()` |
| `Dim`, `later` | `components/anim.py` | esmaecer sem preencher retângulos vazados; atraso dentro de um `play` |

## 5. Resultados dos testes

| Verificação | Resultado |
| --- | --- |
| `videos/.venv/bin/python -m pytest` (em `videos/`) | **220 passed**, 0 falhas, 0 skipped. Inclui `test_ep02.py` (40 testes: textos, estrutura, geometria, tabela F, fila, contador, BTB, treinos, componentes), os testes de áudio do EP02 (voz, léxico, encaixe, bordas, tabela, MP4 de prévia e final) e `test_lexicon.py` |
| `sh scripts/test_cpu.sh` | **10 testes da CPU passaram** (sem regressão) |
| `produce.py render 02` → validação | 1920×1080 · 30/1 · 90,000 s · 2700 quadros · h264/yuv420p · decodificação completa sem erros |
| `produce.py preview 02` | 854×480 · 30/1 · 90,000 s · 2700 quadros, com áudio · 8/8 cenas "ok" |
| `produce.py validate 02` | 8/8 cenas "ok"; tempo do Manim 90,0000 s; nenhum evento atrasado |
| `produce.py render-all` | EP01 e EP02 renderizados e validados; 03–07 ignorados com o motivo ("não implementado"). **SHA-256 idênticos** aos dos renders individuais (EP01 `1cf12de0…03ce`, EP02 `7130a12e…d938`): render reprodutível |
| `produce.py report 02` | "Validações: OK · G4 PENDENTE DE REVISÃO" |
| Escopo | `git status`: nada alterado em `src/`, `tests/` e `scripts/` da raiz; nenhum commit |

## 6. Evidências de renderização

Os arquivos ficam em `videos/renders/`, ignorado pelo Git. Para regenerar: `produce.py render 02`, `contact-sheet 02`, `report 02`.

| Evidência | Caminho |
| --- | --- |
| Vídeo final | `videos/renders/final/rainv_ep02_final.mp4` |
| Folha de contato (60 quadros nos instantes da especificação) | `videos/renders/final/rainv_ep02_final_contact.png` |
| Sincronização narração × trilha × cenas | `videos/renders/final/rainv_ep02_final_sync.png` (cópia versionada: [assets/audit/ep02-sincronizacao-audio.png](assets/audit/ep02-sincronizacao-audio.png)) |
| Um quadro por fala (0,4 s após o início) | `videos/renders/final/rainv_ep02_final_narration.png` |
| Tempos | `videos/renders/final/rainv_ep02_final.timing.json` |
| Relatório de produção | `videos/renders/final/rainv_ep02_final_report.md` / `.json` |
| Prévia | `videos/renders/previews/rainv_ep02_preview.*` |

Inspeção dos quadros pelo agente (folhas de contato e quadros em 1920×1080):

- Nenhum objeto sobra de uma cena para outra.
- Não há sobreposição de textos.
- As legendas ficam em no máximo 2 linhas.
- O ✕ dos slots cortados não cobre o mnemônico.
- A seta do alvo previsto não cruza rótulos.

**Problemas encontrados e corrigidos durante a implementação:**

- O fade de troca de cena deixava objetos na tela. Um `FadeOut` em grupo era desmembrado quando a legenda saía no mesmo `play`.
- O BTB esmaecido virava um bloco branco: `set_opacity` preenchia as células vazadas. Corrigido com `Dim`.
- As setas da cena 4 ficavam minúsculas.
- Dois atributos sombreavam o `Mobject`: `depth` e `update`.

A avaliação de legibilidade e de estética é humana (§10).

## 7. Relatório de áudio

| Item | Valor |
| --- | --- |
| Voz | Piper 1.9.0, `pt_BR-cadu-medium`, os mesmos parâmetros do EP01: `length_scale` 1,08 · `noise_scale` 0,5 · `noise_w` 0,333. Voz masculina: F0 mediana medida **136 Hz** (p10 111, p90 162; EP01: 138 Hz) |
| Falas | 18 falas, 54,3 s de fala em 90 s. Todas as cenas têm narração e todas cabem na janela do roteiro (`end_by`, fim da cena, ≥ 0,35 s entre falas). A velocidade não foi alterada: as falas que não cabiam foram simplificadas |
| Trilha | "RAIN-V — Estudo" (original, `music.py`, determinística), com os mesmos parâmetros de mixagem do EP01 (teste: `[music]` e `[mix]` idênticos) |
| Mixagem | −16,3 LUFS integrado · LRA 7,6 LU · pico verdadeiro −1,8 dBTP no MP4 (limite −1,5) · sem clipping. Trilha sob a fala −37,1 LUFS; nos respiros −29,5 LUFS. **Fala 18,5 dB acima da trilha** · ducking com ataque 0,3 s, retenção 1,5 s e liberação 0,7 s · fade-in 1 s / fade-out 2 s |
| Bordas | cada WAV começa e termina em silêncio (< −30 dBFS nos 15 ms das pontas) e nenhum tem clipping (teste) |
| Sincronização | cada fala começa depois do evento visual que comenta (âncoras na tabela de [02-fetch-narration.md](videos/episodes/02-fetch-narration.md#3-falas)); o gráfico está em §6 |
| Licença da trilha | **⚠ pendente**: o repositório não tem LICENSE. A proposta está em [videos/audio/README.md](../videos/audio/README.md#licença-da-trilha-proposta) |

## 8. Verificação de pronúncia

O procedimento é o da série: `produce.py pronunciation 02 --asr-python …`, com relatório em `videos/renders/pronuncia/ep02/relatorio.md` e demonstração em `demonstracao.wav`. A transcrição é do faster-whisper `small`, local e sem prompt inicial.

| Verificação | Resultado |
| --- | --- |
| Marca | RAIN-V → "Rêin Fáiv" (léxico da série), fonemas `xˈeĩn fˈaiv`. A transcrição dá "Reim 5", "Rein5" e "Reinfive". A suspeita restante é o status `candidata`, que pede escuta humana |
| Traduções preferidas | a primeira versão usava Fetch/Execute/Decode/Issue na fala e o procedimento sinalizou. Agora a narração diz "a busca", "na execução", "decodificação e emissão", como recomenda o léxico. A tela mantém os nomes dos estágios |
| Transcrição das 18 falas finais (`renders/pronuncia/ep02/falas_asr.json`) | 15 falas exatas a menos de algarismos ("16" por "dezesseis") e pontuação. Resíduos: 01a "Reinfive" (a marca); 04a "qual **o** caminho **a** buscar" (o ASR inseriu artigos: conferir na escuta); 08a "decodificação e missão" (elisão natural de "e emissão"). Em 05a o ASR pôs "?" no fim (entonação de pergunta) |
| Reescritas por causa da transcrição | 05a "diz se" (ouvida "disse"), 05c "diz tomado" ("distomado"), 07a "resolvido treina" ("resolvi do treino"), 07c "a CPU corrige" (ilegível, trocada por "o processador corrige"). 06c foi regravada: a primeira versão saiu "Moçico" |

**O agente não ouve áudio.** A transcrição automática só aponta suspeitas; nenhuma pronúncia está aprovada.

## 9. Desvios da especificação

| # | Desvio | Motivo | Onde está registrado |
| --- | --- | --- | --- |
| D-1 | Legenda 07a: "Resolvido em Execute, treina o contador; se tomado, também o BTB." (11 palavras; a do G3 tinha 13) | o limite de 12 palavras, imposto pela `CaptionBand`, recusou a versão do G3 | roteiro, especificação e G3 §C atualizados |
| D-2 | Cena 4: intervalo entre os saltos do token de 0,3 → 0,1 s (1,5 s no total) | o evento seguinte, em 36,9 s, chegava 0,2 s atrasado | especificação, cena 4 |
| D-3 | Cena 4: setas em laço pela direita da ROM (bojo 0,75 u) em vez de arcos; rótulos em x = −2,35 | 0x2C, 0x30 e 0x34 são linhas vizinhas e os arcos ficavam minúsculos (V-09) | especificação, cena 4 |
| D-4 | Cena 6: o alvo previsto viaja como etiqueta "0x2C" até o lado do PC, em vez de uma seta | a seta cruzaria os rótulos "Fetch" e "ROM" | especificação, cena 6 |
| D-5 | Cena 6: nos slots cortados, o texto encosta à esquerda para o ✕ não cobrir o mnemônico | legibilidade | código (`mark_prediction`) |
| D-6 | Cena 5: contador com centro x = 3,75 e espaçamento 1,35 | abre espaço para "acerto" ao lado do BTB | especificação §0 |
| D-7 | A narração usa "busca", "execução", "decodificação e emissão" e "processador"; a tela mantém Fetch/Execute/Decode/Issue/CPU | preferência do léxico e inteligibilidade medida (§8) | [02-fetch-narration.md](videos/episodes/02-fetch-narration.md) |
| D-8 | Endereços em hexadecimal só na tela, nunca narrados | lidos pelo TTS seriam longos e confusos | [02-fetch-narration.md §1](videos/episodes/02-fetch-narration.md#1-princípios) |

Observação para o EP01 (sem efeito no vídeo aprovado visualmente): o EP01 usa o mesmo padrão de `fade_all_except` corrigido aqui. Os quadros do EP01 foram aprovados na revisão humana, então o padrão não causou problema visível lá, mas a correção deve ser levada a ele se a cena for alterada.

## 10. Pendências de revisão humana

| # | Pendência | Bloqueia |
| --- | --- | --- |
| H-1 | Revisão visual completa do MP4 final: legibilidade, ritmo, cores e composição das 8 cenas | **G4** |
| H-2 | Escuta das 18 falas, em especial a marca "Rain Five" (status `candidata`, também pendente no EP01, G-8), "decodificação e emissão" (08a), "qual caminho buscar" (04a) e a entonação de 05a | **G4** |
| H-3 | Escuta da trilha e da mixagem (voz acima da música, transições, fade final) | **G4** |
| H-4 | Aceite dos desvios D-1…D-8 | G4 |
| H-5 | Licença da trilha (proposta em `videos/audio/README.md`) | publicação |
| H-6 | Commit das alterações pelo responsável (proveniência do render) | proveniência |
| H-7 | ~~Fase 7: escolha da nova voz~~: **feita em 2026-12-05, voz R** (Piper `pt_BR-cadu-medium`, a atual). Nenhuma fala regerada; integridade revalidada em §11 | — |

### Estado

**G4 PENDENTE DE REVISÃO HUMANA.** A escolha da voz (H-7) não aprova o G4;
H-1 a H-6 continuam abertas.

O G4 só pode ser aprovado por revisão humana. Ao aprovar, o revisor:

1. muda `g4 = "aprovado"` em `videos/episodes.toml`;
2. atualiza o status do roteiro;
3. atualiza esta seção;
4. muda o status de RAIN-V para `aprovada` em `videos/audio/lexicon.toml`, se aceitar a pronúncia.

## 11. Voz R confirmada pelo responsável (2026-12-05)

O responsável escolheu a **voz R**, o Piper `pt_BR-cadu-medium` que já narra
o episódio. As vozes Kokoro A e B foram avaliadas e não selecionadas
([narration-voice-comparison.md §6](videos/narration-voice-comparison.md#6-decisão-do-responsável-2026-12-05)).

| Verificação | Resultado |
| --- | --- |
| Configuração | `[voice]` sem mudança de valor: `piper`, `pt_BR-cadu-medium`, `length_scale` 1,08, `noise_scale` 0,5, `noise_w` 0,333, `sentence_silence` 0,22 (só um comentário com a escolha) |
| Falas | as 18 falas gravadas batem com `takes.json` e com a mixagem (SHA-256). `produce.py narration 02` → "nada regerado". Nenhuma amostra experimental no vídeo |
| Marca | uma ocorrência (01a): "Rêin Fáiv", fonemas `xˈeĩn fˈaiv`, transcrita "Reinfive". Nenhum "vê" |
| Transcrição das 18 falas (`renders/pronuncia/falas_asr_voz_R.json`) | os mesmos resíduos de §8: 04a "qual **o** caminho **a** buscar", 08a "decodificação e missão" e algarismos ("16", "8", "3", "12"). Nenhuma palavra cortada (pontas dos WAVs ≤ −53 dBFS RMS em 20 ms). Nenhum problema comprovado: nenhuma fala regerada |
| MP4 | SHA-256 **`7130a12e781023eb814925359bd556ab411690baaea38fd3cc8a765fcfe0d938`** (inalterado) · 1920×1080 · H.264 High · 30 fps · 2700 quadros · 90 s · `validate 02` OK |
| Áudio | AAC LC 48 kHz estéreo, 90,000 s, decodificação completa sem erro · −16,3 LUFS · pico −1,8 dBFS / −1,8 dBTP · sem clipping · fala 18,5 dB acima da trilha (−37,1 LUFS sob a fala, −29,5 nos respiros) |
| Sincronização | áudio do MP4 × mixagem: correlação 0,9996, defasagem 0 ms; as 18 falas cabem nas janelas do roteiro |

**O agente não ouve áudio. G4 PENDENTE DE REVISÃO HUMANA.**
