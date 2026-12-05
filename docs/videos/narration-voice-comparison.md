# Narração da série — comparação de vozes (Fase 7)

| Item | Estado |
| --- | --- |
| Pedido | trocar a voz `pt_BR-cadu-medium` (Piper), considerada robótica pelo responsável, por uma voz masculina pt-BR mais natural |
| Fase | **encerrada: o responsável escolheu a voz R** (2026-12-05) |
| Voz da série | **Piper `pt_BR-cadu-medium`**, a narração atual: continua sendo o narrador do EP01 e do EP02 |
| Alternativas | A (Kokoro `pm_alex`) e B (Kokoro `pm_santa`) foram avaliadas e **não selecionadas**; C (Google) não chegou a ser gerada |
| Episódios | EP01 e EP02 **não foram alterados**: falas, mixagem e MP4 continuam os da Fase 6 (SHA-256 dos MP4 inalterados) |
| G4 | EP01 e EP02 seguem **PENDENTES DE REVISÃO HUMANA** |

Quem gerou as amostras (o agente) **não ouve áudio**. As medidas abaixo
descrevem as amostras, mas não dizem qual voz soa natural. A escolha é do
responsável, ouvindo os arquivos.

## 1. Como ouvir

```sh
cd videos
.venv/bin/python tools/produce.py voice-samples 01            # gera (ou reaproveita do cache) e monta o relatório
# opcional: transcrição automática para sinalizar palavras trocadas
.venv/bin/python tools/produce.py voice-samples 01 --asr-python <python-com-faster-whisper>
```

Os arquivos ficam em `videos/renders/voice_comparison/`, pasta ignorada pelo Git e reproduzível pelo comando acima:

| Arquivo | Conteúdo |
| --- | --- |
| `comparacao.wav` | R, A e B em sequência, com N bipes antes da amostra N (R = 1, A = 2, B = 3) |
| `R_atual_piper_cadu.wav` | narração **atual** do EP01: as falas aprovadas, com as pausas reais do vídeo |
| `A_kokoro_pm_alex.wav`, `B_kokoro_pm_santa.wav` | o mesmo trecho lido de uma vez, num bloco contínuo |
| `*_no_episodio.wav` | a mesma tomada cortada em falas e posta nos tempos do EP01: é como ficaria no vídeo |
| `relatorio.md` / `.json` | configuração, origem, medidas e transcrição de cada amostra |

Todas as amostras foram normalizadas para −18 LUFS, para que o volume não
favoreça nenhuma.

**Trecho:** falas 03a, 03b, 03c, 04a, 04b e 07b do EP01, sem mudar o texto.

> O RAIN-V é superescalar: tem quatro lanes. Até quatro instruções por ciclo. L0 guarda sempre a
> instrução mais antiga. Primeiro, a busca: quatro por vez. A fila guarda até oito. Sem
> dependências, quase quatro. Numa cadeia, menos de um.

O trecho tem a marca, uma explicação técnica (lanes, L0, busca, fila),
pausas de dois-pontos e vírgula e uma frase que pede mudança de entonação
("quase quatro" contra "menos de um").

## 2. Motores investigados

| Motor | Voz masculina pt-BR | Estilo por instrução | Custo para os 2 episódios¹ | Condições de uso | Situação nesta fase |
| --- | --- | --- | --- | --- | --- |
| **Kokoro-82M** (local, `kokoro-onnx`) | `pm_alex`, `pm_santa` | não | 0 (CPU, ~2,5× mais rápido que o tempo real) | pesos Apache-2.0: uso comercial livre, sem atribuição | **amostras A e B geradas** |
| **Google Cloud TTS**, Chirp 3: HD | Charon, Orus, Puck e outras (lista pt-BR ⚠ a confirmar com a API) | Chirp 3: HD não; o modelo Gemini-TTS aceita prompt | cota gratuita mensal (1 milhão de caracteres para Chirp 3: HD, ⚠ conferir a tabela vigente). A página em inglês e a em português divergem no preço depois da cota | conta Google Cloud com faturamento ativo | **candidata C**, não gerada: sem credencial |
| **ElevenLabs** (`eleven_multilingual_v2`) | vozes da biblioteca (escolha humana) | não por texto livre; ajustes de estabilidade e estilo | plano gratuito de 10 mil créditos por mês; Starter a partir de US$ 5–6 por mês | o plano gratuito **proíbe uso comercial e exige atribuição**; o uso comercial começa no Starter | adaptador pronto; não gerada |
| **OpenAI** (`gpt-4o-mini-tts`) | não há voz "brasileira": vozes multilíngues (onyx, ash…), com risco de sotaque estrangeiro | **sim** (`instructions`) | ~US$ 0,015 por minuto de áudio: centavos por episódio | API paga; os termos pedem informar que a voz é sintética | adaptador pronto; não gerada |
| **Azure AI Speech** | `pt-BR-AntonioNeural` e outras | SSML (estilos por voz) | F0: 0,5 milhão de caracteres grátis por mês; no pago, por caractere | o F0 é para avaliação; **direito de uso comercial da saída só no nível pago** | adaptador pronto; não gerada |
| Piper (atual) | `pt_BR-cadu-medium` (também faber e jeff) | não | 0 | GPL-3.0 (ferramenta); dados CC0 | referência R |

¹ Os dois episódios somam **1.659 caracteres** de narração. Uma geração
completa em blocos envia cerca do dobro (o bloco e cada fala isolada, usada
para achar os cortes): ~3,3 mil caracteres. Com três tomadas, ~10 mil.

Motores avaliados e descartados:

- **XTTS-v2** (licença CPML, não comercial) e **F5-TTS pt-BR**
  (CC-BY-NC-4.0): licença não comercial. Os dois também exigem clonar uma voz
  de referência, e não há voz masculina pt-BR com autorização para isso.
- **Chatterbox Multilingual** (MIT): também depende de uma voz de
  referência para clonar.
- **edge-tts**: recusado na Fase 5 porque os termos do serviço são
  incertos. Não foi reavaliado, para não contornar restrições de serviço.

Fontes: preços e condições conferidos em 2026-12-05 nas páginas
[ElevenLabs](https://elevenlabs.io/pricing),
[OpenAI gpt-4o-mini-tts](https://developers.openai.com/api/docs/models/gpt-4o-mini-tts),
[Google Cloud TTS — preços](https://cloud.google.com/text-to-speech/pricing),
[Google Chirp 3: HD](https://docs.cloud.google.com/text-to-speech/docs/chirp3-hd),
[Azure Speech — preços](https://azure.microsoft.com/en-us/pricing/details/speech/),
[discussão sobre o F0 do Azure](https://learn.microsoft.com/en-us/answers/questions/5805156/please-clarify-the-conflicting-information-regardi),
[Kokoro-82M VOICES.md](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md).
Confira os valores antes de contratar: eles mudam com frequência.

## 3. Amostras geradas

| Id | Motor e voz | Configuração | Duração (s) | Palavras/s | Pausas ≥ 150 ms | F0 mediana (Hz) | Variação de F0, p10–p90 (semitons) | Cabe nas janelas do EP01 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| R | Piper · `pt_BR-cadu-medium` (atual, falas isoladas) | length_scale 1,08; noise 0,5/0,333 | 19,95 (com pausas do vídeo) | 2,0 | 9 | 136 | 7,8 | sim (aprovada) |
| A | Kokoro · `pm_alex` | kokoro-v1.0, speed 0,9, bloco | 14,83 | 2,7 | 5 | 134 | 7,3 | sim, as 6 falas |
| B | Kokoro · `pm_santa` | kokoro-v1.0, speed 0,9, bloco | 15,00 | 2,67 | 3 | 148 | 9,6 | sim, as 6 falas |
| C | Google · `pt-BR-Chirp3-HD-Charon` | — | **não gerada**: sem `GOOGLE_TTS_API_KEY` e sem autorização de serviço pago | — | — | — | — | — |

- **Velocidade:** com `speed` 1,0, a Kokoro deu ~2,9 palavras/s, mais
  rápido que o ritmo didático da série. As amostras usam 0,9.
- **Pronúncia da marca:** "Rêin Fáiv" (o mesmo texto do Piper, porque a
  Kokoro usa o mesmo fonemizador eSpeak) foi transcrito como "Rain 5"
  (A) e "RAIN5" (B).
- **Outros termos:**
  - "lanes" saiu como "lens" em R e B;
  - "dependências" virou "independências" em A, a conferir na escuta;
  - L0 foi transcrito como "L0" nas três.
- **Corte em falas:** o bloco de cada voz foi cortado nas 6 falas, e a
  transcrição de cada pedaço confirmou que todos os cortes caíram entre as
  frases certas.
- **Variação de F0:** só mede a amplitude da melodia. Uma voz com mais
  variação não é necessariamente mais natural.

## 4. Pronúncia por motor

O léxico da série (`videos/audio/lexicon.toml`) tem um texto por motor, e
cada motor consulta as chaves numa ordem fixa
(`rainv.audio.lexicon.ENGINE_KEYS`):

| Motor | Chaves consultadas | RAIN-V vai ao TTS como |
| --- | --- | --- |
| piper | `piper` | "Rêin Fáiv" |
| kokoro | `kokoro`, `piper` (mesmo eSpeak NG pt-br) | "Rêin Fáiv" (`xˈein fˈaiv`) |
| openai, elevenlabs, google, azure | `<motor>`, `neural`, `piper` | "Rain Five" |

RISC-V segue o mesmo esquema ("Rísc Fáiv" no Piper e na Kokoro, "Risc
Five" na nuvem).

Os demais termos (lanes → "lêins", L0 → "Éle zero", ALU, JAL, Writeback,
buffer) usam a grafia do Piper, que é ortografia portuguesa comum. Fetch,
Decode, Issue, Execute e Writeback continuam narrados pelas traduções (a
busca, a decodificação, a emissão, a execução); a tela não muda.

**Uma pronúncia "aprovada" vale para o motor em que foi ouvida.** Ao trocar
de motor, a marca e os termos precisam de nova escuta, com `produce.py
pronunciation NN` depois de mudar `[voice]`.

## 5. Naturalidade: blocos narrativos

A narração atual sintetiza fala por fala, então a entonação recomeça em cada
frase. A infraestrutura agora aceita **blocos** (`block = "B1"` nas falas do
`audio.toml`):

1. as falas do bloco vão ao motor numa só chamada, e a prosódia continua de uma frase para a outra;
2. o áudio é cortado nas pausas entre as frases;
   - a posição esperada de cada corte vem da duração de cada fala sintetizada sozinha;
   - não dá para confiar no tamanho da pausa, porque a Kokoro pausa nos dois-pontos tanto quanto no ponto final;
3. cada pedaço vira o WAV da sua fala e entra no seu `start`, como antes.

Sincronização, regras de encaixe (`end_by`, `min_gap`), mixagem e
validação não mudam. Um corte suspeito (pedaço muito diferente da fala
isolada) faz a geração falhar, sem nenhum ajuste silencioso.

## 6. Decisão do responsável (2026-12-05)

**Escolhida: voz R**, o Piper `pt_BR-cadu-medium` já usado nos dois
episódios, com os mesmos ajustes (`length_scale` 1,08, `noise_scale` 0,5,
`noise_w` 0,333, `sentence_silence` 0,22) e as falas já gravadas.

- Nenhuma fala foi regerada e nenhum MP4 mudou. As amostras A e B não
  entraram em nenhum vídeo.
- A pronúncia oficial continua **"Rain Five"** (Piper: "Rêin Fáiv").
- Visual, logotipo, traces e trilha continuam os mesmos.
- A camada de motores (Kokoro e nuvem), o cache, os blocos e o comando
  `voice-samples` ficam como **infraestrutura experimental** para o futuro.
  Os arquivos de comparação e `audio/voice_candidates.toml` ficam como
  registro.
- A escolha da voz **não aprova o G4**: a escuta da marca, dos termos e da
  mixagem continua pendente (EP01 §L, EP02 H-2 e H-7).

O roteiro abaixo fica registrado para uma troca futura de voz, que exige
nova escolha humana.

Para trocar de voz no futuro:

1. `[voice]` do `audio.toml` de cada episódio passa para o motor escolhido.
   Exemplo:

   ```toml
   [voice]
   engine = "kokoro"
   model = "kokoro-v1.0"
   voice = "pm_santa"
   speed = 0.9
   ```

   Os blocos são definidos por cena.
2. `produce.py narration 01` e `narration 02` geram as falas e conferem o encaixe.
3. `produce.py audio 01` e `audio 02` remixam a mesma trilha e juntam ao vídeo já renderizado, sem re-renderizar a animação.
4. Rodar validação, folhas de sincronização e relatórios G4.
5. Os MP4 atuais ficam guardados como referência até a nova narração ser aprovada.

Para a candidata C, ou outra de nuvem:

```sh
export GOOGLE_TTS_API_KEY=...        # no ambiente, nunca em arquivo do projeto
.venv/bin/python tools/produce.py voice-samples 01 --candidata C --permitir-pago
```

O cache (`videos/renders/tts_cache/`, por hash de texto, voz, motor e
ajustes) evita repetir chamadas e gastar créditos.
