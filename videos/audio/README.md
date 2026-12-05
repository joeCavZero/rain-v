# Áudio da série RAIN-V

Narração (TTS local), trilha original e mixagem dos episódios. O código está
em [`src/rainv/audio/`](../src/rainv/audio/); a interface é
[`tools/produce.py`](../tools/produce.py).

## Organização

```text
videos/audio/
├── README.md               este arquivo
├── lexicon.toml            LÉXICO DA SÉRIE: pronúncia oficial da marca e dos termos técnicos (texto por motor)
├── voice_candidates.toml   comparação de vozes: trecho do roteiro + até 3 candidatas (produce.py voice-samples)
├── models/                 modelos locais (Piper .onnx ~63 MB; Kokoro ~350 MB) — IGNORADO pelo Git
└── epNN/
    ├── audio.toml          FONTE: falas (texto, início, âncora, end_by), voz, léxico, trilha, mixagem
    └── voice/
        ├── <id>.wav        falas geradas e PRESERVADAS (versionadas: o Piper não é determinístico)
        └── takes.json      registro: texto falado, parâmetros, SHA-256, duração, versão do Piper e do modelo

videos/renders/audio/       (ignorado) rainv_epNN_mix.wav + rainv_epNN_mix.json (medições e parâmetros)
videos/renders/pronuncia/   (ignorado) amostras, demonstracao.wav e relatorio.md da verificação de pronúncia
videos/renders/voice_comparison/ (ignorado) amostras de voz, comparacao.wav e relatorio.md
videos/renders/tts_cache/   (ignorado) cache de síntese por hash (motor, voz, ajustes, texto) + origem em .json
videos/media/silent/        (ignorado) vídeo do Manim antes de receber o áudio
```

O documento humano de cada narração fica ao lado do roteiro:
`docs/videos/episodes/NN-*-narration.md`. A tabela dele é regenerada por
`produce.py narration NN`.

Episódios com áudio: **01** ([01-overview-narration.md](../../docs/videos/episodes/01-overview-narration.md)),
**02** ([02-fetch-narration.md](../../docs/videos/episodes/02-fetch-narration.md)) e **03**
([03-decode-issue-narration.md](../../docs/videos/episodes/03-decode-issue-narration.md)), com a
mesma voz, o mesmo léxico da série e a mesma trilha/mixagem (o teste
`test_ep02_script_same_voice_music_and_mix` garante isso).

## Comandos

```sh
cd videos
.venv/bin/python tools/produce.py narration 01                # gera só as falas novas/alteradas e confere o encaixe
.venv/bin/python tools/produce.py narration 01 --fala 05d     # regrava uma fala
.venv/bin/python tools/produce.py narration 01 --forcar       # regrava todas
.venv/bin/python tools/produce.py narration 01 --baixar-voz   # baixa o modelo do Piper se faltar
.venv/bin/python tools/produce.py narration 01 --permitir-pago  # autoriza motor de nuvem pago (credencial no ambiente)
.venv/bin/python tools/produce.py voice-samples 01            # mesmo trecho em cada voz candidata (renders/voice_comparison/)
.venv/bin/python tools/produce.py voice-samples 01 --candidata C --permitir-pago   # só uma candidata de nuvem
.venv/bin/python tools/produce.py audio 01 [--preview]        # remixa e junta ao último render, sem renderizar de novo
.venv/bin/python tools/produce.py render 01                   # vídeo + mixagem + MP4 final com áudio
.venv/bin/python tools/produce.py validate 01                 # vídeo e áudio (codec, 48 kHz, duração, loudness, pico)
.venv/bin/python tools/produce.py contact-sheet 01            # + rainv_ep01_final_sync.png e _narration.png
.venv/bin/python tools/produce.py pronunciation 01            # amostras + fonemas + relatório de pronúncia
.venv/bin/python tools/produce.py pronunciation 01 --termo RAIN-V --candidato "RAIN-V=Rêin Fáive"  # comparar grafias
```

`render` recusa começar (antes de gastar o render do Manim) se uma fala
estiver desatualizada ou não couber na sua janela.

## Motores de TTS

Fase 7: a narração passou a aceitar vários motores, com o mesmo léxico,
cache, sincronização, mixagem, validação e relatórios. Código em
[`src/rainv/audio/providers/`](../src/rainv/audio/providers/); a comparação
de vozes está em
[`docs/videos/narration-voice-comparison.md`](../../docs/videos/narration-voice-comparison.md).

| `engine` | Tipo | Credencial (variável de ambiente) | Estilo (`style`) | Situação |
| --- | --- | --- | --- | --- |
| `piper` | local | — | não | voz R da série (EP01, EP02, EP03, EP04, EP05, EP06) |
| `kokoro` | local (CPU) | — | não | amostras A e B geradas; `pip install -e ".[kokoro]"` + modelos abaixo |
| `google` | nuvem, cota/pago | `GOOGLE_TTS_API_KEY` | só com `model` Gemini-TTS | adaptador pronto, nunca chamado de verdade |
| `openai` | nuvem, pago | `OPENAI_API_KEY` | sim (`instructions`) | adaptador pronto, nunca chamado de verdade |
| `elevenlabs` | nuvem, cota/pago | `ELEVENLABS_API_KEY` | ajustes em `options` | adaptador pronto, nunca chamado de verdade |
| `azure` | nuvem, pago | `AZURE_SPEECH_KEY`, `AZURE_SPEECH_REGION` | não | adaptador pronto, nunca chamado de verdade |

Regras dos motores de nuvem:

- a credencial vem **só** do ambiente, nunca de arquivo do projeto, e as
  mensagens de erro nunca a repetem;
- nada é chamado sem autorização explícita: `--permitir-pago` ou
  `RAINV_TTS_ALLOW_PAID=1`;
- os adaptadores usam só a biblioteca padrão; nenhum SDK é dependência;
- sem credencial no ambiente nesta fase, nenhum deles foi testado contra o
  serviço real. Os testes usam um transporte simulado. Confira a primeira
  chamada real antes de gerar episódios.

`[voice]` para um motor que não é o Piper:

```toml
[voice]
engine = "kokoro"        # ou google, openai, elevenlabs, azure
model = "kokoro-v1.0"    # modelo do motor (opcional para alguns)
voice = "pm_santa"
speed = 0.9              # 1,0 = natural
style = ""               # direção de voz (só motores com suporte)
options = {}             # ajustes específicos do motor
```

Modelos da Kokoro: `kokoro-v1.0.onnx` e `voices-v1.0.bin`, da release
`model-files-v1.0` de
[thewh1teagle/kokoro-onnx](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0).
Ficam em `audio/models/` (ignorado). SHA-256 de 2026-12-05:

- `kokoro-v1.0.onnx`: `7d5df8ec…6c5`
- `voices-v1.0.bin`: `bca610b8…7d`

**Cache** ([`cache.py`](../src/rainv/audio/cache.py)):

- a chave é o SHA-256 de motor, versão, voz, modelo, idioma, velocidade,
  estilo, ajustes e texto enviado;
- um pedido igual reaproveita o áudio, sem chamada nem crédito;
- `--fala`/`--forcar` (narração) e `--nova-tomada` (amostras) ignoram o
  cache;
- cada arquivo registra a origem no `.json` do cache e em `takes.json`.

**Blocos narrativos** ([`blocks.py`](../src/rainv/audio/blocks.py)):

- falas com o mesmo `block = "B1"` são sintetizadas numa só chamada, com
  prosódia contínua;
- o áudio é cortado nas pausas: a posição de cada corte vem da duração de
  cada fala sozinha;
- cada pedaço entra no `start` da sua fala, e as regras de encaixe não
  mudam;
- um corte suspeito faz a geração falhar;
- as falas de um bloco ficam em sequência e com o mesmo `pace`.

## Voz atual (Piper)

**Voz da série, escolhida pelo responsável em 2026-12-05** (voz "R" da
[comparação da Fase 7](../../docs/videos/narration-voice-comparison.md)):
Piper `pt_BR-cadu-medium`, no EP01 e no EP02. As candidatas Kokoro (A, B)
não foram selecionadas; os outros motores da seção anterior ficam como
infraestrutura experimental.

- Motor: **Piper** (`piper-tts` 1.9.0, GPL-3.0-or-later), local e offline
  depois do download do modelo. Instalação: `pip install -e ".[audio]"` ou
  pelo `requirements.lock`.
- Voz do EP01 e do EP02: `pt_BR-cadu-medium` (pt-BR, masculina; dados CC0). A escolha
  e a comparação com o edge-tts estão em
  [01-overview-narration.md §2](../../docs/videos/episodes/01-overview-narration.md#2-voz).
- **Reprodutibilidade**: o Piper injeta ruído na inferência, então regravar
  uma fala gera outros bytes (e alguns centésimos de segundo de diferença).
  As falas aprovadas são os WAVs versionados; `takes.json` guarda o hash de
  cada uma e o do modelo. A mixagem e a trilha são determinísticas.
- Pronúncia: ver a seção seguinte.

## Pronúncia

**Convenção permanente da série: RAIN-V se pronuncia "Rain Five"** (o V é
o algarismo romano 5, como em RISC-V), em todos os episódios. A grafia na tela
é sempre RAIN-V; só o texto enviado ao TTS muda (Piper: `Rêin Fáiv`).

O léxico tem duas camadas:

- [`lexicon.toml`](lexicon.toml), da **série**: marca, ISA, estágios, siglas;
- `[lexicon]` do `audio.toml`, do **episódio**: prevalece sobre a série.

Cada termo registra:

- grafia escrita;
- pronúncia desejada;
- idioma;
- IPA de referência;
- texto por motor de TTS;
- tradução preferida (ex.: Fetch → "busca");
- padrões aceitáveis de transcrição;
- notas;
- exceções de contexto;
- status: `aprovada`, `candidata` ou `nativa`.

A troca é por termo inteiro. `lane` não casa dentro de `lanes` nem de
`planejar`, e `RAIN-V` não casa dentro de `RAIN-V2`. Formato completo em
[`lexicon.py`](../src/rainv/audio/lexicon.py).

Procedimento de verificação (`produce.py pronunciation NN`, em
[`pronunciation.py`](../src/rainv/audio/pronunciation.py)):

1. localiza os termos técnicos das falas (os do léxico e siglas,
   identificadores ou nomes com dígitos ainda sem entrada);
2. aplica o léxico;
3. gera amostras curtas: o termo, uma frase-veículo e cada fala que contém o
   termo. `--candidato` acrescenta grafias alternativas lado a lado;
4. registra o texto escrito, o texto enviado ao TTS e os fonemas;
5. monta `demonstracao.wav`: as amostras e as falas preservadas, com um bipe
   antes de cada;
6. com `--asr-python <python com faster-whisper>`, transcreve cada amostra
   em pt e en, sem prompt. O script é [`tools/asr_transcribe.py`](../tools/asr_transcribe.py).
   O faster-whisper não é dependência do projeto e nada é instalado;
7. sinaliza termos suspeitos em `relatorio.md`:
   - sem léxico;
   - vogal final epentética num termo inglês;
   - transcrição fora dos padrões;
   - tradução preferida ignorada;
   - status diferente de `aprovada`.

**Quem roda o procedimento (pessoa ou agente) não aprova pronúncia por gerar
um arquivo.** O agente não ouve áudio; fonemas e transcrição só apontam
suspeitas. Uma pronúncia passa a `aprovada` quando o responsável a ouve e
aceita.

## Trilha

| Item | Valor |
| --- | --- |
| Faixa | **RAIN-V — Estudo** (`track = "rainv-estudo"`) |
| Autor | Projeto RAIN-V: composição original, sintetizada por código ([`src/rainv/audio/music.py`](../src/rainv/audio/music.py)) |
| Origem | gerada localmente; nenhuma amostra, faixa ou trecho de terceiros |
| Estilo | Dó maior, 96 BPM, I–V–vi–IV; pad, arpejo dedilhado, baixo suave, chimbal discreto, sino na abertura e no encerramento; reverb sintético |
| Licença | **⚠ pendente**: o repositório ainda não tem LICENSE (proposta abaixo) |
| Atribuição | não exigida (obra do próprio projeto) |

Mesmos parâmetros → mesmos bytes (semente fixa). Para usar uma faixa de
terceiros, troque `[music]` por `file = "audio/music/<arquivo>.wav"` e
preencha `title`, `author`, `source`, `license`, `url` e `attribution`. A
validação recusa uma faixa externa sem esses campos. Use só faixas com
licença verificável que permita o uso e a distribuição do vídeo.

### Licença da trilha (proposta)

**Situação.** A faixa é obra original do projeto, gerada por código sem
material de terceiros. O repositório não tem arquivo LICENSE, e a licença do
código **não** vale automaticamente para a faixa. Até o responsável decidir,
a licença fica **⚠ pendente**, e o vídeo não deve ser publicado com uma
licença presumida. Nenhuma licença foi adotada nem alterada.

**Proposta** (decisão do responsável):

| Obra | Licença sugerida | Motivo |
| --- | --- | --- |
| Código de `videos/` (incluindo `music.py`) | a mesma do restante do código, quando o LICENSE for criado (ex.: MIT ou Apache-2.0) | um só regime para o código |
| Trilha "RAIN-V — Estudo" (o áudio gerado), vídeos, narração gravada e imagens | **CC BY 4.0**, atribuição "Projeto RAIN-V" | licença usual para material didático: permite reuso e redistribuição com crédito |
| Alternativa para a trilha | CC0 1.0 | sem exigência de crédito, se o projeto preferir |

**Insumos de terceiros** (não mudam com a escolha):

- voz `pt_BR-cadu-medium`: dados CC0;
- Kokoro-82M (se escolhida): pesos Apache-2.0; `kokoro-onnx` MIT; fonemização GPL-3.0 (ferramenta);
- motor Piper: GPL-3.0-or-later, mas é ferramenta, não está embutido no vídeo;
- fontes Inter e JetBrains Mono: OFL 1.1.

**Para adotar:**

1. criar o LICENSE do código;
2. criar uma nota de licença para as mídias (ex.: `docs/videos/LICENSE-media.md`);
3. trocar `license` em `music.py` (`INFO`) e nesta tabela.

## Mixagem

Parâmetros em `[mix]` do `audio.toml`; medições EBU R128 com o filtro
`ebur128` do FFmpeg; detalhes em [`mixing.py`](../src/rainv/audio/mixing.py).

1. Fala normalizada para −16 LUFS (medida só sobre as falas).
2. Trilha normalizada para o mesmo alvo e depois atenuada: −6 dB na abertura e
   no encerramento, −11 dB nos respiros, −19 dB sob a fala (−14 dB sob as falas
   da abertura e do encerramento). Rampas de 0,3 s antes e de 0,7 s depois da
   fala; pausas menores que 1,5 s não levantam a trilha. Fade-in de 1 s e
   fade-out de 2 s, terminando exatamente em 90 s.
3. Soma, ganho para −16 LUFS integrado e limitador com antecipação 0,5 dB
   abaixo do teto de −1,5 dBTP (pico verdadeiro estimado com sobreamostragem 4×).
4. MP4: vídeo copiado sem recodificar e áudio AAC 192 kb/s, 48 kHz, estéreo.

Para adicionar áudio a outro episódio: crie `audio/epNN/audio.toml` (copie o
do EP01), ponha `audio = "videos/audio/epNN/audio.toml"` no
[`episodes.toml`](../episodes.toml), crie o documento de narração com os
marcadores `<!-- narration-table:start -->` / `<!-- narration-table:end -->`
e rode `produce.py narration NN`.
