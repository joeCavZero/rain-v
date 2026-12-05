# EP 02 — Roteiro de narração

> Episódio: [02-fetch.md](02-fetch.md) · Especificação visual: [02-fetch-visual.md](02-fetch-visual.md)
> Fonte versionável (texto, tempos, voz, trilha, mixagem): `videos/audio/ep02/audio.toml` · léxico da série: `videos/audio/lexicon.toml`
> Falas geradas e preservadas: `videos/audio/ep02/voice/*.wav` + `voice/takes.json` (hash, duração, parâmetros)
> Estado: **G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP02.md](../../AUDIT_G4_EP02.md))

## 1. Princípios

Os princípios são os mesmos do EP01 ([01-overview-narration.md](01-overview-narration.md), §1):

- A narração **complementa** o texto da tela e não o repete palavra por
  palavra. Os textos visíveis do vídeo são os do roteiro e não mudam.
- Cada fala começa **depois** do evento visual que comenta (`start` ≥ evento
  em `02-fetch-visual.md`) e termina antes do próximo evento que não pode
  atravessar (`end_by`). Nenhuma fala passa para outra cena.
- Quando uma fala não cabe, o **texto é simplificado**. A velocidade da voz é
  a mesma em todas as falas e nenhum tempo de cena foi alterado.
- Pausas: pelo menos 0,35 s entre falas (`min_gap`) e 0,22 s entre frases de
  uma mesma fala.

Restrições de conteúdo específicas do EP02, verificadas fala a fala:

| Restrição | Como a narração a respeita |
| --- | --- |
| O preditor não é perfeito | 07c diz "Errou" e mostra o recuo do contador; 05c diz que é uma **previsão** |
| O BTB não é memória de instruções | 05a: o BTB "diz se o PC é um desvio, e para onde ele vai" — não guarda instruções |
| O contador tem 2 bits | 05b: "contador de dois bits"; os estados não são lidos como números decimais ("10" nunca é dito "dez") |
| A fila não é um estágio | 03a: "fila de oito lugares", sem a palavra "estágio" |
| A busca é limitada | 02a: "quatro instruções"; 03c: "sobra uma vaga só. A busca espera" |
| A previsão não resolve o desvio | 04b: o desvio "só se resolve na execução; a busca adivinha"; 06a/06b falam do caminho **previsto**; 07a–07c só entram com os cartões dos desvios já resolvidos |
| Nada do EP04 | 07c diz só "o processador corrige o caminho", sem explicar como (o texto da tela remete ao EP 04) |
| Nada antes do ciclo | 07a–07c entram junto com os cartões dos ciclos 9, 13 e 14, nunca antes |

Os endereços em hexadecimal (0x2C, 0x30…) aparecem só na tela: lidos pelo TTS
eles seriam longos e pouco claros ("zero xis dois cê"). A narração fala de "o
desvio" e "o alvo".

## 2. Voz e pronúncia

A voz é a mesma do EP01, confirmada pelo responsável em 2026-12-05 como a voz
da série ([comparação](../narration-voice-comparison.md)): Piper `pt_BR-cadu-medium`, `length_scale` 1,08,
`noise_scale` 0,5, `noise_w` 0,333 (detalhes e licença em
[01-overview-narration.md](01-overview-narration.md), §2). O EP02 não tem
léxico próprio: vale o **léxico da série** (`videos/audio/lexicon.toml`).
Nele, **RAIN-V é sempre "Rain Five"** (TTS: "Rêin Fáiv"), a convenção
permanente da marca.

Termos técnicos das falas do EP02 e como saem no TTS:

| Escrito | Ao TTS | Observação |
| --- | --- | --- |
| RAIN-V | "Rêin Fáiv" | convenção da série; status `candidata` até a escuta humana |
| Fetch, Execute, Decode, Issue | **não são ditos**: a fala usa "a busca", "na execução", "decodificação e emissão" | traduções preferidas do léxico (`prefer`); o procedimento sinalizou a primeira versão, que dizia os nomes em inglês. A tela mantém os nomes dos estágios |
| CPU | **não é dita**: 07c usa "o processador" | a transcrição de "a CPU corrige" saiu ilegível ("acepelcorri") |
| BTB, PC | (grafia original) | o eSpeak soletra as siglas; transcritas corretamente em todas as falas |

O resultado medido (fonemas, transcrição automática e suspeitas) está em
`videos/renders/pronuncia/ep02/relatorio.md`, gerado por
`produce.py pronunciation 02` (ver §4). **O agente não ouve áudio.** O relatório
aponta suspeitas, mas não aprova pronúncia nenhuma.

## 3. Falas

A tabela abaixo é regenerada por `produce.py narration 02` a partir de
`audio.toml` e de `voice/takes.json` (não edite à mão entre os marcadores).
"Estimada" é a conta de ~14 caracteres/s usada na redação; "Real" é a
duração do WAV gerado. Tempos em segundos do vídeo.

<!-- narration-table:start -->
| Fala | Cena | Início (s) | Fim (s) | Texto visível | Texto narrado | Estimada (s) | Real (s) | Pausa depois (s) | Sincronização |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01a | 1 | 1,05 | 3,08 | RAIN-V · EP 02 · Fetch: buscar 4 e prever o caminho | RAIN-V: buscar e prever. | 2,0 | 2,03 | 1,82 | ancorada em 0,30 — título e subtítulo entram; termina até 3,90 s (folga 0,82 s) |
| 02a | 2 | 4,90 | 8,33 | A cada ciclo, o PC seleciona 4 instruções consecutivas. | A cada ciclo, o PC aponta quatro instruções seguidas. | 4,0 | 3,43 | 0,77 | ancorada em 4,60 — janela de busca e 4 tokens + legenda 1; termina até 8,70 s (folga 0,37 s) |
| 02b | 2 | 9,10 | 13,48 | Sem desvio previsto: próximo PC = PC + 16. | Sem desvio previsto, o próximo PC é o atual mais dezesseis. | 4,5 | 4,38 | 3,22 | ancorada em 8,80 — destaque de else if (enable) + legenda 2; termina até 13,60 s (folga 0,12 s) |
| 03a | 3 | 16,70 | 18,55 | Fila · ocupação: 0 · vagas: 8 | Elas entram numa fila de oito. | 2,1 | 1,85 | 0,70 | ancorada em 16,60 — fila vazia e tokens do ciclo 0; termina até 19,00 s (folga 0,45 s) |
| 03b | 3 | 19,25 | 22,65 | Cada entrada guarda a instrução, PC e previsão feita no Fetch. | Cada entrada leva a instrução, o PC e a previsão. | 3,8 | 3,40 | 2,00 | ancorada em 19,00 — legenda 1 + anatomia da entrada; termina até 22,70 s (folga 0,05 s) |
| 03c | 3 | 24,65 | 28,93 | Ciclo 3: só 1 vaga. Um grupo precisa de 4 — Fetch espera. | No ciclo três, sobra uma vaga só. A busca espera. | 4,0 | 4,28 | 1,92 | ancorada em 24,40 — stall: PC em SIG_STALL + cadeado + legenda 2; termina até 29,30 s (folga 0,37 s) |
| 04a | 4 | 30,85 | 33,46 | Depois de 0x30, buscar 0x34 ou voltar para 0x2C? | Depois do desvio, qual caminho buscar? | 3,0 | 2,61 | 3,69 | ancorada em 30,60 — setas tomado / não tomado + legenda 1; termina até 33,80 s (folga 0,34 s) |
| 04b | 4 | 37,15 | 40,80 | O desvio só é resolvido em Execute. O Fetch precisa adivinhar antes. | O desvio só se resolve na execução; a busca adivinha. | 4,0 | 3,65 | 2,25 | ancorada em 36,90 — chave ≥ 2 ciclos + legenda 2; termina até 41,30 s (folga 0,50 s) |
| 05a | 5 | 43,05 | 46,59 | BTB: este PC é um desvio? Para onde ele vai? | O BTB indica se o PC é um desvio, e para onde ele vai. | 4,1 | 3,54 | 3,66 | ancorada em 42,80 — PCs consultados + legenda 1; termina até 46,70 s (folga 0,11 s) |
| 05b | 5 | 50,25 | 52,71 | Contador de 2 bits: ele costuma ser tomado? | O contador de dois bits guarda o costume. | 2,9 | 2,46 | 0,54 | ancorada em 50,00 — contador entra + legenda 2; termina até 52,90 s (folga 0,19 s) |
| 05c | 5 | 53,25 | 56,44 | Previsto tomado = acerto no BTB E (contador ≥ 10 ou salto incondicional). | Prevê tomado se o BTB acerta e o contador concorda. | 3,6 | 3,19 | 4,41 | ancorada em 53,00 — previsão: estado 10 + BTB + legenda 3; termina até 57,30 s (folga 0,86 s) |
| 06a | 6 | 60,85 | 63,49 | O grupo é cortado no primeiro desvio previsto tomado. | O grupo para no primeiro desvio previsto tomado. | 3,4 | 2,64 | 0,61 | ancorada em 60,60 — corte de L2 e L3 + legenda 1; termina até 63,90 s (folga 0,41 s) |
| 06b | 6 | 64,10 | 66,17 | O PC salta direto para o alvo: 0x2C. | E o PC salta direto para o alvo. | 2,3 | 2,07 | 2,58 | ancorada em 64,00 — tique c10→c11 (legenda 2 em 62,4); termina até 66,90 s (folga 0,73 s) |
| 06c | 6 | 68,75 | 73,28 | Ciclo 12: a próxima volta já está na fila — sem bolha. | No ciclo doze, a próxima volta já está na fila. Sem bolha. | 4,6 | 4,53 | 1,57 | ancorada em 68,50 — janela da fila + legenda 3; termina até 73,30 s (folga 0,02 s) |
| 07a | 7 | 74,85 | 76,55 | Resolvido em Execute, treina o contador; se tomado, também o BTB. | O desvio treina o contador. | 1,9 | 1,70 | 1,10 | ancorada em 74,60 — cartão 1 + legenda 1; termina até 77,30 s (folga 0,75 s) |
| 07b | 7 | 77,65 | 79,78 | fim do ciclo 13 · real: tomado · previsto: tomado | Acertou: o contador sobe. | 2,0 | 2,13 | 0,67 | ancorada em 77,40 — cartão 2 (acerto, 10 → 11); termina até 80,10 s (folga 0,32 s) |
| 07c | 7 | 80,45 | 83,94 | Quando a previsão erra, a CPU corrige o caminho (EP 04). | Errou: ele desce, e o processador corrige o caminho. | 4,2 | 3,49 | 2,81 | ancorada em 80,20 — cartão 3 (erro) + legenda 2; termina até 84,30 s (folga 0,36 s) |
| 08a | 8 | 86,75 | 89,25 | Próximo: Decode e Issue — quem pode ir agora? | A seguir: decodificação e emissão. | 2,7 | 2,50 | — | ancorada em 86,50 — Próximo: Decode e Issue; termina até 89,50 s (folga 0,25 s) |
<!-- narration-table:end -->

## 4. Verificação

- **Encaixe**: `produce.py narration 02` confere, para cada fala, se o início
  está dentro da cena, se o fim fica ≤ `end_by` e ≤ fim da cena, e se o
  intervalo até a próxima fala é ≥ 0,35 s (também em `tests/test_audio.py`).
- **Pronúncia e inteligibilidade**:
  `produce.py pronunciation 02 --asr-python <python-com-faster-whisper>`
  - localiza os termos técnicos e aplica o léxico;
  - gera amostras e a demonstração `renders/pronuncia/ep02/demonstracao.wav`;
  - transcreve com Whisper `small` (local);
  - sinaliza suspeitas.

  Resultado: a única suspeita restante é "RAIN-V: candidata, precisa de
  escuta humana". A transcrição das 18 falas finais está em
  `renders/pronuncia/ep02/falas_asr.json`. Quatro falas foram reescritas e
  uma regravada porque a transcrição as ouvia errado (detalhes em
  [AUDIT_G4_EP02.md](../../AUDIT_G4_EP02.md), §8).
- **Aparas**: o tratamento é o mesmo do EP01: silêncio das pontas aparado a
  −50 dBFS, com 40 ms de margem e fade de 5 ms.

## 5. Como regerar

```sh
cd videos
.venv/bin/python tools/produce.py narration 02                 # só o que mudou
.venv/bin/python tools/produce.py narration 02 --fala 05c      # regravar uma fala
.venv/bin/python tools/produce.py pronunciation 02             # amostras + relatório de pronúncia
.venv/bin/python tools/produce.py render 02                    # vídeo final com áudio
```

Regravar muda os bytes e pode mudar a duração em alguns centésimos. Depois de
regravar, rode `narration 02`, ouça as falas e só então gere um novo render
para o G4.
