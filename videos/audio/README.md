# Áudio da série RAIN-V

Narração (TTS local), trilha original e mixagem dos episódios. O código está
em [`src/rainv/audio/`](../src/rainv/audio/); a interface é
[`tools/produce.py`](../tools/produce.py).

## Organização

```text
videos/audio/
├── README.md               este arquivo
├── models/                 modelos de voz do Piper (.onnx, ~63 MB) — IGNORADO pelo Git
└── epNN/
    ├── audio.toml          FONTE: falas (texto, início, âncora, end_by), voz, léxico, trilha, mixagem
    └── voice/
        ├── <id>.wav        falas geradas e PRESERVADAS (versionadas: o Piper não é determinístico)
        └── takes.json      registro: texto falado, parâmetros, SHA-256, duração, versão do Piper e do modelo

videos/renders/audio/       (ignorado) rainv_epNN_mix.wav + rainv_epNN_mix.json (medições e parâmetros)
videos/media/silent/        (ignorado) vídeo do Manim antes de receber o áudio
```

O documento humano de cada narração fica ao lado do roteiro:
`docs/videos/episodes/NN-*-narration.md`. A tabela dele é regenerada por
`produce.py narration NN`.

## Comandos

```sh
cd videos
.venv/bin/python tools/produce.py narration 01                # gera só as falas novas/alteradas e confere o encaixe
.venv/bin/python tools/produce.py narration 01 --fala 05d     # regrava uma fala
.venv/bin/python tools/produce.py narration 01 --forcar       # regrava todas
.venv/bin/python tools/produce.py narration 01 --baixar-voz   # baixa o modelo se faltar (único download possível)
.venv/bin/python tools/produce.py audio 01 [--preview]        # remixa e junta ao último render, sem renderizar de novo
.venv/bin/python tools/produce.py render 01                   # vídeo + mixagem + MP4 final com áudio
.venv/bin/python tools/produce.py validate 01                 # vídeo e áudio (codec, 48 kHz, duração, loudness, pico)
.venv/bin/python tools/produce.py contact-sheet 01            # + rainv_ep01_final_sync.png e _narration.png
```

`render` recusa começar (antes de gastar o render do Manim) se uma fala
estiver desatualizada ou não couber na sua janela.

## Voz (TTS)

- Motor: **Piper** (`piper-tts` 1.9.0, GPL-3.0-or-later), local e offline
  depois do download do modelo. Instalação: `pip install -e ".[audio]"` ou
  pelo `requirements.lock`.
- Voz do EP01: `pt_BR-cadu-medium` (pt-BR, masculina; dados CC0). A escolha
  e a comparação com o edge-tts estão em
  [01-overview-narration.md §2](../../docs/videos/episodes/01-overview-narration.md#2-voz).
- **Reprodutibilidade**: o Piper injeta ruído na inferência, então regravar
  uma fala gera outros bytes (e alguns centésimos de segundo de diferença).
  As falas aprovadas são os WAVs versionados; `takes.json` guarda o hash de
  cada uma e o do modelo. A mixagem e a trilha são determinísticas.
- Pronúncia: o `[lexicon]` do `audio.toml` troca a grafia do texto pela
  enviada ao TTS (ex.: `RAIN-V` → `Rêin vê`). Para conferir os fonemas:
  `rainv.audio.tts.phonemes(modelo, texto)`.

## Trilha

| Item | Valor |
| --- | --- |
| Faixa | **RAIN-V — Estudo** (`track = "rainv-estudo"`) |
| Autor | Projeto RAIN-V: composição original, sintetizada por código ([`src/rainv/audio/music.py`](../src/rainv/audio/music.py)) |
| Origem | gerada localmente; nenhuma amostra, faixa ou trecho de terceiros |
| Estilo | Dó maior, 96 BPM, I–V–vi–IV; pad, arpejo dedilhado, baixo suave, chimbal discreto, sino na abertura e no encerramento; reverb sintético |
| Licença | **⚠ pendente**: o repositório ainda não tem LICENSE; a faixa segue a licença que o projeto adotar |
| Atribuição | não exigida (obra do próprio projeto) |

Mesmos parâmetros → mesmos bytes (semente fixa). Para usar uma faixa de
terceiros, troque `[music]` por `file = "audio/music/<arquivo>.wav"` e
preencha `title`, `author`, `source`, `license`, `url` e `attribution`. A
validação recusa uma faixa externa sem esses campos. Use só faixas com
licença verificável que permita o uso e a distribuição do vídeo.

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
