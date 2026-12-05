# EP 05 — Roteiro de narração

> Episódio: [05-hazards-forwarding.md](05-hazards-forwarding.md) · Especificação visual: [05-hazards-forwarding-visual.md](05-hazards-forwarding-visual.md)
> Fonte versionável (texto, tempos, voz, trilha, mixagem): `videos/audio/ep05/audio.toml` · léxico da série: `videos/audio/lexicon.toml`
> Falas geradas e preservadas: `videos/audio/ep05/voice/*.wav` + `voice/takes.json` (hash, duração, parâmetros)
> Estado: **G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP05.md](../../AUDIT_G4_EP05.md))

## 1. Princípios

Os princípios são os mesmos do EP01 ao EP04 ([01-overview-narration.md](01-overview-narration.md), §1):

- A narração **complementa** o texto da tela e não o repete palavra por
  palavra. Os textos da tela são os do roteiro e não mudam.
- Cada fala começa **depois** do evento visual que comenta (`start` ≥ evento
  em `05-hazards-forwarding-visual.md`) e termina antes do próximo evento que
  não pode atravessar (`end_by`). Nenhuma fala passa para outra cena.
- Quando uma fala não cabe, o **texto é simplificado**. A velocidade da voz é
  a mesma em todas as falas (nenhuma frase foi acelerada), e nenhum tempo de
  cena foi alterado.
- Pausas: pelo menos 0,35 s entre falas (`min_gap`) e 0,22 s entre frases de
  uma mesma fala.

Restrições de conteúdo do EP05, conferidas fala a fala:

| Restrição | Como a narração a respeita |
| --- | --- |
| O termo **forwarding** é apresentado e explicado | 03a: "O forwarding é um atalho." (com a legenda "o valor é desviado direto de onde ele já existe"); 03b/03c dizem de onde vem cada valor; 06b volta ao termo |
| Prioridade é por **idade**, não por número de lane | 04a: "Oito escritas, por ordem de idade."; 04d: "O sete está numa lane maior, mas é mais antigo: fica de fora." |
| O banco não muda antes da escrita real | 02b: "só chega ao banco no fim do ciclo quatro"; 06a ("o banco ainda tem o sete antigo") começa **depois** do tique 5 → 6, que é quando o 7 entra no banco |
| 7 antigo × 0x55 novo no ciclo 6 | 06a (o 7 do banco), 06b (o forwarding entrega o valor novo), 06c (o 7 não é usado) |
| O stall não para a CPU inteira | 05c: "A soma fica travada, e as de trás esperam junto"; 05d: "A leitura avança, e uma bolha entra na execução" |
| Bloqueada, prefixo e fila são coisas diferentes | 07a: "a travada é a terceira: as duas antes dela saem"; 07b: "Em ordem: ninguém passa à frente." |
| Nada antes de aparecer | cada fala começa ≥ 0,25 s depois do seu evento (âncoras na tabela) |

Os sinais do RTL (`forward_source`, `issue_valid`, `pending_rs1`), as máscaras
e os valores em hexadecimal aparecem só na tela. A narração diz "a leitura"
(o load), "a escrita" (Memory/Writeback), "o valor novo" e "o sete antigo".
As palavras "load" e "stall" ficam só nas legendas.

## 2. Voz e pronúncia

A voz é a voz **R** da série, escolhida pelo responsável em 2026-12-05
([comparação](../narration-voice-comparison.md)): Piper `pt_BR-cadu-medium`,
`length_scale` 1,08, `noise_scale` 0,5, `noise_w` 0,333,
`sentence_silence` 0,22. São os mesmos valores do EP01 ao EP04, sem nenhum
ajuste neste episódio. Nenhum outro motor foi usado (nem Kokoro A/B). Vale o
**léxico da série** (`videos/audio/lexicon.toml`), em que **RAIN-V é sempre
"Rain Five"** (TTS: "Rêin Fáiv"), mais um termo próprio do EP05.

Termos técnicos do tema e como a narração os trata:

| Escrito | Na narração | Observação |
| --- | --- | --- |
| RAIN-V | "Rêin Fáiv" (01a) | convenção da série; `candidata` até a escuta humana |
| forwarding | "fór uórdin" (03a, 06b) | **novo**, `[lexicon.forwarding]` do episódio, `candidata`. Sem léxico, o Piper lê fˌoɾwaɾdʒˈĩŋɡ ("forvardjíngue", tônica no fim); com a grafia, fˈɔɾ wˈɔɾdʒĩŋ. Das 5 grafias testadas, é a única que o Whisper transcreve como "forwarding" |
| load | **não é dito**: "a leitura", "leitura da memória" | evita um segundo anglicismo no mesmo episódio |
| stall | **não é dito**: "fica travada", "esperam" | idem |
| Execute | "execução" | tradução preferida do léxico |
| Memory/Writeback | "a escrita" (03c) | — |
| lane | "lane" (04d) → "lêin" | entrada `aprovada` do léxico da série |
| x5, x3 | "x cinco", "x três" | como no EP02–EP04 |

O resultado medido (fonemas, transcrição automática e suspeitas) está em
`videos/renders/pronuncia/ep05/relatorio.md`, gerado por
`produce.py pronunciation 05` (ver §4). **O agente não ouve áudio.** O relatório
aponta suspeitas, mas não aprova pronúncia nenhuma.

## 3. Falas

A tabela abaixo é regenerada por `produce.py narration 05` a partir de
`audio.toml` e de `voice/takes.json` (não edite à mão entre os marcadores).
"Estimada" é a conta de ~14 caracteres/s usada na redação; "Real" é a
duração do WAV gerado. Tempos em segundos do vídeo.

<!-- narration-table:start -->
| Fala | Cena | Início (s) | Fim (s) | Texto visível | Texto narrado | Estimada (s) | Real (s) | Pausa depois (s) | Sincronização |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01a | 1 | 1,05 | 3,29 | RAIN-V · EP 05 · Hazards e Forwarding | RAIN-V: dependências. | 1,8 | 2,24 | 4,71 | ancorada em 0,30 — logo, título e subtítulo entram; termina até 3,60 s (folga 0,31 s) |
| 02a | 2 | 8,00 | 9,85 | add x6 precisa de x5 no ciclo 3. | A soma precisa do x cinco. | 1,9 | 1,85 | 0,40 | ancorada em 7,80 — marca vermelha em add x6, ciclo 3 + legenda 1; termina até 9,90 s (folga 0,05 s) |
| 02b | 2 | 10,25 | 13,03 | O banco só recebe x5 no fim do ciclo 4. | Mas ele só chega ao banco no fim do ciclo quatro. | 3,5 | 2,78 | 2,82 | ancorada em 10,00 — seta até a estrela (fim do ciclo 4) + legenda 2; termina até 13,30 s (folga 0,27 s) |
| 03a | 3 | 15,85 | 17,47 | Forwarding: o valor é desviado direto de onde ele já existe. | O forwarding é um atalho. | 1,8 | 1,62 | 0,58 | ancorada em 15,60 — muxes dos operandos + legenda 1; termina até 17,70 s (folga 0,23 s) |
| 03b | 3 | 18,05 | 20,30 | x5 = 3 (Execute, fonte 3) | O x cinco vem direto da execução. | 2,4 | 2,25 | 0,35 | ancorada em 17,80 — seta de Execute até o mux de rs1; termina até 20,30 s (folga 0,00 s) |
| 03c | 3 | 20,65 | 22,50 | x5 = 3 vem de Execute · x3 = 3 vem de Memory/Writeback | E o x três vem da escrita. | 1,9 | 1,85 | 0,75 | ancorada em 20,40 — seta de Mem/WB até o mux de rs2 + legenda 2; termina até 22,90 s (folga 0,40 s) |
| 03d | 3 | 23,25 | 25,49 | banco: 0 riscado nos dois operandos | O valor antigo do banco fica de fora. | 2,6 | 2,24 | 2,76 | ancorada em 23,00 — painel forwarding_unit.v:35-37; termina até 27,30 s (folga 1,81 s) |
| 04a | 4 | 28,25 | 30,56 | 8 escritas em voo: 4 em Execute, 4 em Memory/Writeback. | Oito escritas, por ordem de idade. | 2,7 | 2,31 | 0,69 | ancorada em 28,00 — varredura das fontes 0 → 7 + legenda 1; termina até 30,90 s (folga 0,34 s) |
| 04b | 4 | 31,25 | 32,32 | programa hazards (T2) · ciclo 5 | Novo programa. | 1,0 | 1,07 | 0,73 | ancorada em 31,00 — troca para o programa hazards (T2), ciclo 5; termina até 32,70 s (folga 0,38 s) |
| 04c | 4 | 33,05 | 34,62 | Duas escritas no mesmo registrador? Vale a mais jovem. | Duas vão para o x cinco. | 1,7 | 1,57 | 0,43 | ancorada em 32,80 — fontes 3 e 4 acesas + legenda 2; termina até 34,70 s (folga 0,08 s) |
| 04d | 4 | 35,05 | 38,66 | superada | O sete está numa lane maior, mas é mais antigo: fica de fora. | 4,9 | 3,61 | 1,54 | ancorada em 34,80 — fonte 4 riscada: superada; termina até 39,30 s (folga 0,64 s) |
| 05a | 5 | 40,20 | 42,08 | Em Execute, o load só tem o endereço: o dado não existe. | A leitura só tem o endereço. | 2,0 | 1,88 | 0,37 | ancorada em 40,00 — endereço · dado: ? + legenda 1; termina até 42,10 s (folga 0,02 s) |
| 05b | 5 | 42,45 | 43,94 | rs1 · x5 · rs2 · x5 | O dado ainda não existe. | 1,7 | 1,49 | 0,91 | ancorada em 42,20 — muxes dos operandos (entradas encaminhadas apagadas); termina até 44,50 s (folga 0,56 s) |
| 05c | 5 | 44,85 | 48,02 | Stall de 1 ciclo: a janela espera; Execute e Mem/WB seguem. | A soma fica travada, e as de trás esperam junto. | 3,7 | 3,17 | 1,03 | ancorada em 44,60 — cadeado, issue_valid = 0000, stall + legenda 2; termina até 48,70 s (folga 0,68 s) |
| 05d | 5 | 49,05 | 52,33 | bolha · mesma janela | A leitura avança, e uma bolha entra na execução. | 3,7 | 3,28 | 1,92 | ancorada em 48,80 — tique 5 → 6: o load avança, bolha em Execute, mesma janela; termina até 53,30 s (folga 0,97 s) |
| 06a | 6 | 54,25 | 56,25 | No ciclo 6, o banco ainda tem x5 = 7: valor antigo. | O banco ainda tem o sete antigo. | 2,3 | 2,00 | 0,60 | ancorada em 54,00 — banco = 7 nas entradas dos muxes + legenda 1; termina até 56,50 s (folga 0,25 s) |
| 06b | 6 | 56,85 | 58,94 | O forwarding entrega 0x55, de Memory/Writeback; o 7 não é usado. | O forwarding entrega o valor novo. | 2,4 | 2,09 | 0,91 | ancorada em 56,60 — setas da fonte 7 (0x55) até os dois muxes + legenda 2; termina até 59,50 s (folga 0,56 s) |
| 06c | 6 | 59,85 | 62,50 | issue_valid = 0001 | O sete não é usado, e a soma é emitida. | 3,0 | 2,65 | 2,10 | ancorada em 59,60 — cadeado abre, issue_valid = 0001; termina até 63,30 s (folga 0,80 s) |
| 06d | 6 | 64,60 | 67,27 | x6 = 0x55 + 0x55 = 0xAA | Com o valor certo, depois de um só ciclo. | 3,2 | 2,67 | 2,38 | ancorada em 64,40 — resultado 0xAA em Execute + legenda 3; termina até 67,30 s (folga 0,03 s) |
| 07a | 7 | 69,65 | 73,00 | Ciclo 9: o prefixo pronto sai; o resto espera, em ordem. | Agora a travada é a terceira: as duas antes dela saem. | 4,1 | 3,35 | 0,55 | ancorada em 69,40 — cadeado na L2, issue_valid = 0011 + legenda; termina até 73,20 s (folga 0,20 s) |
| 07b | 7 | 73,55 | 75,85 | espera (em ordem) | Em ordem: ninguém passa à frente. | 2,6 | 2,30 | 1,40 | ancorada em 69,40 — L3 esmaecida: espera (em ordem); termina até 76,30 s (folga 0,45 s) |
| 08a | 8 | 77,25 | 79,25 | produtor em Execute ou Mem/WB · forwarding · 0 ciclos | Valor em voo: sem espera. | 2,0 | 2,00 | 0,60 | ancorada em 77,00 — linha 1 da tabela; termina até 79,50 s (folga 0,25 s) |
| 08b | 8 | 79,85 | 81,55 | produtor de ALU no mesmo grupo · espera 1 ciclo + forwarding · 1 ciclo | No mesmo grupo: um ciclo. | 2,0 | 1,70 | 0,70 | ancorada em 79,60 — linha 2 da tabela; termina até 81,90 s (folga 0,35 s) |
| 08c | 8 | 82,25 | 84,07 | produtor é load em Execute · stall · 1 ciclo | Dado da memória: um ciclo. | 2,1 | 1,82 | 1,18 | ancorada em 82,00 — linha 3 da tabela; termina até 84,30 s (folga 0,23 s) |
| 09a | 9 | 85,25 | 88,99 | Forwarding sempre que possível · stall só quando o dado não existe | O atalho sempre que dá; a espera só quando o dado não existe. | 4,6 | 3,74 | — | ancorada em 85,00 — resumo entra; termina até 89,50 s (folga 0,51 s) |
<!-- narration-table:end -->

## 4. Verificação

- **Encaixe**: `produce.py narration 05` confere, para cada fala, se o início
  está dentro da cena, se o fim fica ≤ `end_by` e ≤ fim da cena, e se o
  intervalo até a próxima fala é ≥ 0,35 s (também em `tests/test_audio.py`).
- **Pronúncia e inteligibilidade**:
  `produce.py pronunciation 05 --asr-python <python-com-faster-whisper>`
  localiza os termos técnicos, aplica o léxico, gera amostras, transcreve com
  Whisper `small` (local) e sinaliza suspeitas. Resultado e transcrições:
  [AUDIT_G4_EP05.md](../../AUDIT_G4_EP05.md).
- **Aparas**: o mesmo tratamento do EP01: silêncio das pontas aparado a
  −50 dBFS, com 40 ms de margem e fade de 5 ms.

## 5. Como regerar

```sh
cd videos
.venv/bin/python tools/produce.py narration 05                 # só o que mudou
.venv/bin/python tools/produce.py narration 05 --fala 06b      # regravar uma fala
.venv/bin/python tools/produce.py pronunciation 05             # amostras + relatório de pronúncia
.venv/bin/python tools/produce.py render 05                    # vídeo final com áudio
```

Regravar muda os bytes e pode mudar a duração em alguns centésimos. Depois de
regravar, rode `narration 05`, ouça as falas e só então gere um novo render
para o G4.
