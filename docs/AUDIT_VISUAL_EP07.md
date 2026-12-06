# Auditoria visual comparativa — EP07 (antes da refatoração)

Data: 2026-12-05. Inspeção do código Manim, storyboards, relatórios, folhas de contato e quadros extraídos dos MP4s finais do EP01–EP07. **Não houve reprodução audiovisual direta nem escuta**; as conclusões de movimento vêm das timelines e da comparação de quadros. Referência preservada: `docs/assets/audit/ep07-before-contact.png`, MP4 anterior SHA-256 `53363d0a47eef38f7cf89c2c7994943ca5802d766f226cdcd26ccdfad7369f50` (cópia de trabalho em `/tmp/rainv_ep07_fase12_before.mp4`).

## Diagnóstico comparativo

| Padrão comprovado nos EP01–06 | Implementação reutilizável | EP07 atual | Decisão |
| --- | --- | --- | --- |
| EP01–06: gotas descem, trilhas e chip são construídos, título aparece após o símbolo | `RainVLogo`, `SeriesTitle`, `intro_animations`, `later`, `Create` | `FadeIn(VGroup(logo,title,minimap))` em 0,8 s; logo pronto e mapa simultâneo | Usar a sequência compartilhada de 0–4 s; mapa fora da abertura |
| EP01 cena 4: Fetch, fila, Issue, Execute, Mem/WB entram em ordem, com conexões desenhadas | `PipelineView`/`StageBlock`, `Create` de setas | Quatro caixas surgem juntas no primeiro ciclo da cena 3 | Construir a vista do EP07 em etapas dentro da cena 3, fila entre as duas primeiras caixas |
| EP02: PC seleciona ROM, quatro tokens entram na fila; `ClockIndicator.tick()` marca borda | `ClockIndicator`, `InstrToken`, `QueueBuffer`, `DataFlowArrow` | PC e ocupação são texto que muda por fade; relógio é outro texto | Ancorar o avanço no tique e animar token/ocupação por ciclo |
| EP03: janela e prefixo emitível se destacam, bloqueado treme, máscaras acendem | `InstrToken.stall_shake`, `MaskColumn`, `PrefixChain`, `CrossFade` | Linha de Issue troca inteira em 0,32 s | Realçar prefixo 1111 em c1 e primeiro bloqueio RAW em c2–3, sem misturar ciclos |
| EP04: previsão e resultado são comparados; kill aparece bit a bit; vítimas esmaecem; PC redireciona | `DataFlowArrow`, `InstrToken.morph(ghost=True)`, `ClockIndicator.tick`, `Create`, `FadeOut` | Só texto “previsão errada”, máscara e caracteres ×; nenhum descarte animado | Em c5/c9/c14/c17, exibir previsto × real, acender máscara, riscar tokens e mover PC ao alvo; bolhas em c6–7 etc. |
| EP05: encaminhamento mostra setas amarelas e o dado percorrendo o caminho | `DataFlowArrow(kind="forward")`, `ValueTag`, pulsos/`Create` | Valores amarelos aparecem como linha estática em c2–4 e c8 | Adicionar setas/pulsos apenas nos ciclos com `x_forward.hit_*` e emissão válida |
| EP06: token sai de EX, chega ao writeback, contador e grade de aposentadoria são revelados em varredura | `RetireTimeline`, `RegisterFile`, `CrossFade`, `FadeIn` escalonado | contador acumulado é substituído por fade de todo o quadro | Fazer aposentadoria atravessar a borda visualmente e atualizar contador por transição específica |
| EP01/EP04: gráfico e encerramento têm entradas sequenciais, pausa e saída | `FadeIn`, `Create`, `there_and_back`, `fade_all_except` | painel IPC é estático por 13 s; logo de saída aparece pronto | Construir 19 → 17 → conta, com pulso discreto; encerrar com logo e fade musical já existente |

As folhas de contato mostram 56, 60, 16, 59, 46 e 16 quadros amostrados para EP01–06, contra 16 do EP07. A contagem de amostras **não** mede movimento por si só; a diferença relevante é visível nas sequências de entrada, deslocamento, construção e destaque descritas nas timelines.

## Causa do pipeline prematuro

`Ep07FullProgram._intro()` cria `PipelineMiniMap(lit=(...))` e o inclui em `VGroup(logo,title,mini)`. `_replace()` faz `FadeIn` desse grupo no primeiro segundo. A folha de contato confirma as cinco etiquetas de estágio no canto superior esquerdo já em 00:01. Não há updater ativo, `Scene.add()` explícito nem vazamento de objetos entre cenas: `_replace()` remove `self.active`. O problema é a **composição inicial e o tempo de entrada**. A vista grande aparece de uma vez em 00:14 pelo mesmo `_replace`, sem construção de estágios, fila ou conexões. `Timeline` absoluta está correta; o erro é de direção visual, não de contagem de quadros.

## Revisão cena a cena e plano obrigatório

| Cena | Atual / insuficiência | Entradas, saídas e movimento planejados | Referência |
| --- | --- | --- | --- |
| 1 · 0–4 | Logo pronto, título único e mini pipeline entram juntos; mini permanece visível desde o início | Gotas caem, trilhas/chip/V são desenhados, `SeriesTitle` entra; nenhum pipeline; tudo sai até 4 s | EP01–04 aberturas |
| 2 · 4–14 | As 14 linhas entram de uma vez e ficam imóveis por 10 s | Título e trechos de programa entram por grupos; destaque 0x00–0x0C, RAW, branch e laço; última indicação conduz ao Fetch | EP02 ROM, EP01 programa |
| 3 · 14–30 | Quatro caixas e estado de c0 aparecem juntos; cada ciclo substitui todo o grupo | Construir quatro estágios progressivamente, fila entre Fetch/Issue, conexões; depois tokens c0–4 avançam, relógio tique, c1 emissão 1111, c2–3 RAW e forwarding, c3 quatro aposentadorias | EP01 c4–5, EP03 c5–7, EP05 c3 |
| 4 · 30–44 | c5–8 mudam por fade; kill é × estático | c5 comparação previsto/real, máscara 1100, vítimas esmaecem e saem, PC 0x24; c6–7 bolhas entram/somem; c8 fluxo correto retorna | EP04 c6–7 |
| 5 · 44–62 | c9–13 são cinco slides da mesma forma | Avanço contínuo do relógio, token 0x2C repetido com identificador de volta, c9 erro/treino, c10–11 bolhas, c13 acerto em verde; todos os estados do T1 em ordem | EP02 c5–7, EP04 c6 |
| 6 · 62–72 | c14–18 são trocas rápidas; pipeline desaparece ao fim | c14 saída/kill, c15–16 bolhas, c17 parada e kill, c18 aposentadoria sem escrita; conter e reduzir o diagrama até o placar | EP04 c6–7, EP06 c7 |
| 7 · 72–85 | Painel de cinco textos surge inteiro, permanece 13 s | Contadores 19 e 17 aparecem em momentos separados; conta IPC é construída depois; largura 4 e escopo T1 entram por último | EP01 c7, EP06 c7 |
| 8 · 85–90 | Logo pronto aparece inteiro e fica até o fim | Logo reutilizado, resumo surge após transição do placar; pulse discreto, saída suave no fade musical final | EP01–06 encerramentos |

## Guardas técnicos

Manter o JSON T1 sem alterações: c0–18, 17 aposentadorias, IPC 17/19, erros c5/c9/c14/c17 e acerto c13. Não mostrar estados de ciclos distintos no mesmo quadro sem rótulo. Emitidas e depois anuladas permanecem distinguíveis de aposentadas. `queue.occupancy` é amostra do início do ciclo, e o tique marca a borda. A narração existente determina a posição dos eventos; não alterar WAV, voz, texto ou música.

## Git e artefatos

`git ls-files '*.wav'` retorna **zero arquivos rastreados** no HEAD atual. Os WAVs restaurados e locais estão apenas no disco. `*.wav` deverá ser ignorado, mantendo TOML, `takes.json`, léxico e código versionáveis. Não executar `git rm --cached`, reescrever histórico ou apagar WAVs. A regra de exclusão e o comportamento real de `git check-ignore` serão registrados na auditoria final.
