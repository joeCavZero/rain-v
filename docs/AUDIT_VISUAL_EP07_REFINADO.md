# Auditoria visual do EP07 refinado

**Estado: G4 — PENDENTE DE REVISÃO HUMANA.** Inspeção de código Manim,
folhas de contato e quadros extraídos dos MP4s em instantes equivalentes.
Não houve reprodução audiovisual direta nem escuta. Auditoria de origem:
[AUDIT_VISUAL_EP07.md](AUDIT_VISUAL_EP07.md).

## Evidência antes/depois

| Instante | Antes | Depois | Evidência |
| --- | --- | --- | --- |
| 1,0 s, abertura | Minimapa Fetch–Mem/WB e logo completos desde o início | Somente as gotas descendo; símbolo, nome e título são construídos depois | [Quadros](assets/audit/ep07-compare-opening.png) |
| 15,0 s, início da execução | As quatro colunas e suas linhas já aparecem prontas | Colunas, fila de oito células e conexões entram em sequência; dados ainda estão entrando | [Quadros](assets/audit/ep07-compare-pipeline.png) |
| 30,7 s, branch c5 | Máscara e × estáticos | “Previsto ≠ real”, PC redirecionado e lanes L2–L3 esmaecendo/deslocando; contador continua em 06 | [Quadros](assets/audit/ep07-compare-branch.png) |
| 73,0 s, métricas | 17, 19 e IPC surgem juntos | Só o título está presente; 17, 19, conta e ressalvas entram em momentos distintos | [Quadros](assets/audit/ep07-compare-metrics.png) |

Folhas completas: [antes](assets/audit/ep07-before-contact.png) e
[depois](assets/audit/ep07-after-contact.png). A comparação de quadros
comprova entradas e estados visuais; a existência de movimento entre eles
é confirmada pela timeline e pelas animações Manim (`intro_animations`,
`Transform`, `MoveAlongPath`, `Create`, `FadeIn`, deslocamento e opacidade).

## Alterações por cena

1. **Abertura (0–4 s):** `RainVLogo`, `SeriesTitle` e `intro_animations` dos episódios anteriores; gotas, trilhas, chip e título surgem progressivamente. O `PipelineMiniMap` saiu da abertura.
2. **Programa (4–14 s):** listagem T1 entra em três grupos escalonados; o quadro é removido antes da execução.
3. **Emissão e dependências (14–30 s):** quatro estágios, fila física de oito células e conexões são construídos; a vista persiste entre ciclos. Um token com PC real percorre Fetch→fila, Issue→Execute ou Execute→Memory/Writeback conforme as validades da amostra. Máscaras, ocupação e aposentadas se transformam junto com o relógio; forwarding só aparece quando `x_forward` e `issue.valid` confirmam o evento.
4. **Primeiro desvio (30–44 s):** c5 compara previsto/real, mostra PC 0x24 e esmaece/desloca as lanes da máscara `1100`; c6–7 preservam Execute vazio; c8 retoma o fluxo.
5. **Laço (44–62 s):** o mesmo quadro evolui em c9–13; c9 descarta máscara `1110`; c10–11 têm Execute vazio; c13 mostra o acerto sem kill.
6. **Saída e parada (62–72 s):** c14 e c17 redirecionam e descartam conforme o trace; c15–16 mostram bolhas; c18 chega à aposentadoria final antes da transição.
7. **Métricas (72–85 s):** 17 aposentadas, 19 ciclos e `17 ÷ 19 ≈ 0,89` entram separadamente; a largura máxima de quatro e o escopo T1 aparecem depois.
8. **Encerramento (85–90 s):** o logo compartilhado se constrói novamente; resumo e fecho surgem antes do fade final, dentro da música existente.

## Integridade e validação

- T1 permaneceu intacto, SHA-256 `387977e9e39532c75bb057f9ad4bdd97f722cdc9effba32c819573d7be9dcc57`: 19 ciclos, 17 aposentadorias, IPC 0,89; erros c5/c9/c14/c17, acerto c13.
- `produce.py render 07` e `validate 07`: 1920×1080, H.264/yuv420p, 30 FPS, **2700 quadros, 90,000 s**, AAC estéreo 48 kHz; oito blocos na posição planejada e decodificação completa.
- Mix: −16,3 LUFS, pico verdadeiro −2,0 dBTP, fala 18,2 dB acima da música. Narração, modelo, texto, WAVs e trilha não foram editados.
- `videos/tests/test_ep07.py`: 4 passaram; suíte de vídeo: **405 passaram**, 1 aviso externo `pydub/audioop`; `sh scripts/test_cpu.sh`: 10 passaram.
- 36/36 WAVs do EP02/EP03 continuam presentes e com SHA-256 igual aos respectivos `takes.json` (18 por episódio).
- MP4 anterior: SHA-256 `53363d0a47eef38f7cf89c2c7994943ca5802d766f226cdcd26ccdfad7369f50`; MP4 refinado: `f66d4cbcfdbfcff798ade4df9a5cd697cdadd8c826e66f52e2b1d944cc1338bd`.

## Versionamento

`.gitignore` agora inclui `*.wav` e ignora o cache Manim `/media/`,
preservando `/videos/audio/models/`, `/videos/build/`, MP4s e outras regras.
`git check-ignore -v` aponta a linha 14 para
`videos/audio/ep02/voice/01a.wav` e
`videos/audio/ep07/voice/01a.wav`. `git ls-files '*.wav'` retorna **nenhum
WAV rastreado**; portanto não há limpeza de índice para aprovar neste HEAD.
TOML, manifests e código permanecem disponíveis para versionamento. Nenhum
WAV foi apagado; não houve `git rm --cached`, commit, push ou alteração remota.

## Revisão humana pendente

Assistir ao MP4 final para julgar ritmo, legibilidade, fluidez e transições;
escutar voz, pronúncia e ducking; conferir a licença da música e aprovar
visualmente a série. A validação técnica não substitui essa decisão.
