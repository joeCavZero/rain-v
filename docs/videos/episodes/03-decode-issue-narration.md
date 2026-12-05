# EP 03 — Roteiro de narração

> Episódio: [03-decode-issue.md](03-decode-issue.md) · Especificação visual: [03-decode-issue-visual.md](03-decode-issue-visual.md)
> Fonte versionável (texto, tempos, voz, trilha, mixagem): `videos/audio/ep03/audio.toml` · léxico da série: `videos/audio/lexicon.toml`
> Falas geradas e preservadas: `videos/audio/ep03/voice/*.wav` + `voice/takes.json` (hash, duração, parâmetros)
> Estado: **G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP03.md](../../AUDIT_G4_EP03.md))

## 1. Princípios

Os princípios são os mesmos do EP01 e do EP02 ([01-overview-narration.md](01-overview-narration.md), §1):

- A narração **complementa** o texto da tela e não o repete palavra por
  palavra. Os textos visíveis do vídeo são os do roteiro e não mudam.
- Cada fala começa **depois** do evento visual que comenta (`start` ≥ evento
  em `03-decode-issue-visual.md`) e termina antes do próximo evento que não pode
  atravessar (`end_by`). Nenhuma fala passa para outra cena.
- Quando uma fala não cabe, o **texto é simplificado**. A velocidade da voz é
  a mesma em todas as falas e nenhum tempo de cena foi alterado.
- Pausas: pelo menos 0,35 s entre falas (`min_gap`) e 0,22 s entre frases de
  uma mesma fala.

Restrições de conteúdo específicas do EP03, verificadas fala a fala:

| Restrição | Como a narração a respeita |
| --- | --- |
| Emissão em ordem: só avança um prefixo contíguo de prontas | 06b: a segunda, bloqueada, "segura as seguintes"; 06c: "mesmo pronto, o desvio espera"; 06d: "só a primeira sai" |
| Quatro máscaras diferentes | 06a fala das **prontas** (individualmente), 06b da **restrição de prefixo**, 06d do **resultado** (emitidas); a máscara de dependência (`raw_group`) é a de 05a/05b. Nenhuma fala chama uma pela outra |
| A dependência é dentro do grupo, com uma lane **mais antiga** | 05a: "a segunda lê um valor que a primeira ainda vai calcular"; 05b: "a terceira depende da segunda" |
| O desvio não depende de ninguém | 05c: "só lê o registrador zero" (o `beq x0, x0` não escreve registrador: `reg_write` = 0) |
| Não há disputa por portas de leitura | 03a: "oito leituras por ciclo" (8 portas, nenhuma arbitragem — ver G3, conflito "recursos") |
| Largura máxima × emissão efetiva | 04b (as quatro saem juntas), 06d (só uma), 07b (quatro de novo); a tabela "emitidas por ciclo" fica na tela |
| Stall é regra do RTL, não acontece no T1 | 07c diz a regra ("se nenhuma sai, a janela fica parada") sem afirmar que o T1 trava |
| Nada do EP04 | o descarte de 0x20/0x24 fica só na tela, com a remissão "(EP 04)" |
| Nada antes do ciclo | 04a só depois das comparações do ciclo 1; 05a depois da primeira seta do ciclo 2; 07b com a célula do ciclo 4 |

Os nomes de registrador (x5, x6), os endereços em hexadecimal e as máscaras
binárias aparecem só na tela: ditos pelo TTS eles seriam longos e ambíguos
("zero um um zero"). A narração descreve as instruções pela **posição** na
janela ("a primeira", "a segunda") — a mesma ordem L0…L3 da tela.

## 2. Voz e pronúncia

A voz é a voz **R** da série, escolhida pelo responsável em 2026-12-05
([comparação](../narration-voice-comparison.md)): Piper `pt_BR-cadu-medium`,
`length_scale` 1,08, `noise_scale` 0,5, `noise_w` 0,333,
`sentence_silence` 0,22 — os mesmos valores do EP01 e do EP02, sem nenhum
ajuste neste episódio. Nenhum outro motor (Kokoro, ElevenLabs, OpenAI,
Google) foi usado. O EP03 não tem léxico próprio: vale o **léxico da série**
(`videos/audio/lexicon.toml`). Nele, **RAIN-V é sempre "Rain Five"**
(TTS: "Rêin Fáiv").

Termos técnicos do tema e como a narração os trata:

| Escrito | Na narração | Observação |
| --- | --- | --- |
| RAIN-V | "Rêin Fáiv" (01a) | convenção da série; status `candidata` até a escuta humana |
| Decode, Issue | **não são ditos**: "decodificadores", "decodificar", "emitir" | traduções preferidas do léxico (`prefer`); a tela mantém "Decode/Issue" |
| RISC-V, Pipeline, IPC | **não são ditos** neste episódio | entradas do léxico da série continuam válidas para outros episódios |
| registradores | "registradores", "registrador zero" | palavra portuguesa, leitura nativa |
| lane | "lane" (02b, 03a) → "lêin" | entrada `aprovada` do léxico da série |
| RAW, `raw_group`, `issue_valid`, `issue_count` | **não são ditos**: "depende", "prontas", "sai" | sinais do RTL ficam só na tela; ditos em inglês/sigla seriam ruído |
| stall | **não é dito**: "a janela fica parada" | a tela mostra a palavra |

O resultado medido (fonemas, transcrição automática e suspeitas) está em
`videos/renders/pronuncia/ep03/relatorio.md`, gerado por
`produce.py pronunciation 03` (ver §4). **O agente não ouve áudio.** O relatório
aponta suspeitas, mas não aprova pronúncia nenhuma.

## 3. Falas

A tabela abaixo é regenerada por `produce.py narration 03` a partir de
`audio.toml` e de `voice/takes.json` (não edite à mão entre os marcadores).
"Estimada" é a conta de ~14 caracteres/s usada na redação; "Real" é a
duração do WAV gerado. Tempos em segundos do vídeo.

<!-- narration-table:start -->
| Fala | Cena | Início (s) | Fim (s) | Texto visível | Texto narrado | Estimada (s) | Real (s) | Pausa depois (s) | Sincronização |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01a | 1 | 1,05 | 3,31 | RAIN-V · EP 03 · Decode e Issue: quem pode ir agora? | RAIN-V: quem pode ir agora? | 2,2 | 2,26 | 1,54 | ancorada em 0,30 — logo, título e subtítulo entram; termina até 3,60 s (folga 0,29 s) |
| 02a | 2 | 4,85 | 8,19 | A janela: as 4 instruções mais antigas da fila. | A janela são as quatro instruções mais antigas da fila. | 3,9 | 3,34 | 0,86 | ancorada em 4,60 — contorno da janela na fila + legenda 1; termina até 8,70 s (folga 0,51 s) |
| 02b | 2 | 9,05 | 13,92 | 4 decoders extraem registradores, imediato e sinais de controle. | Quatro decodificadores, um por lane, separam os campos de cada instrução. | 5,7 | 4,87 | 3,23 | ancorada em 8,80 — campos binários de add x5 + legenda 2; termina até 15,20 s (folga 1,28 s) |
| 03a | 3 | 17,15 | 21,38 | 8 portas de leitura: rs1 e rs2 das 4 lanes juntas. | Cada uma pede até dois registradores: oito leituras por ciclo. | 4,7 | 4,23 | 1,47 | ancorada em 16,90 — as 8 leituras chegam ao banco + legenda 1; termina até 22,40 s (folga 1,02 s) |
| 03b | 3 | 22,85 | 25,24 | x0 sempre vale 0. | E o registrador zero vale sempre zero. | 2,7 | 2,39 | 3,81 | ancorada em 22,60 — x0 "sempre 0" + legenda 2; termina até 27,20 s (folga 1,96 s) |
| 04a | 4 | 29,05 | 32,15 | Ciclo 1: nenhuma lê o que outra escreve. | No ciclo um, nenhuma usa o que outra escreve. | 3,5 | 3,10 | 1,10 | ancorada em 28,80 — as 6 comparações: nenhum "=" (legenda 1 em 30,0); termina até 32,80 s (folga 0,65 s) |
| 04b | 4 | 33,25 | 35,71 | As 4 são emitidas juntas: issue_valid = 1111 | As quatro estão prontas e saem juntas. | 2,7 | 2,46 | 5,34 | ancorada em 33,00 — coluna issue_valid = 1111 + legenda 2; termina até 35,90 s (folga 0,19 s) |
| 05a | 5 | 41,05 | 45,07 | add x6 lê x5, que add x5 ainda vai calcular. | No ciclo dois, a segunda usa um valor que a primeira ainda vai calcular. | 5,4 | 4,02 | 1,98 | ancorada em 40,80 — seta rd → rs1 (L0 → L1) + legenda 1; termina até 46,60 s (folga 1,53 s) |
| 05b | 5 | 47,05 | 49,08 | Dependência RAW dentro do grupo: raw_group = 0110 | E a terceira depende da segunda. | 2,3 | 2,03 | 1,17 | ancorada em 46,80 — raw_group acende L1 e L2 + legenda 2; termina até 49,80 s (folga 0,72 s) |
| 05c | 5 | 50,25 | 53,92 | raw_group = 0110 · dependency_checker.v:25-26 | O desvio usa só o registrador zero: não depende de ninguém. | 4,5 | 3,67 | 4,93 | ancorada em 50,00 — linha do beq destacada; termina até 57,20 s (folga 3,28 s) |
| 06a | 6 | 58,85 | 60,35 | prontas: L0 e L3 | Duas estão prontas. | 1,4 | 1,50 | 0,70 | ancorada em 58,60 — coluna prontas = 1001; termina até 60,60 s (folga 0,25 s) |
| 06b | 6 | 61,05 | 63,93 | A primeira lane bloqueada segura todas as seguintes. | Mas a segunda está bloqueada, e segura as seguintes. | 4,0 | 2,88 | 0,72 | ancorada em 60,80 — cadeia de prefixo trava em L1 + legenda 1; termina até 64,20 s (folga 0,27 s) |
| 06c | 6 | 64,65 | 66,82 | O beq está pronto, mas espera: sem ultrapassagens. | Mesmo pronto, o desvio espera. | 2,4 | 2,17 | 0,83 | ancorada em 64,40 — legenda 2 ("pronta, mas espera" em 62,6); termina até 67,20 s (folga 0,38 s) |
| 06d | 6 | 67,65 | 68,72 | issue_valid = 0001 · issue_count = 1 | Só a primeira sai. | 1,3 | 1,07 | 6,13 | ancorada em 67,40 — legenda 3; termina até 69,80 s (folga 1,08 s) |
| 07a | 7 | 74,85 | 76,77 | A janela avança issue_count posições por ciclo. | A janela anda só o que saiu. | 2,0 | 1,92 | 1,08 | ancorada em 74,60 — fila do ciclo 3 + legenda 1; termina até 77,40 s (folga 0,63 s) |
| 07b | 7 | 77,85 | 79,84 | emitidas por ciclo: 4 · 1 · 1 · 4 · máximo 4 | Depois, saem as quatro. | 1,9 | 1,99 | 0,81 | ancorada em 77,60 — ciclo 4: máscaras 1111 e a célula 4; termina até 80,20 s (folga 0,36 s) |
| 07c | 7 | 80,65 | 83,34 | Se nenhuma lane sai, a janela fica parada: stall. | Se nenhuma sai, a janela fica parada. | 2,9 | 2,69 | 1,91 | ancorada em 80,40 — stall_request + legenda 2; termina até 84,20 s (folga 0,86 s) |
| 08a | 8 | 85,25 | 89,41 | Decodificar · checar dependências · emitir o prefixo pronto | Decodificar, checar dependências, emitir o prefixo pronto. | 4,6 | 4,16 | — | ancorada em 85,00 — resumo entra; termina até 89,50 s (folga 0,09 s) |
<!-- narration-table:end -->

## 4. Verificação

- **Encaixe**: `produce.py narration 03` confere, para cada fala, se o início
  está dentro da cena, se o fim fica ≤ `end_by` e ≤ fim da cena, e se o
  intervalo até a próxima fala é ≥ 0,35 s (também em `tests/test_audio.py`).
- **Pronúncia e inteligibilidade**:
  `produce.py pronunciation 03 --asr-python <python-com-faster-whisper>`
  localiza os termos técnicos, aplica o léxico, gera amostras, transcreve com
  Whisper `small` (local) e sinaliza suspeitas. Resultado e transcrições:
  [AUDIT_G4_EP03.md](../../AUDIT_G4_EP03.md), §8.
- **Aparas**: o tratamento é o mesmo do EP01: silêncio das pontas aparado a
  −50 dBFS, com 40 ms de margem e fade de 5 ms.

## 5. Como regerar

```sh
cd videos
.venv/bin/python tools/produce.py narration 03                 # só o que mudou
.venv/bin/python tools/produce.py narration 03 --fala 06c      # regravar uma fala
.venv/bin/python tools/produce.py pronunciation 03             # amostras + relatório de pronúncia
.venv/bin/python tools/produce.py render 03                    # vídeo final com áudio
```

Regravar muda os bytes e pode mudar a duração em alguns centésimos. Depois de
regravar, rode `narration 03`, ouça as falas e só então gere um novo render
para o G4.
