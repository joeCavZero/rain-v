# EP 01 — Roteiro de narração

> Episódio: [01-overview.md](01-overview.md) · Especificação visual: [01-overview-visual.md](01-overview-visual.md)
> Fonte versionável (texto, tempos, voz, léxico, trilha, mixagem): `videos/audio/ep01/audio.toml`
> Falas geradas e preservadas: `videos/audio/ep01/voice/*.wav` + `voice/takes.json` (hash, duração, parâmetros)
> Estado: **G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP01.md](../../AUDIT_G4_EP01.md), §I)

## 1. Princípios

- A narração **complementa** o texto da tela; não o repete palavra por palavra.
  Os textos visíveis continuam todos no vídeo, inalterados.
- Cada fala começa **depois** do evento visual que ela comenta (`start` ≥ evento
  da especificação visual) e termina antes do próximo evento que ela não pode
  atravessar (`end_by`). Nenhuma fala invade outra cena.
- Restrições de conteúdo verificadas fala a fala: 4 estágios + fila (nunca
  "cinco estágios"); execução **em ordem** (nada de "fora de ordem"); máximo
  teórico (4) separado do IPC observado (3,73 e 0,99, ditos como "quase quatro"
  e "menos de um"); os registradores só são mencionados depois do tique que
  encerra o ciclo 3 (fala 05d, 58,1 s ≥ 57,9 s); a fila não é chamada de estágio.
- Quando uma fala não cabia, o **texto foi simplificado**; a velocidade da voz
  é a mesma em todas as falas e nenhum tempo de cena foi alterado.
- Pausas: pelo menos 0,35 s entre falas (`min_gap`); 0,22 s entre frases de
  uma mesma fala (`sentence_silence`). Total de fala: ~63 s em 90 s.

## 2. Voz

| Item | Valor |
| --- | --- |
| Motor | Piper TTS (`piper-tts` 1.9.0, GPL-3.0-or-later), local, offline após o download do modelo |
| Voz | `pt_BR-cadu-medium` (português do Brasil, 1 locutor, 22 050 Hz). **Confirmada pelo responsável em 2026-12-05** como a voz da série, depois da comparação com Kokoro ([narration-voice-comparison.md](../narration-voice-comparison.md)) |
| Licença do modelo | conjunto de dados "cadu", CC0 (OHF-Voice/voice-datasets); ajuste fino a partir do modelo base "rdh" (CC0) — ficha do modelo em `rhasspy/piper-voices` |
| Parâmetros | `length_scale` 1,08 (8 % mais lento que o padrão, ritmo calmo) · `noise_scale` 0,5 · `noise_w` 0,333 (padrões do modelo) |
| Voz masculina | tom fundamental medido nas 22 falas: mediana **138 Hz** (p10 108 Hz, p90 170 Hz), faixa típica de voz masculina adulta |
| Reprodutibilidade | o Piper **não** gera bytes idênticos entre execuções (ruído na inferência); as falas aprovadas são os WAVs versionados, identificados pelo SHA-256 em `takes.json` |

### 2.1 Escolha do motor

| Critério | Piper (`pt_BR-cadu-medium`) — **escolhido** | edge-tts (`pt-BR-AntonioNeural`) — não usado |
| --- | --- | --- |
| Naturalidade | boa, um pouco menos natural que as vozes neurais da Microsoft | alta |
| Qualidade pt-BR | boa (ver transcrição, §4) | alta |
| Voz masculina | cadu, jeff, faber (verificadas pelo tom: 134, 147 e 162 Hz) | Antonio (segundo a documentação do serviço; não testada) |
| Instalação | `pip install piper-tts` + modelo de 63 MB | `pip install edge-tts` |
| Reprodutibilidade | local; modelo identificado por hash; saída não determinística | serviço remoto, sem garantia de disponibilidade nem de bytes idênticos |
| Licença / condições | software GPL-3.0; dados da voz CC0 | biblioteca LGPL-3.0, mas usa um serviço não documentado da Microsoft sem termos publicados para uso do áudio gerado em vídeos distribuídos |
| Ajuste de velocidade/pausas | `length_scale`, `sentence_silence` | `rate`, SSML limitado |
| Python / FFmpeg | API Python, WAV direto | API Python, MP3 |

Entre as três vozes masculinas pt-BR do Piper, a cadu tem o tom mais grave
(134 Hz no teste) e uma linhagem toda em CC0 (a faber deriva de um modelo
inglês com outra licença). A jeff fica como alternativa: basta trocar
`model` em `audio.toml`. O edge-tts foi descartado por causa das condições de
uso do serviço, não por qualidade; o texto narrado também não sai da máquina.

### 2.2 Pronúncia (léxico)

A pronúncia vem do **léxico da série**, [`videos/audio/lexicon.toml`](../../../videos/audio/lexicon.toml),
igual em todos os episódios; o `[lexicon]` do `audio.toml` do EP01 está vazio.
Só muda o texto enviado ao TTS: a grafia na tela continua **RAIN-V**.

| Grafia no texto | Pronúncia desejada | Enviada ao TTS | Status | Motivo |
| --- | --- | --- | --- | --- |
| RAIN-V | **Rain Five** | Rêin Fáiv | candidata — **⚠ falta escuta humana** | marca oficial (ver abaixo) |
| lane / lanes | lêin / lêins | lêin / lêins | aprovada | pronúncia inglesa, como se fala em sala de aula |
| L0 | Éle zero | Éle zero | aprovada | "a lane zero" era ouvido como "além zero" |

"CPU", "IPC", "x5" e "pipeline" saem corretos sem ajuste ("cê pê u",
"i pê cê", "xis cinco", "páiplaine").

**Correção da marca (Fase 6).** Na revisão humana do G4, o responsável aprovou
o vídeo, a voz e a trilha e pediu uma única mudança: RAIN-V se diz
**"Rain Five"** (o V é o 5 romano, como em RISC-V), não "Rain vê".

| | Texto ao TTS | Fonemas (eSpeak pt-br) | Transcrição automática (pt / en) |
| --- | --- | --- | --- |
| sem léxico | RAIN-V | `xaˈĩnvˈe` | — |
| Fase 5 (recusada) | Rêin vê | `xˈeĩn vˈe` | "Reem ver…", "Reenvê" / "Reinv…", "Re-inv" |
| **Fase 6** | **Rêin Fáiv** | `xˈeĩn fˈaiv` | 01a: "Rein5, quatro instruções…" / "Rain 5, 4 instructions…"; 03a: "o HEN5 é super escalar…" / "The Reinfive is a superscalar…" |

Variantes comparadas pelo procedimento de pronúncia (4 amostras cada: termo
isolado, frase-veículo, 01a e 03a): "Rêin Fáive" e "Réin Fáiv" (mesma
transcrição, mas "Fáive" gera vogal final epentética, `fˈaɪvɪ` ≈ "fáivi"),
"Rêin, Fáiv" (pausa artificial) e "Rêinfáiv" (equivalente). A grafia antiga
"Rêin vê" falhou nas 4 amostras; "Rêin Fáiv" passou nas 4.
**Limite da voz:** o R inicial sai como o R forte do português [x], não como o
[ɹ] inglês, porque a voz pt-BR não tem esse fonema. Transcrição não é escuta:
**a pronúncia só está aprovada quando o responsável ouvir e aceitar**
(demonstração: `produce.py pronunciation 01`, seção 4).

## 3. Falas

A tabela abaixo é regenerada por `produce.py narration 01` a partir de
`audio.toml` e de `voice/takes.json` (não edite à mão entre os marcadores).
"Estimada" é a conta de ~14 caracteres/s usada na redação; "Real" é a
duração do WAV gerado. Tempos em segundos do vídeo.

<!-- narration-table:start -->
| Fala | Cena | Início (s) | Fim (s) | Texto visível | Texto narrado | Estimada (s) | Real (s) | Pausa depois (s) | Sincronização |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01a | 1 | 1,05 | 3,76 | RAIN-V · EP 01 · Quatro instruções por ciclo | RAIN-V, quatro instruções por ciclo. | 2,8 | 2,71 | 0,84 | ancorada em 1,00 — título e subtítulo entram; termina até 3,90 s (folga 0,14 s) |
| 02a | 2 | 4,60 | 8,12 | CPU · ciclos: 0 → 2 | Numa CPU escalar, as instruções passam uma de cada vez. | 4,2 | 3,52 | 2,48 | ancorada em 4,50 — o primeiro token entra na CPU; termina até 9,00 s (folga 0,88 s) |
| 02b | 2 | 10,60 | 12,97 | Uma CPU escalar conclui no máximo 1 instrução por ciclo. · ciclos: 4 | Quatro instruções, quatro ciclos. | 2,6 | 2,37 | 1,83 | ancorada em 10,50 — a quarta instrução sai; contador em 4; termina até 13,50 s (folga 0,53 s) |
| 03a | 3 | 14,80 | 18,01 | L0 · L1 · L2 · L3 (a legenda 1 entra em 16,1) | O RAIN-V é superescalar: tem quatro lanes. | 3,2 | 3,21 | 0,64 | ancorada em 14,60 — a CPU se divide em quatro lanes; termina até 18,30 s (folga 0,29 s) |
| 03b | 3 | 18,65 | 20,71 | O RAIN-V é superescalar 4-wide: até 4 instruções por ciclo. · ciclos: 1 | Até quatro instruções por ciclo. | 2,3 | 2,06 | 0,79 | ancorada em 17,60 — os quatro tokens atravessam juntos (até 19,1); termina até 21,10 s (folga 0,39 s) |
| 03c | 3 | 21,50 | 24,24 | L0 é sempre a mais antiga. | L0 guarda sempre a instrução mais antiga. | 2,9 | 2,74 | 1,86 | ancorada em 21,10 — legenda 2 e pulso em L0; termina até 25,50 s (folga 1,26 s) |
| 04a | 4 | 26,10 | 28,77 | Fetch · busca 4 instruções | Primeiro, a busca: quatro por vez. | 2,9 | 2,67 | 0,43 | ancorada em 26,00 — bloco Fetch; termina até 29,00 s (folga 0,23 s) |
| 04b | 4 | 29,20 | 30,76 | Fila · guarda até 8 | A fila guarda até oito. | 1,6 | 1,56 | 1,44 | ancorada em 29,00 — Fila (8 células); termina até 32,00 s (folga 1,24 s) |
| 04c | 4 | 32,20 | 34,44 | Decode/Issue · decodifica e decide quem pode ir | Depois, decide quem pode seguir. | 2,5 | 2,24 | 0,56 | ancorada em 32,00 — bloco Decode/Issue; termina até 35,00 s (folga 0,56 s) |
| 04d | 4 | 35,00 | 37,76 | Execute · calcula e resolve desvios | A execução calcula e resolve desvios. | 2,6 | 2,76 | 0,39 | ancorada em 35,00 — bloco Execute; termina até 38,00 s (folga 0,24 s) |
| 04e | 4 | 38,15 | 40,92 | Memory/Writeback · acessa memória e grava registradores | Por fim, memória e registradores. | 2,6 | 2,77 | 0,48 | ancorada em 38,00 — bloco Memory/Writeback; termina até 41,00 s (folga 0,08 s) |
| 04f | 4 | 41,40 | 43,59 | diagrama completo; mini-mapa em 42,5 | Quatro estágios, e uma fila. | 2,2 | 2,19 | 1,11 | ancorada em 41,00 — diagrama completo, sem legendas; termina até 43,90 s (folga 0,31 s) |
| 05a | 5 | 44,70 | 47,76 | ciclo 0 → ciclo 1 | Agora, um programa real, ciclo a ciclo. | 3,3 | 3,06 | 1,79 | ancorada em 44,60 — quatro instruções do programa em Fetch, ciclo 0; termina até 47,90 s (folga 0,14 s) |
| 05b | 5 | 49,55 | 52,33 | ciclo 2 · resultados 1, 2, 3, 4 em 50,9 | Na execução, surgem os resultados. | 2,7 | 2,78 | 1,67 | ancorada em 49,40 — tick para o ciclo 2: as instruções entram em Execute; termina até 52,40 s (folga 0,07 s) |
| 05c | 5 | 54,00 | 56,94 | Ciclo 3: as quatro instruções terminam juntas. | No ciclo três, as quatro terminam juntas. | 3,2 | 2,94 | 1,16 | ancorada em 53,90 — retire_valid = 1111 e legenda 1; termina até 57,90 s (folga 0,96 s) |
| 05d | 5 | 58,10 | 61,58 | Terminar = aposentar: o resultado vira estado da CPU. | Terminar é aposentar: o resultado vira estado da CPU. | 4,0 | 3,48 | 1,92 | ancorada em 57,90 — tick que encerra o ciclo 3: x1–x4 recebem 1, 2, 3, 4; termina até 61,90 s (folga 0,32 s) |
| 06a | 6 | 63,50 | 65,62 | Janela do ciclo 2 · seta x5 | A segunda precisa do x5. | 1,7 | 2,12 | 0,38 | ancorada em 63,50 — dependência x5 de L0 para L1; termina até 65,80 s (folga 0,18 s) |
| 06b | 6 | 66,00 | 67,90 | Se uma instrução precisa esperar, as seguintes esperam também. | Ela e as seguintes esperam. | 1,9 | 1,90 | 0,50 | ancorada em 65,00 — decisão: ✓ em L0, cadeado em L1, "esperam" (legenda 1); termina até 68,00 s (folga 0,10 s) |
| 06c | 6 | 68,40 | 72,92 | Sem ultrapassagens: isso é execução em ordem (in-order). | Apenas a primeira avança: execução em ordem, sem ultrapassagens. | 5,1 | 4,52 | 1,73 | ancorada em 68,00 — tick: só L0 sai; as demais sobem em ordem (legenda 2); termina até 73,50 s (folga 0,58 s) |
| 07a | 7 | 74,65 | 78,83 | IPC = instruções concluídas por ciclo. O máximo do RAIN-V é 4. | IPC: instruções concluídas por ciclo, no máximo quatro. | 4,4 | 4,18 | 0,47 | ancorada em 74,60 — legenda 1 (definição de IPC); termina até 79,10 s (folga 0,27 s) |
| 07b | 7 | 79,30 | 83,55 | Instruções independentes: 3,73 · Cadeia de dependências: 0,99 | Sem dependências, quase quatro. Numa cadeia, menos de um. | 4,8 | 4,25 | 1,65 | ancorada em 79,10 — legenda 2 (os dois IPCs medidos); termina até 84,50 s (folga 0,95 s) |
| 08a | 8 | 85,20 | 88,80 | 4 lanes · 4 estágios · sempre em ordem | Quatro lanes, quatro estágios, sempre em ordem. | 3,9 | 3,60 | — | ancorada em 85,00 — resumo; termina até 89,70 s (folga 0,90 s) |
<!-- narration-table:end -->

## 4. Verificação

- **Encaixe**: `produce.py narration 01` confere, para cada fala, início dentro
  da cena, fim ≤ `end_by`, fim ≤ fim da cena e intervalo ≥ 0,35 s até a
  próxima. Resultado: nenhuma violação (também coberto por `tests/test_audio.py`).
- **Inteligibilidade / palavras cortadas** (verificação externa, feita uma vez):
  transcrição automática de cada WAV com Whisper `small` (faster-whisper,
  idioma pt). Taxa média de erro de palavras: **4,9 %**, quase toda de
  algarismos ("4" por "quatro") e de "super escalar" em duas palavras. Todas as
  falas foram transcritas por inteiro, sem palavras faltando no começo ou no
  fim. Resíduo: em 05d, "vira estado" soa como "viraestado" (elisão natural do
  português falado). Ao longo da revisão, três falas foram reescritas porque a
  transcrição as ouvia errado ("a lane zero" → "além zero"; "Só a primeira
  segue" → "sua primeira série") e duas foram regravadas.
- **Aparas**: o silêncio das pontas de cada WAV é aparado a −50 dBFS,
  mantendo 40 ms de margem e um fade de 5 ms. As consoantes finais fracas
  ficam preservadas.
- **Pronúncia** (procedimento reutilizável, Fase 6):
  `produce.py pronunciation 01 --asr-python <python-com-faster-whisper>`
  localiza os termos técnicos das falas, aplica o léxico, gera amostras curtas
  (termo, frase-veículo, falas), registra o texto escrito e o enviado ao TTS
  com os fonemas, monta `renders/pronuncia/ep01/demonstracao.wav` (seguida das
  falas preservadas 01a e 03a), transcreve e sinaliza suspeitas em
  `relatorio.md`. Resultado da Fase 6: nenhuma suspeita além de "RAIN-V:
  precisa de escuta humana". **O agente não ouve áudio**; o relatório não
  aprova pronúncia nenhuma.

## 5. Como regerar

```sh
cd videos
.venv/bin/python tools/produce.py narration 01                 # só o que mudou (texto/parâmetros)
.venv/bin/python tools/produce.py narration 01 --fala 05d      # regravar uma fala
.venv/bin/python tools/produce.py narration 01 --forcar        # regravar todas (novos bytes)
.venv/bin/python tools/produce.py narration 01 --baixar-voz    # baixar o modelo se faltar
.venv/bin/python tools/produce.py audio 01                     # remixar e juntar ao último render
.venv/bin/python tools/produce.py pronunciation 01             # amostras + relatório de pronúncia
```

Regravar muda os bytes e pode mudar a duração em alguns centésimos. Depois de
regravar, rode `narration 01` (que confere o encaixe), ouça as falas e só então
gere um novo render para o G4.
