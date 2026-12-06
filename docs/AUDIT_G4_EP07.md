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
| SHA-256 do MP4 (refinamento visual de 2026-12-05) | `88d51a292de4a40ca52d32a498f5a801919ad7de0a04d18712d3c82ea7fc2fe1` (antes: `f66d4cbc…38bd`) |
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

## Refinamento visual (2026-12-05, segunda passagem)

O render da Fase 13 ainda tinha defeitos visuais:

- tokens soltos sobre o rótulo "FILA 8";
- "PREVISTO ≠ REAL" e "PC → 0x…" deixando rastros;
- lanes anuladas deslocadas para fora da linha;
- textos de lane centralizados e desalinhados;
- sem setas Fetch → Fila → Decode/Issue;
- legendas fora da faixa R-CAP;
- tela de métricas vazia;
- mini-mapa e relógio da série ausentes.

A cena foi refeita sobre os componentes dos EP01–06. Os tempos das cenas e a narração (WAVs, trilha e mixagem) não mudaram.

- **Vista:** `PipelineView` do EP01 (Fetch → Fila → Decode/Issue → Execute → Mem/WB) e mini-mapa, relógio "ciclo N" e selo "programa T1" na faixa superior.
- **Tokens:** cada instrução em voo é um `InstrToken` com identidade estável (`TracePlayer`, conferido contra o traço a cada ciclo), que anda de estágio em estágio a cada tique.
  - A fila mostra suas entradas, com o contorno da janela.
  - Em Decode/Issue, as que esperam ficam esmaecidas e aparece "emite k".
- **Desvios:** o desvio recebe contorno. As mais jovens de Execute (`kill_mask`) e as emitidas no mesmo ciclo ficam riscadas no lugar, sem deslocamento.
  - Um cartão mostra previsto, real e novo PC, todos lidos do traço.
  - No ciclo 10, o cartão "o preditor aprendeu" mostra o contador (01 → 10) e o BTB 0x30 → 0x2C.
  - No ciclo 13, aparece o cartão de acerto.
  - "bolha" marca Execute vazio nos ciclos de recuperação.
- **Forwarding:** setas tracejadas do produtor (Execute ou Mem/WB) para a consumidora nos ciclos 2–4.
- **Aposentadoria:** tira "aposentadas por ciclo" e total acumulado. Na cena 7 a tira cresce para o placar, com a linha da largura 4, 17 aposentadas, 19 ciclos, IPC ≈ 0,89 e `central_processing_unit.v:323-324`.
- **Textos:**
  - Legendas na faixa R-CAP, com os textos exatos do roteiro.
  - O roteiro foi ajustado em dois pontos: a ordem das legendas da cena 3, para acompanhar a narração, e "a parada do teste aposenta" no lugar de "o halt aposenta".
  - O rodapé T4 (3,73) foi removido, conforme o G3.
- **Programa (cena 2):** duas colunas com faixas por trecho: independentes, cadeia RAW, desvio, caminho errado, preparação, laço · 3 voltas e parada do teste.
- **Encerramento:** o logotipo é reconstruído, o mini-mapa vai ao centro e entram o resumo e "Fim da série RAIN-V".

**Verificações:**

- `produce.py render 07` e `validate 07`: OK. São 2700 quadros (90,000 s), 1920×1080 H.264 e AAC 48 kHz estéreo; as 8 cenas terminam no tempo planejado.
- Suíte de vídeo: **410 passed**. `test_ep07.py` ganhou 5 testes, entre eles:
  - legendas literais do roteiro;
  - limites de leitura;
  - `TracePlayer` × traço;
  - números das legendas;
  - geometria.
- `scripts/test_cpu.sh`: 10 passaram.
- WAVs de voz (EP01–07): md5 iguais antes e depois.
- MP4 do EP01–06: SHA-256 inalterados.

Arquivos: `videos/src/rainv/scenes/ep07_full_program.py`, `videos/src/rainv/components/full_program.py`, `videos/src/rainv/components/instruction.py` (só o modo de token `pipe`, novo), `videos/tests/test_ep07.py` e o roteiro.

## Pendências humanas

Revisar visualmente todas as cenas e a legibilidade das quatro lanes;
escutar as falas (especialmente “Rain Five”), ducking e conclusão musical;
conferir que cada evento destacado coincide com o relógio; decidir créditos
e licença da trilha. G4 permanece pendente até essa revisão.
