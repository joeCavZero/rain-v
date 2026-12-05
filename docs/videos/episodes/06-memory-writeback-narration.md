# EP 06 — Roteiro de narração

> Episódio: [06-memory-writeback.md](06-memory-writeback.md) · Especificação visual: [06-memory-writeback-visual.md](06-memory-writeback-visual.md)
> Fonte versionável (texto, tempos, voz, trilha, mixagem): `videos/audio/ep06/audio.toml` · léxico da série: `videos/audio/lexicon.toml`
> Falas geradas e preservadas: `videos/audio/ep06/voice/*.wav` + `voice/takes.json` (hash, duração, parâmetros)
> Estado: **G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP06.md](../../AUDIT_G4_EP06.md))

## 1. Princípios

Os princípios são os mesmos do EP01 ao EP05 ([01-overview-narration.md](01-overview-narration.md), §1):

- A narração **complementa** o texto da tela e não o repete palavra por
  palavra. Os textos da tela são os do roteiro e não mudam.
- Cada fala começa **depois** do evento visual que comenta (`start` ≥ evento
  em `06-memory-writeback-visual.md`) e termina antes do próximo evento que
  não pode atravessar (`end_by`). Nenhuma fala passa para outra cena.
- Quando uma fala não cabe, o **texto é simplificado**. A velocidade da voz é
  a mesma em todas as falas (nenhuma frase foi acelerada), e nenhum tempo de
  cena foi alterado.
- Pausas: pelo menos 0,35 s entre falas (`min_gap`) e 0,22 s entre frases de
  uma mesma fala.

Restrições de conteúdo do EP06, conferidas fala a fala:

| Restrição | Como a narração a respeita |
| --- | --- |
| O endereço vem pronto de Execute | 02a: "A execução já somou a base e o deslocamento: é o endereço." |
| Memory e Writeback são um estágio | 02b: "tudo num só estágio" |
| A RAM e o banco só mudam na borda | 03b ("o x cinco o recebe na borda"), 03c ("só na borda"), 05e e 06d começam **depois** do tique correspondente |
| Store não escreve registrador | 03d: "A gravação não escreve no banco." |
| Sem arbitragem, sem espera | 04b: "Ninguém arbitra: todo pedido é atendido no mesmo ciclo." Nenhuma fala diz que há quatro acessos no traço |
| O load não "adivinha" o store: o RTL aplica o store da lane mais antiga | 05b (a memória ainda guarda zero), 05c (a porta aplica a gravação da lane mais antiga), 05d (só lanes mais antigas entram na cadeia) |
| Não afirmar reset da RAM | 05b diz "ainda guarda zero" (o valor do traço), sem dizer por quê; a nota da tela explica que o zero vem do banco de testes |
| Condições de escrita | 06c: válida, sem erro, destino ≠ x0 (e "escreve" = `reg_write`) |
| Aposentar ≠ escrever; nada a desfazer | 07b ("nunca chegam válidas: nada a desfazer"), 07c ("Dezessete aposentadas, só doze escritas") |
| Nada antes de aparecer | cada fala começa ≥ 0,25 s depois do seu evento (âncoras na tabela) |

Os sinais do RTL (`write_enable`, `retire_valid`, `request_valid`), as
máscaras, os endereços e os valores em hexadecimal aparecem só na tela. A
narração diz "a leitura" (o load), "a gravação" (o store), "a escrita" (o
writeback, no banco) e "a execução". As palavras "load", "store" e
"writeback" ficam só nas legendas.

## 2. Voz e pronúncia

A voz é a voz **R** da série, escolhida pelo responsável em 2026-12-05
([comparação](../narration-voice-comparison.md)): Piper `pt_BR-cadu-medium`,
`length_scale` 1,08, `noise_scale` 0,5, `noise_w` 0,333,
`sentence_silence` 0,22. São os mesmos valores do EP01 ao EP05, sem nenhum
ajuste neste episódio. Nenhum outro motor foi usado (nem Kokoro A/B). Vale o
**léxico da série** (`videos/audio/lexicon.toml`), em que **RAIN-V é sempre
"Rain Five"** (TTS: "Rêin Fáiv"). O EP06 não tem termo próprio no léxico.

| Escrito | Na narração | Observação |
| --- | --- | --- |
| RAIN-V | "Rêin Fáiv" (01a) | convenção da série; `candidata` até a escuta humana |
| load | **não é dito**: "a leitura" | — |
| store | **não é dito**: "a gravação" | — |
| writeback | **não é dito**: "a escrita", "escrever no banco" | tradução preferida do léxico |
| Execute | "a execução" | idem |
| lane(s) | "lane(s)" → "lêin(s)" | entrada `aprovada` do léxico da série |
| x5, x8, x14 | "x cinco", "x oito", "x catorze" | como no EP02–EP05 |

O resultado medido (fonemas, transcrição automática e suspeitas) está em
`videos/renders/pronuncia/ep06/relatorio.md`, gerado por
`produce.py pronunciation 06` (ver §4). **O agente não ouve áudio.** O relatório
aponta suspeitas, mas não aprova pronúncia nenhuma.

## 3. Falas

A tabela abaixo é regenerada por `produce.py narration 06` a partir de
`audio.toml` e de `voice/takes.json` (não edite à mão entre os marcadores).
"Estimada" é a conta de ~14 caracteres/s usada na redação; "Real" é a
duração do WAV gerado. Tempos em segundos do vídeo.

<!-- narration-table:start -->
| Fala | Cena | Início (s) | Fim (s) | Texto visível | Texto narrado | Estimada (s) | Real (s) | Pausa depois (s) | Sincronização |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01a | 1 | 1,05 | 3,51 | RAIN-V · EP 06 · Memory e Writeback: o resultado vira estado | RAIN-V: o resultado vira estado. | 2,5 | 2,46 | 2,24 | ancorada em 0,30 — logo, título e subtítulo entram; termina até 3,60 s (folga 0,09 s) |
| 02a | 2 | 5,75 | 9,62 | Execute já calculou o endereço: rs1 + imediato. | A execução já somou a base e o deslocamento: é o endereço. | 4,4 | 3,87 | 0,43 | ancorada em 5,60 — coluna "de Execute": 0x100, "endereço", 0 + 0x100; legenda 02a; termina até 9,70 s (folga 0,08 s) |
| 02b | 2 | 10,05 | 13,09 | Memory e Writeback são um só estágio. | Memória e escrita no banco: um só estágio. | 3,2 | 3,04 | 1,16 | ancorada em 9,90 — legenda 02b; a moldura do estágio pisca; termina até 13,30 s (folga 0,21 s) |
| 03a | 3 | 14,25 | 15,81 | Load: a RAM devolve o dado, que vai para o registrador. | A leitura pede a palavra. | 1,8 | 1,56 | 0,64 | ancorada em 14,20 — porta da L0, linha 0x100, "lido" 0x55; legenda 03a; termina até 16,10 s (folga 0,29 s) |
| 03b | 3 | 16,45 | 20,02 | Load: a RAM devolve o dado, que vai para o registrador. | A memória devolve o dado, e o x cinco o recebe na borda. | 4,2 | 3,57 | 1,23 | ancorada em 16,20 — "para o banco" 0x55, "memória", escreve? 0001; tique 19,40: x5 = 0x55; termina até 20,90 s (folga 0,88 s) |
| 03c | 3 | 21,25 | 25,07 | Store: a RAM muda na borda; nenhum registrador é escrito. | Agora uma gravação: o dado vai para a memória, mas só na borda. | 5,0 | 3,82 | 0,38 | ancorada em 21,00 — salto ao ciclo 9: sw x6 (0xAA, "na borda"), addi x8; legenda 03b; termina até 25,10 s (folga 0,03 s) |
| 03d | 3 | 25,45 | 29,29 | Store: a RAM muda na borda; nenhum registrador é escrito. | Os dois mudam juntos. A gravação não escreve no banco. | 4,1 | 3,84 | 0,96 | ancorada em 25,20 — tique: M[0x108] = 0xAA e x8 = 3 na mesma borda; termina até 29,30 s (folga 0,01 s) |
| 04a | 4 | 30,25 | 32,34 | Quatro lanes, quatro portas: nenhum acesso espera por outro. | Quatro lanes, quatro portas. | 2,2 | 2,09 | 0,51 | ancorada em 30,20 — as 4 portas acendem em sequência; legenda 04a; termina até 32,50 s (folga 0,16 s) |
| 04b | 4 | 32,85 | 35,51 | Quatro lanes, quatro portas: nenhum acesso espera por outro. | Sem árbitro: todo pedido é atendido. | 2,8 | 2,66 | 0,54 | ancorada em 32,60 — painel memory_arbiter.v:26-28; termina até 35,70 s (folga 0,19 s) |
| 04c | 4 | 36,05 | 39,19 | Lane inválida não faz pedido: não lê nem escreve a RAM. | Lane vazia, ou sem acesso, não faz pedido. | 3,5 | 3,14 | 1,06 | ancorada em 35,80 — ciclo 10: só a L1 pede; legenda 04b; termina até 39,30 s (folga 0,11 s) |
| 05a | 5 | 40,25 | 43,39 | No mesmo ciclo, o lw vê o sw da lane mais antiga. | Mesmo endereço, mesmo ciclo: grava e lê. | 3,4 | 3,14 | 0,46 | ancorada em 40,20 — salto ao ciclo 23: sw x13 e lw x14, ambos em 0x110; termina até 43,50 s (folga 0,11 s) |
| 05b | 5 | 43,85 | 45,53 | No mesmo ciclo, o lw vê o sw da lane mais antiga. | A memória ainda guarda zero. | 2,0 | 1,68 | 0,72 | ancorada em 43,60 — as duas portas vão à linha 0x110, que vale 0; termina até 45,90 s (folga 0,37 s) |
| 05c | 5 | 46,25 | 50,81 | No mesmo ciclo, o lw vê o sw da lane mais antiga. | Mas a porta da leitura aplica a gravação da lane mais antiga, e entrega o dado novo. | 6,2 | 4,56 | 0,44 | ancorada em 46,00 — cadeia da porta da L1: RAM 0 → store da L0 0x77 → lido 0x77; termina até 50,90 s (folga 0,09 s) |
| 05d | 5 | 51,25 | 54,76 | Nunca o de uma lane mais jovem: é a ordem do programa. | Lanes mais jovens nunca entram: ordem do programa. | 3,8 | 3,51 | 0,49 | ancorada em 51,00 — painel memory_4wide.v:59-62 (older<r); legenda 05b; termina até 54,90 s (folga 0,14 s) |
| 05e | 5 | 55,25 | 58,99 | Na borda: M[0x110] = 0x77 e x14 = 0x77. | Na borda, a memória e o x catorze recebem o mesmo valor. | 4,2 | 3,74 | 1,26 | ancorada em 55,00 — tique: M[0x110] = 0x77 e x14 = 0x77; legenda 05c em 55,80; termina até 59,30 s (folga 0,31 s) |
| 06a | 6 | 60,25 | 62,52 | (sem legenda) | Agora, uma soma e outra leitura. | 2,5 | 2,27 | 0,73 | ancorada em 60,20 — tique ao ciclo 25: add x15 e lw x16; termina até 62,90 s (folga 0,38 s) |
| 06b | 6 | 63,25 | 66,06 | O writeback escolhe: resultado de Execute ou dado da memória. | Escolhe: da execução, ou da memória. | 3,1 | 2,81 | 0,79 | ancorada em 63,00 — muxes do writeback; seleção em 64,20; legenda 06a; termina até 66,50 s (folga 0,44 s) |
| 06c | 6 | 66,85 | 69,94 | Escreve só se: válida, escreve registrador, sem erro e rd ≠ x0. | Só se vale, sem erro, e fora do x zero. | 3,3 | 3,09 | 0,81 | ancorada em 66,80 — painel writeback_unit.v:36-38; escreve? 0011; legenda 06b; termina até 70,40 s (folga 0,46 s) |
| 06d | 6 | 70,75 | 72,83 | Escreve só se: válida, escreve registrador, sem erro e rd ≠ x0. | Duas escritas, uma borda. | 2,0 | 2,08 | 0,42 | ancorada em 70,60 — tique: x15 = 0xEE e x16 = 0x77; termina até 72,95 s (folga 0,12 s) |
| 07a | 7 | 73,25 | 76,04 | Aposentar = sair válida de Memory/Writeback, sempre em ordem. | Aposentar é sair válida, sempre em ordem. | 3,2 | 2,79 | 0,66 | ancorada em 73,00 — linha do tempo do T1; legenda 07a; termina até 76,50 s (folga 0,46 s) |
| 07b | 7 | 76,70 | 80,08 | Aposentar = sair válida de Memory/Writeback, sempre em ordem. | Anuladas nunca chegam válidas: nada para desfazer. | 3,8 | 3,38 | 0,47 | ancorada em 74,20–80,20 — varredura dos ciclos 0–18 (✕ nos ciclos 6, 10, 15, 18); termina até 80,20 s (folga 0,12 s) |
| 07c | 7 | 80,55 | 83,31 | Aposentadas ≠ escritas: 17 saíram, só 12 escreveram registrador. | Dezessete saíram; só doze escreveram. | 2,9 | 2,76 | 1,94 | ancorada em 80,40 — "17 aposentadas · 12 escritas · 19 ciclos"; legenda 07b; termina até 84,30 s (folga 0,99 s) |
| 08a | 8 | 85,25 | 88,06 | 4 portas · ordem de programa · aposentadoria em ordem · Próximo: um programa completo, ciclo a ciclo | Quatro portas, e tudo sempre em ordem. | 3,0 | 2,81 | — | ancorada em 85,00 — resumo; "Próximo" em 86,50; termina até 89,50 s (folga 1,44 s) |
<!-- narration-table:end -->

## 4. Verificação

- **Encaixe**: `produce.py narration 06` confere, para cada fala, se o início
  está dentro da cena, se o fim fica ≤ `end_by` e ≤ fim da cena, e se o
  intervalo até a próxima fala é ≥ 0,35 s (também em `tests/test_audio.py`).
- **Pronúncia e inteligibilidade**:
  `produce.py pronunciation 06 --asr-python <python-com-faster-whisper>`
  localiza os termos técnicos, aplica o léxico, gera amostras, transcreve com
  Whisper `small` (local) e sinaliza suspeitas. Resultado e transcrições:
  [AUDIT_G4_EP06.md](../../AUDIT_G4_EP06.md).
- **Aparas**: o mesmo tratamento do EP01: silêncio das pontas aparado a
  −50 dBFS, com 40 ms de margem e fade de 5 ms.

## 5. Como regerar

```sh
cd videos
.venv/bin/python tools/produce.py narration 06                 # só o que mudou
.venv/bin/python tools/produce.py narration 06 --fala 05c      # regravar uma fala
.venv/bin/python tools/produce.py pronunciation 06             # amostras + relatório de pronúncia
.venv/bin/python tools/produce.py render 06                    # vídeo final com áudio
```

Regravar muda os bytes e pode mudar a duração em alguns centésimos. Depois de
regravar, rode `narration 06`, ouça as falas e só então gere um novo render
para o G4.
