# G4 — EP07: Programa Completo

**Estado: G4 — PENDENTE DE REVISÃO HUMANA.**

O G3 técnico foi aprovado em [AUDIT_G3_EP07.md](AUDIT_G3_EP07.md) antes da
implementação. O vídeo cobre T1, ciclos 0–18, nas oito cenas do roteiro:
abertura, programa, largura/RAW, primeiro desvio, aprendizado do laço,
saída/parada, IPC e encerramento. Os quatro estágios aparecem simultaneamente;
a fila de oito entradas fica entre Fetch e Decode/Issue.

## Evidência técnica

- Trace: `videos/data/t1_full_program.json`, extraído de simulação nova
  com Icarus, `--check-tb --frontend --decode --execute --forward --memory`.
- Mispredicts: ciclos 5, 9, 14 e 17; acerto do laço: 13.
- Execute vazio: 6–7, 10–11, 15–16.
- Aposentadas ao fim: 17; ciclos: 19; IPC = 17 ÷ 19 ≈ 0,89.
- Instruções anuladas ficam riscadas e não são somadas. Aposentadoria segue
  `retire.valid`, não `wb.write_enable`.
- Fonte de narração: `videos/audio/ep07/audio.toml`; voz R e trilha
  RAIN-V — Estudo, com léxico compartilhado. A licença da música segue
  pendente de decisão humana.

## Validação de produção

O render final passou por `produce.py render`, `audio`, `validate`,
`contact-sheet` e `report`, sem `render-all`. O relatório automático é
`videos/renders/final/rainv_ep07_final_report.md` (G4 pendente).

| Propriedade | Resultado |
| --- | --- |
| MP4 | `videos/renders/final/rainv_ep07_final.mp4` |
| Vídeo | 1920×1080, 30 FPS, 2700 quadros, 90,000 s, H.264/yuv420p |
| Áudio | AAC estéreo, 48 kHz, 90 s |
| SHA-256 do MP4 refinado | `f66d4cbcfdbfcff798ade4df9a5cd697cdadd8c826e66f52e2b1d944cc1338bd` |
| SHA-256 do trace | `387977e9e39532c75bb057f9ad4bdd97f722cdc9effba32c819573d7be9dcc57` |
| Mix | −16,3 LUFS; pico verdadeiro −2,0 dBTP; fala 18,2 dB acima da trilha |
| Voz | 16 falas, 60,8 s; Piper `pt_BR-cadu-medium`, parâmetros oficiais; léxico RAIN-V → “Rêin Fáiv” |
| Trilha | RAIN-V — Estudo, ducking, fade-in de 1 s, fade-out de 2 s; licença pendente |

A folha de contato está em `videos/renders/final/rainv_ep07_final_contact.png`.
As folhas de sincronização estão em `rainv_ep07_final_sync.png` e
`rainv_ep07_final_narration.png` na mesma pasta. A inspeção de um quadro
integral de c5 confirmou as quatro colunas, as lanes de cima para baixo,
`issue 0011`, `kill 1100` e o contador 06, sem sobreposição. O quadro c3
mostra explicitamente os operandos encaminhados (`x5=3`, `x3=3`) extraídos
de `x_forward`, junto das quatro aposentadorias. Os limites de
fala foram aprovados pela verificação automática; a escuta permanece humana.

## Testes

- `videos/tests/test_ep07.py`: quatro testes específicos, incluindo
  comparação integral dos 19 ciclos contra uma simulação nova e o testbench.
- `sh scripts/test_cpu.sh`: 10 testes de hardware passaram, incluindo a
  CPU completa e sete programas.
- Os dois testes que falhavam por falta dos WAVs do EP02/EP03 agora passam.
- Suíte geral `videos/.venv/bin/python -m pytest -q videos/tests`:
  **405 passaram**, 1 aviso de depreciação externo (`pydub/audioop`).

## WAVs anteriores e índice Git

Os 18 WAVs do EP02 e os 18 do EP03 estavam ausentes. O commit `4865149`
contém exatamente esses 36 nomes. Cada blob foi conferido contra o SHA-256
de `takes.json` antes da escrita e depois da restauração; 36/36 iguais.
Nenhum arquivo existente foi substituído. Na Fase 13, por decisão do
responsável, `*.wav` foi recolocado em `.gitignore`, preservando
`/videos/build/`. `git check-ignore` confirma a regra; `git ls-files
'*.wav'` retorna zero arquivos rastreados. Os WAVs permanecem locais.

## Refatoração visual da Fase 13

[AUDIT_VISUAL_EP07.md](AUDIT_VISUAL_EP07.md) registra o diagnóstico antes
da alteração, e [AUDIT_VISUAL_EP07_REFINADO.md](AUDIT_VISUAL_EP07_REFINADO.md)
compara o MP4 anterior (SHA-256
`53363d0a47eef38f7cf89c2c7994943ca5802d766f226cdcd26ccdfad7369f50`)
com o render refinado. A abertura usa a construção animada do logotipo da
série, sem minimapa prematuro; o pipeline entra em etapas e mantém uma
vista persistente ao avançar os 19 ciclos. Tokens com PCs do trace percorrem
o fluxo, e os descartes por branch esmaecem as lanes anuladas. A narração,
os WAVs e a música originais foram preservados. O render final passou por
`render`, `validate`, `contact-sheet` e `report` novamente, sem tocar nos
MP4s dos episódios 01–06.

## Pendências humanas

Revisar visualmente todas as cenas e a legibilidade das quatro lanes;
escutar as falas (especialmente “Rain Five”), ducking e conclusão musical;
conferir que cada evento destacado coincide com o relógio; decidir créditos
e licença da trilha. G4 permanece pendente até essa revisão.
