# `videos/` — infraestrutura Python/Manim da série RAIN-V

Código que produz os sete vídeos de 90 s descritos em
[`docs/videos/`](../docs/videos/README.md). **Estado (2026-12-04):** o
**EP01 está implementado e renderizado** (1920×1080, 30 fps, 90,000 s,
2700 quadros) com **narração pt-BR, trilha original e logotipo corrigido**
(refinamento audiovisual de 2026-12-04) e aguarda a revisão humana —
**G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP01.md](../docs/AUDIT_G4_EP01.md)); a pronúncia
da marca foi corrigida para **"Rain Five"** e aguarda escuta. O **EP02 (Fetch)**
também está implementado e renderizado (G3 aprovado, mesma voz e trilha) —
**G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP02.md](../docs/AUDIT_G4_EP02.md)). O **EP03
(Decode/Issue)** foi implementado e renderizado em 2026-12-05 (G3 aprovado, voz R, mesma trilha) —
**G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP03.md](../docs/AUDIT_G4_EP03.md)). O **EP04
(Execute)** foi implementado e renderizado em 2026-12-05 (G3 aprovado, voz R, mesma trilha) —
**G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP04.md](../docs/AUDIT_G4_EP04.md)). O **EP05
(Hazards e Forwarding)** foi implementado e renderizado em 2026-12-05 (G3 aprovado, voz R, mesma trilha,
traços T1 e T2 `hazards`) — **G4 PENDENTE DE REVISÃO HUMANA** ([AUDIT_G4_EP05.md](../docs/AUDIT_G4_EP05.md)). O **EP06
(Memory e Writeback)** foi implementado e renderizado em 2026-12-05 (G3 aprovado, voz R, mesma trilha,
traços `t1_memory_writeback.json` e `t2_memory_writeback.json`) — **G4 PENDENTE DE REVISÃO HUMANA**
([AUDIT_G4_EP06.md](../docs/AUDIT_G4_EP06.md)). O episódio 07 está só **planejado** no manifesto (sem G3, sem código, sem vídeo).

A especificação é a documentação; este código a segue:

| Pergunta | Onde está a resposta |
| --- | --- |
| O que cada episódio mostra, com que texto e em que tempo | `docs/videos/episodes/NN-*.md` (roteiro/storyboard) |
| Como cada episódio é desenhado (regiões, tipografia, sequência) | [`01-overview-visual.md`](../docs/videos/episodes/01-overview-visual.md), [`02-fetch-visual.md`](../docs/videos/episodes/02-fetch-visual.md), [`03-decode-issue-visual.md`](../docs/videos/episodes/03-decode-issue-visual.md), …, [`06-memory-writeback-visual.md`](../docs/videos/episodes/06-memory-writeback-visual.md) |
| Cores, fontes, tamanhos, movimento | [`docs/videos/visual-style.md`](../docs/videos/visual-style.md) → `src/rainv/theme.py` |
| Componentes, nomes, render, verificação | [`docs/videos/production-guide.md`](../docs/videos/production-guide.md) |
| Valores da CPU | traços em `data/` e [`docs/videos/reference-traces.md`](../docs/videos/reference-traces.md) |
| Narração, pronúncia, trilha e mixagem | [`audio/README.md`](audio/README.md) (léxico da série: **RAIN-V = "Rain Five"**), [`01-overview-narration.md`](../docs/videos/episodes/01-overview-narration.md), [`02-fetch-narration.md`](../docs/videos/episodes/02-fetch-narration.md), [`03-decode-issue-narration.md`](../docs/videos/episodes/03-decode-issue-narration.md) |
| Portões de revisão | [`docs/agents/README.md`](../docs/agents/README.md), [`AUDIT_G3_EP01.md`](../docs/AUDIT_G3_EP01.md), [`AUDIT_G3_EP02.md`](../docs/AUDIT_G3_EP02.md), [`AUDIT_G4_EP02.md`](../docs/AUDIT_G4_EP02.md), [`AUDIT_G3_EP03.md`](../docs/AUDIT_G3_EP03.md), [`AUDIT_G4_EP03.md`](../docs/AUDIT_G4_EP03.md), [`AUDIT_G3_EP04.md`](../docs/AUDIT_G3_EP04.md), [`AUDIT_G4_EP04.md`](../docs/AUDIT_G4_EP04.md), [`AUDIT_G3_EP05.md`](../docs/AUDIT_G3_EP05.md), [`AUDIT_G4_EP05.md`](../docs/AUDIT_G4_EP05.md), [`AUDIT_G3_EP06.md`](../docs/AUDIT_G3_EP06.md), [`AUDIT_G4_EP06.md`](../docs/AUDIT_G4_EP06.md) |

Mudança de conteúdo começa sempre pelo `.md` (com revisão), nunca pelo código.

## Estrutura

```text
videos/
├── README.md            este arquivo
├── episodes.toml        MANIFESTO da série: 7 episódios, status, G3, G4, módulo/classe, áudio
├── audio/               narração, trilha e mixagem (ver audio/README.md)
│   ├── models/          modelos de voz locais: Piper, Kokoro (ignorado pelo Git)
│   ├── lexicon.toml     léxico de pronúncia da SÉRIE (RAIN-V = "Rain Five"), texto por motor de TTS
│   ├── voice_candidates.toml  comparação de vozes (trecho + até 3 candidatas)
│   ├── ep01/            audio.toml (fonte) + voice/*.wav e takes.json (falas preservadas)
│   ├── ep02/            idem para o EP02
│   ├── ep03/            idem para o EP03
│   └── ep04/            idem para o EP04
├── pyproject.toml       pacote rainv-videos; manim==0.22.1, pytest==9.2.0 (dev), piper-tts==1.9.0 (audio),
│                        kokoro-onnx==0.4.9 (kokoro)
├── requirements.lock    versões exatas instaladas (pip freeze)
├── manim.cfg            1920×1080, 16:9, 30 fps, fundo #0B1020, media_dir=./media
├── src/rainv/
│   ├── theme.py         paleta, estágios, tipografia, escalas, tempos (de visual-style.md)
│   ├── layout.py        regiões e geometria comuns (visual-style §5, 01-overview-visual §0)
│   ├── fonts.py         resolução Inter / JetBrains Mono (+ fallback declarado)
│   ├── trace.py         formato rainv-trace v1: validate(), Trace, MISSING, mask_str(), rom()
│   ├── components/      componentes reutilizáveis (ver production-guide §3)
│   │   ├── pipeline.py  LaneStack, Block, StageBlock, InstructionQueue, DataFlowArrow,
│   │   │                PipelineView, PipelineMiniMap
│   │   ├── instruction.py InstrToken (modos neutro/lane/célula/completo/fantasma), ValueTag
│   │   ├── clock.py     ClockIndicator (tick / jump_to), CycleCounter, IllustrativeSeal
│   │   ├── registers.py RegisterFile, BitMask
│   │   ├── verilog.py   VerilogPanel (lê src/*.v em tempo de render, com âncora)
│   │   ├── caption.py   CaptionBand (R-CAP, ≤ 2 linhas, ≤ 12 palavras)
│   │   ├── icons.py     ✓, ✗, cadeado, forma de onda
│   │   ├── anim.py      CrossFade, Shake
│   │   └── brand.py     logotipo vetorial; gotas = um caminho Bézier contínuo (proposta pendente no G4)
│   ├── audio/           narration.py (audio.toml, falas, encaixe), providers/ (motores de TTS: piper,
│   │                    kokoro, google, openai, elevenlabs, azure), cache.py (cache por hash),
│   │                    blocks.py (blocos narrativos), voice_samples.py (comparação), tts.py (Piper), music.py (trilha
│   │                    original), mixing.py (EBU R128, ducking, limitador, mux), sync.py (evidências)
│   ├── scenes/
│   │   └── ep01_overview.py  Ep01Overview — as 8 cenas do EP01
│   ├── utils/
│   │   ├── timing.py    Timeline: quadros exatos, tempo absoluto, registro por cena
│   │   ├── traces.py    TracePlayer: quem está em cada estágio/slot em cada ciclo
│   │   ├── rv32.py      decodificador RV32I(+M) da ROM gravada no traço
│   │   ├── storyboard.py cenas e textos lidos do roteiro .md
│   │   └── text.py      styled()/lines()/glyph_slice() com as regras de contraste
│   └── production/      manifesto, ffprobe/ffmpeg, tempos, folha de contato, relatório
├── tools/
│   ├── produce.py       CLI de produção (list/status/doctor/preview/render/validate/…)
│   ├── check_durations.py  planejado × efetivo × Manim × MP4
│   ├── contact_sheet.py    folha de contato nos instantes da especificação
│   ├── production_report.py relatório JSON + Markdown (nunca aprova G4)
│   ├── logo_sheet.py    imagens de inspeção do logotipo (grande, no vídeo, pequeno, gotas)
│   ├── trace_tb.v       testbench de TRAÇO (não é teste do RTL; não vai para tests/)
│   ├── extract_trace.py simula src/*.v com Icarus e gera data/t*.json
│   └── extract_benchmark.py roda tests/cpu_program_tb.v e gera data/t4_benchmark.json
├── data/
│   ├── README.md        regras e especificação dos formatos
│   ├── t1_canonical.json   T1, ciclos 0–18 + ROM, RTL 2d61cd6 (gerado, conferido)
│   └── t4_benchmark.json   IPC de independent/raw_chain, RTL 2d61cd6 (gerado)
├── tests/               testes (componentes, cena, tempos, CLI, scripts, MP4, links)
├── media/               saída do Manim + media/timing/*.json (ignorada pelo Git)
└── renders/             previews/, final/, audio/, logo/: .mp4, mixagem, tempos, folhas, relatório (ignorados)
```

## Dependências

| Item | Versão verificada | Observação |
| --- | --- | --- |
| Ubuntu | 24.04.4 LTS | |
| CPython | 3.12.3 | `requires-python = ">=3.12,<3.13"` |
| Manim Community | **0.22.1** (exata) | não confundir com ManimGL/`manimlib` |
| ManimPango / Pango | 0.7.1 / 1.52.1 | texto (`Text`, `MarkupText`) |
| pycairo / cairo | 1.29.2 / 1.18.0 | |
| PyAV | 19.0.2 | codificação (H.264) |
| FFmpeg / ffprobe | 6.1.1 (`/usr/bin`) | verificação de duração; loudness (`ebur128`); AAC |
| piper-tts / onnxruntime | 1.9.0 / 1.32.0 | narração (extra `audio`); voz `pt_BR-cadu-medium` (dados CC0) |
| kokoro-onnx | 0.4.9 | candidata local de voz (extra `kokoro`; pesos Kokoro-82M Apache-2.0) — Fase 7: avaliada, não selecionada (a série segue com o Piper); experimental |
| SciPy | 1.18.1 | trilha e mixagem (já vem com o Manim) |
| Icarus Verilog | 12.0 | só para `tools/extract_trace.py` |
| LaTeX | não necessário | usar `Text`/`MarkupText`/`Code`, nunca `Tex`/`MathTex` |

Pacotes de sistema (Ubuntu/Debian) usados para compilar `pycairo` e
`ManimPango`: `python3-venv python3-dev pkg-config libcairo2-dev libpango1.0-dev ffmpeg`.

### Fontes

| Papel | Fonte oficial | Situação nesta máquina | Fallback documentado |
| --- | --- | --- | --- |
| Texto | **Inter** (OFL) | instalada (`fonts-inter` 4.0, sistema) | sans-serif do sistema |
| Código, valores, PCs | **JetBrains Mono** (OFL 1.1) | **instalada** 2.304 em `~/.local/share/fonts/jetbrains-mono/` | DejaVu Sans Mono (só prévias) |

- JetBrains Mono foi instalada **no usuário, sem sudo**: `.ttf` do pacote
  Ubuntu `fonts-jetbrains-mono` 2.304 (`apt download` + `dpkg-deb -x`)
  copiados para `~/.local/share/fonts/jetbrains-mono/` + `fc-cache -f`.
  A licença embutida nos `.ttf` é a **SIL OFL 1.1** (o arquivo
  `copyright` do pacote Debian ainda cita Apache-2, a licença das versões
  1.x — divergência só de metadados do pacote). Alternativa equivalente:
  `sudo apt install fonts-jetbrains-mono`.
- Arquivos de fonte **não** são versionados neste repositório.
- `python -m rainv.fonts` mostra qual família será usada e se é fallback.
  `produce.py doctor` falha se alguma fonte oficial faltar, e
  `produce.py render` **recusa** o render final com fonte substituta.

## Instalação

```sh
cd videos
python3 -m venv .venv                      # ambiente local, nada global
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.lock # versões exatas verificadas
.venv/bin/pip install -e . --no-deps       # pacote rainv (editável)
.venv/bin/python -c "import manim, rainv; print(manim.__version__)"   # 0.22.1
```

Alternativa sem o lock: `.venv/bin/pip install -e ".[dev,audio]"`. O modelo
de voz (~63 MB) só é necessário para **regravar** falas:
`produce.py narration 01 --baixar-voz` (download explícito, para `audio/models/`).

## Testes

```sh
cd videos
.venv/bin/python -m pytest          # 129 testes, ~10 s; não renderiza o episódio
```

Cobrem: tema = `visual-style.md`, conversões, fontes oficiais, Manim
0.22.1 Community, FFmpeg, `manim.cfg`, `.gitignore`; formato de traço e
dados (T1 contra o testbench da CPU e contra `reference-traces.md`; T4);
`TracePlayer`, decodificador RV32 e leitura dos roteiros (os 7 somam 90 s
sem lacunas); `Timeline` (contagem de quadros, atraso, cena longa/curta);
componentes (geometria, estados, Fila ≠ estágio, ≤ 12 palavras, nenhuma
cor fora do tema); EP01 (textos idênticos ao roteiro, IPC = dado T4, um
método por cena, nenhum literal técnico); manifesto, CLI (inclusive de
outro diretório e com episódio não implementado), `check_durations`,
folha de contato e relatório com MP4s sintéticos do FFmpeg; os MP4s do
EP01 já renderizados (pulados se ausentes); links relativos dos `.md`.

## Produção

Tudo por `tools/produce.py` (de qualquer diretório; use o Python da `.venv`):

```sh
P=videos/.venv/bin/python; T=videos/tools
$P $T/produce.py list                  # episódios, status, G3, G4
$P $T/produce.py status 01             # arquivos gerados e estado
$P $T/produce.py doctor                # ambiente (não instala nada); ≠0 se bloqueado
$P $T/produce.py narration 01          # falas da narração (só as alteradas) + encaixe nas janelas
$P $T/produce.py pronunciation 01 [--asr-python PY]  # amostras, fonemas, transcrição e suspeitas (não aprova)
$P $T/produce.py voice-samples 01 [--asr-python PY]  # mesmo trecho em cada voz candidata (não escolhe)
$P $T/produce.py narration 01 --permitir-pago        # só se [voice] usar motor de nuvem pago (chave no ambiente)
$P $T/produce.py audio 01 [--preview]  # remixa narração + trilha e junta ao último render
$P $T/produce.py preview 01            # 854×480 @ 30 fps → renders/previews/rainv_ep01_preview.mp4
$P $T/produce.py render 01             # 1920×1080 @ 30 fps → renders/final/rainv_ep01_final.mp4
$P $T/produce.py validate 01 [--preview]
$P $T/produce.py contact-sheet 01 [--preview]
$P $T/produce.py report 01 [--preview] # *_report.md/.json — sempre "G4 PENDENTE DE REVISÃO"
$P $T/produce.py render-all            # só implementados com G3 aprovado; lista os ignorados
```

- `preview`/`render` chamam o Manim com `--disable_caching` (o cache do
  Manim pula animações e quebraria a contagem de tempo), movem o MP4 para
  `renders/` e validam em seguida. Código de saída ≠ 0 em qualquer falha.
- Validação: resolução, 30/1 fps, 2700 quadros decodificados, 90 s,
  decodificação completa sem erro, e cada cena dentro do intervalo do
  roteiro (planejado × quadros contados × tempo do Manim × MP4).
- Com `audio` no manifesto, o vídeo mudo do Manim fica em `media/silent/`,
  a mixagem em `renders/audio/` e o MP4 final recebe AAC 48 kHz estéreo;
  a validação confere também a faixa de áudio (codec, taxa, canais,
  duração, loudness −16 ± 1 LUFS, pico verdadeiro ≤ −1,5 dBTP).
- Os mesmos comandos valem para `02`. Render de 03–07 é recusado com o
  motivo ("não implementado"); `render-all` renderiza 01 e 02 e lista 03–07
  como ignorados.
- Não use `manim render -qh` direto: o preset força 60 fps.

Scripts avulsos (mesmas funções): `tools/check_durations.py 01 [--preview|--plan-only|--json]`,
`tools/contact_sheet.py 01 [--preview|--list]`, `tools/production_report.py 01 [--preview]`,
`tools/logo_sheet.py [--antes PNG]` (inspeção do logotipo em `renders/logo/`).

## Episódios

Um arquivo por episódio em `src/rainv/scenes/epNN_<slug>.py`, classe
`EpNN<Slug>`, um método `scene_NN_<nome>()` por cena do roteiro (com o
comentário `# Roteiro:`), textos em `CAPTIONS` copiados literalmente do
roteiro, tempos absolutos via `Timeline`, valores via `TracePlayer`/JSON.
Para incluir um episódio: aprovar o G3, implementar a classe, registrá-la
em `episodes.toml` (`status = "implementado"`, `g3 = "aprovado"`,
`module`, `scene_class`) e rodar `produce.py preview NN` / `render NN`
([production-guide.md §10](../docs/videos/production-guide.md#10-ordem-de-implementação-recomendada)).

## Dados de simulação

Regras completas em [`data/README.md`](data/README.md). Em resumo: só
arquivos gerados por `tools/extract_trace.py` / `tools/extract_benchmark.py`,
com proveniência (commit do RTL, simulador, amostragem), validados e
conferidos com uma fonte independente. Nunca editar à mão nem completar
valores. Componentes não contêm valores técnicos literais; episódios leem
o JSON.
