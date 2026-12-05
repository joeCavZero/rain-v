# EP 04 — Roteiro de narração

> Episódio: [04-execution.md](04-execution.md) · Especificação visual: [04-execute-visual.md](04-execute-visual.md)
> Fonte versionável (texto, tempos, voz, trilha, mixagem): `videos/audio/ep04/audio.toml` · léxico da série: `videos/audio/lexicon.toml`
> Falas geradas e preservadas: `videos/audio/ep04/voice/*.wav` + `voice/takes.json` (hash, duração, parâmetros)
> Estado: **G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP04.md](../../AUDIT_G4_EP04.md))

## 1. Princípios

Os princípios são os mesmos do EP01, do EP02 e do EP03 ([01-overview-narration.md](01-overview-narration.md), §1):

- A narração **complementa** o texto da tela e não o repete palavra por
  palavra. Os textos da tela são os do roteiro e não mudam.
- Cada fala começa **depois** do evento visual que comenta (`start` ≥ evento
  em `04-execute-visual.md`) e termina antes do próximo evento que não pode
  atravessar (`end_by`). Nenhuma fala passa para outra cena.
- Quando uma fala não cabe, o **texto é simplificado**. A velocidade da voz é
  a mesma em todas as falas, e nenhum tempo de cena foi alterado.
- Pausas: pelo menos 0,35 s entre falas (`min_gap`) e 0,22 s entre frases de
  uma mesma fala.

Restrições de conteúdo do EP04, conferidas fala a fala:

| Restrição | Como a narração a respeita |
| --- | --- |
| Previsão, resolução e divergência são coisas diferentes | 06a fala da **previsão** ("a busca tinha apostado que não haveria salto"), 05c da **resolução** ("o desvio sempre salta") e 06b da **divergência** ("a previsão errou"). Nenhuma fala troca uma pela outra |
| Só as lanes **mais jovens** que o desvio são anuladas | 06c: "as lanes depois do desvio são anuladas"; 06e: "as outras duas continuam" (a mais antiga e o próprio desvio) |
| Presente, anulada, resultado calculado e escrita são estados distintos | 07a: "a instrução anulada calculou o resultado"; 07b: "mas o registrador oito continua zero". A narração nunca diz que a escrita foi "desfeita" |
| Penalidade: chega 3 ciclos depois, com 2 vazios | 07c: "dois ciclos ficam vazios" (no tique da 2ª bolha); 07d: "a correta chega três ciclos depois" (as duas medidas, em falas separadas) |
| Nada de encaminhamento (EP05) | os operandos de `add x7` (6 e 4) ficam só na tela, sem comentário |
| Nada antes do ciclo | 03a depois dos tokens do ciclo 2; 05a depois do salto para o ciclo 5; 06e no tique do ciclo 6; 07c no tique do ciclo 7 |

Os sinais do RTL (`kill_mask`, `ex_valid`, `wb_sel`), os endereços em
hexadecimal e as máscaras binárias aparecem só na tela. Ditos pelo TTS, seriam
longos e ambíguos ("um um zero zero"). A narração usa "anuladas", "o alvo",
"a busca" e "a unidade de desvio".

## 2. Voz e pronúncia

A voz é a voz **R** da série, escolhida pelo responsável em 2026-12-05
([comparação](../narration-voice-comparison.md)): Piper `pt_BR-cadu-medium`,
`length_scale` 1,08, `noise_scale` 0,5, `noise_w` 0,333,
`sentence_silence` 0,22. São os mesmos valores do EP01 ao EP03, sem nenhum
ajuste neste episódio. Nenhum outro motor foi usado. O EP04 não tem léxico
próprio: vale o **léxico da série** (`videos/audio/lexicon.toml`). Nele,
**RAIN-V é sempre "Rain Five"** (TTS: "Rêin Fáiv").

Termos técnicos do tema e como a narração os trata:

| Escrito | Na narração | Observação |
| --- | --- | --- |
| RAIN-V | "Rêin Fáiv" (01a) | convenção da série; `candidata` até a escuta humana |
| ALU | **não é dita**: "faz a conta", "unidade de cálculo", "somas" | o léxico sugere evitar a sigla ("á éle u", `candidata`) |
| branch unit, Branch | **não são ditos**: "unidade de desvio", "desvio" | tradução preferida do léxico (`prefer`) |
| Fetch | **não é dito**: "a busca" | tradução preferida do léxico |
| Execute | "execução" (08a) | tradução preferida do léxico |
| load, store, JAL, LUI | **não são ditos**: "acessos à memória", "saltos", "outras" | as siglas e mnemônicos ficam na tela |
| `kill_mask`, `ex_valid`, `wb_sel` | **não são ditos** | sinais do RTL ficam só na tela |
| lane | "lane" (02a, 03a, 06c, 08a) → "lêin" | entrada `aprovada` do léxico da série |

O resultado medido (fonemas, transcrição automática e suspeitas) está em
`videos/renders/pronuncia/ep04/relatorio.md`, gerado por
`produce.py pronunciation 04` (ver §4). **O agente não ouve áudio.** O relatório
aponta suspeitas, mas não aprova pronúncia nenhuma.

## 3. Falas

A tabela abaixo é regenerada por `produce.py narration 04` a partir de
`audio.toml` e de `voice/takes.json` (não edite à mão entre os marcadores).
"Estimada" é a conta de ~14 caracteres/s usada na redação; "Real" é a
duração do WAV gerado. Tempos em segundos do vídeo.

<!-- narration-table:start -->
| Fala | Cena | Início (s) | Fim (s) | Texto visível | Texto narrado | Estimada (s) | Real (s) | Pausa depois (s) | Sincronização |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01a | 1 | 1,05 | 3,31 | RAIN-V · EP 04 · Execute: quatro ALUs e a hora da verdade | RAIN-V: a hora da verdade. | 2,1 | 2,26 | 1,94 | ancorada em 0,30 — logo, título e subtítulo entram; termina até 3,60 s (folga 0,29 s) |
| 02a | 2 | 5,25 | 9,19 | Cada lane: escolhe operandos → ALU → escolhe o resultado. | Cada lane escolhe dois operandos, faz a conta e escolhe o resultado. | 5,1 | 3,94 | 2,06 | ancorada em 5,00 — muxes de operando + legenda 1; termina até 10,80 s (folga 1,61 s) |
| 02b | 2 | 11,25 | 15,13 | Ao lado, a branch unit decide desvios. | Ao lado, a unidade de desvio decide se o salto acontece. | 4,2 | 3,88 | 3,32 | ancorada em 11,00 — branch unit + legenda 2; termina até 16,20 s (folga 1,07 s) |
| 03a | 3 | 18,45 | 22,08 | Ciclo 2: quatro ALUs somam ao mesmo tempo. | No ciclo dois, as quatro lanes trabalham ao mesmo tempo. | 4,2 | 3,63 | 0,97 | ancorada em 18,20 — 4 tokens do ciclo 2 + legenda 1; termina até 22,60 s (folga 0,52 s) |
| 03b | 3 | 23,05 | 24,33 | x0 + 1 · x0 + 2 · x0 + 3 · x0 + 4 | Quatro somas juntas. | 1,4 | 1,28 | 1,32 | ancorada em 22,80 — os 4 resultados + legenda 2; termina até 25,20 s (folga 0,87 s) |
| 03c | 3 | 25,65 | 28,07 | arithmetic_logic_unit.v:101-103 | Cada lane tem a sua unidade de cálculo. | 2,8 | 2,42 | 2,18 | ancorada em 25,40 — painel da ALU; termina até 29,20 s (folga 1,13 s) |
| 04a | 4 | 30,25 | 32,19 | add, xor, mul… → ALU | Nem todo resultado é uma conta. | 2,2 | 1,94 | 0,36 | ancorada em 30,00 — tabela e mux de resultado, linha 1; termina até 32,20 s (folga 0,01 s) |
| 04b | 4 | 32,55 | 35,04 | Load e store usam a ALU para calcular o endereço. | Acessos à memória somam para achar o endereço. | 3,3 | 2,49 | 1,21 | ancorada em 32,00 — linha lw, sw + legenda 1; termina até 35,90 s (folga 0,86 s) |
| 04c | 4 | 36,25 | 38,40 | JAL guarda PC + 4; LUI guarda o imediato. | Saltos guardam o endereço de volta. | 2,5 | 2,15 | 2,45 | ancorada em 36,00 — linha lui + legenda 2; termina até 39,90 s (folga 1,50 s) |
| 05a | 5 | 40,85 | 42,67 | ciclo 5 | Agora, o ciclo cinco. | 1,8 | 1,82 | 0,38 | ancorada em 40,60 — tokens do ciclo 5; termina até 42,70 s (folga 0,03 s) |
| 05b | 5 | 43,05 | 47,17 | A branch unit compara rs1 e rs2 e calcula o alvo. | A unidade de desvio compara os dois registradores e calcula o alvo. | 4,8 | 4,12 | 1,28 | ancorada em 42,80 — branch unit da lane 1 + legenda 1; termina até 48,10 s (folga 0,93 s) |
| 05c | 5 | 48,45 | 51,27 | beq x0, x0: sempre tomado → alvo 0x1C + 8 = 0x24 | Zero é igual a zero: o desvio sempre salta. | 3,3 | 2,82 | 3,58 | ancorada em 48,20 — legenda 2; termina até 53,20 s (folga 1,93 s) |
| 06a | 6 | 54,85 | 57,44 | Previsto: 0x20 · não tomado · BTB vazio | A busca tinha apostado que não haveria salto. | 3,2 | 2,59 | 1,21 | ancorada em 54,60 — Previsto (Real em 56,0); termina até 58,40 s (folga 0,96 s) |
| 06b | 6 | 58,65 | 59,80 | Previsto: 0x20. Real: 0x24. A previsão errou. | A previsão errou. | 1,2 | 1,15 | 1,05 | ancorada em 57,40 — ≠ e ✕; painel em 58,8; termina até 60,40 s (folga 0,60 s) |
| 06c | 6 | 60,85 | 63,31 | Anula as lanes mais jovens: kill_mask = 1100 | As lanes depois do desvio são anuladas. | 2,8 | 2,46 | 1,14 | ancorada em 60,60 — coluna kill_mask + legenda 2; termina até 64,00 s (folga 0,69 s) |
| 06d | 6 | 64,45 | 67,64 | Esvazia a fila e recomeça a busca em 0x24. | A fila é esvaziada, e a busca recomeça no alvo. | 3,6 | 3,19 | 2,01 | ancorada em 64,20 — fila descartada + legenda 3; termina até 69,20 s (folga 1,56 s) |
| 06e | 6 | 69,65 | 71,46 | seguem para Mem/WB | As outras duas continuam. | 1,8 | 1,81 | 0,79 | ancorada em 69,40 — tique: L0 e L1 seguem para Mem/WB; termina até 71,80 s (folga 0,34 s) |
| 07a | 7 | 72,25 | 74,74 | Em Execute → Resultado calculado → Anulada → Escrita em x8: não | A instrução anulada calculou o resultado. | 2,9 | 2,49 | 0,41 | ancorada em 72,00 — cartões da instrução anulada; termina até 74,90 s (folga 0,16 s) |
| 07b | 7 | 75,15 | 77,54 | x8 nunca é escrito: o caminho errado não chega ao estado. | Mas o registrador oito continua zero. | 2,6 | 2,39 | 2,16 | ancorada em 74,80 — banco no estado final + legenda 1 (73,2); termina até 78,40 s (folga 0,86 s) |
| 07c | 7 | 79,70 | 81,54 | Execute: bolha · bolha | Dois ciclos ficam vazios. | 1,8 | 1,84 | 0,36 | ancorada em 79,40 — tique 6 → 7: a 2ª bolha em Execute; termina até 81,70 s (folga 0,16 s) |
| 07d | 7 | 81,90 | 84,42 | Custo: a instrução certa chega a Execute 3 ciclos depois. | A correta chega três ciclos depois. | 2,5 | 2,52 | 0,83 | ancorada em 81,00 — chaves da penalidade + legenda 2; termina até 84,45 s (folga 0,03 s) |
| 08a | 8 | 85,25 | 89,15 | 4 lanes · resultados em paralelo · desvios conferidos em Execute | Quatro lanes em paralelo, e desvios conferidos na execução. | 4,5 | 3,90 | — | ancorada em 85,00 — resumo entra; termina até 89,50 s (folga 0,35 s) |
<!-- narration-table:end -->

## 4. Verificação

- **Encaixe**: `produce.py narration 04` confere, para cada fala, se o início
  está dentro da cena, se o fim fica ≤ `end_by` e ≤ fim da cena, e se o
  intervalo até a próxima fala é ≥ 0,35 s (também em `tests/test_audio.py`).
- **Pronúncia e inteligibilidade**:
  `produce.py pronunciation 04 --asr-python <python-com-faster-whisper>`
  localiza os termos técnicos, aplica o léxico, gera amostras, transcreve com
  Whisper `small` (local) e sinaliza suspeitas. Resultado e transcrições:
  [AUDIT_G4_EP04.md](../../AUDIT_G4_EP04.md), §8.
- **Aparas**: o mesmo tratamento do EP01: silêncio das pontas aparado a
  −50 dBFS, com 40 ms de margem e fade de 5 ms.

## 5. Como regerar

```sh
cd videos
.venv/bin/python tools/produce.py narration 04                 # só o que mudou
.venv/bin/python tools/produce.py narration 04 --fala 06c      # regravar uma fala
.venv/bin/python tools/produce.py pronunciation 04             # amostras + relatório de pronúncia
.venv/bin/python tools/produce.py render 04                    # vídeo final com áudio
```

Regravar muda os bytes e pode mudar a duração em alguns centésimos. Depois de
regravar, rode `narration 04`, ouça as falas e só então gere um novo render
para o G4.
