# Série audiovisual RAIN-V — documentação de produção

Sete vídeos de **90 segundos**, com o texto na tela carregando a explicação
(o EP01 também tem narração pt-BR e trilha original), em **1920×1080**, produzidos
com **Python + Manim Community 0.22.1** em `./videos`, na raiz (hoje só a
infraestrutura: ambiente, tema, traços e testes — ver
[`videos/README.md`](../../videos/README.md)). Esta pasta contém a
especificação.

Público: estudantes de arquitetura de computadores e pessoas interessadas em
Verilog e RISC-V. Pré-requisito geral: saber o que é um registrador, uma
instrução assembly e um sinal de clock.

## Episódios

| # | Título | Pergunta que responde | Programa de exemplo | Roteiro |
| --- | --- | --- | --- | --- |
| 01 | RAIN-V: quatro instruções por ciclo | O que é um processador superescalar in-order e como o RAIN-V se organiza? | T1, ciclos 0–3 | [01-overview.md](episodes/01-overview.md) |
| 02 | Fetch: buscar 4 e prever o caminho | Como o RAIN-V busca instruções e decide para onde ir antes de saber o resultado de um desvio? | T1, ciclos 0–4 e 9–14 | [02-fetch.md](episodes/02-fetch.md) |
| 03 | Decode e Issue: quem pode ir agora? | Como 4 instruções são decodificadas e quais delas podem ser emitidas juntas? | T1, ciclos 1–4 | [03-decode-issue.md](episodes/03-decode-issue.md) |
| 04 | Execute: quatro ALUs e a hora da verdade | Como as lanes calculam resultados e como um desvio mal previsto é corrigido? | T1, ciclos 2 e 5–8 | [04-execution.md](episodes/04-execution.md) |
| 05 | Hazards e Forwarding | Como uma instrução recebe um valor que ainda não chegou ao banco — e quando precisa esperar? | T1 ciclo 3; T2 ciclos 4–6 | [05-hazards-forwarding.md](episodes/05-hazards-forwarding.md) |
| 06 | Memory e Writeback: o resultado vira estado | Como loads/stores acessam a memória em paralelo e quando uma instrução está "terminada"? | T2 ciclos 5–6, 9–10 e 23–26; T1 completo (aposentadoria) | [06-memory-writeback.md](episodes/06-memory-writeback.md) |
| 07 | Um programa completo, ciclo a ciclo | Como tudo funciona junto num programa real? | T1 completo (19 ciclos) | [07-full-execution.md](episodes/07-full-execution.md) |

T1/T2/T3 estão em [reference-traces.md](reference-traces.md).

### Ajustes em relação à proposta inicial

- **Predição de desvios** não tem episódio próprio no plano inicial, mas é
  um mecanismo central do RTL. Foi dividida em três pontos: *previsão* no
  Fetch (EP02), *resolução e recuperação* em Execute (EP04) e *aprendizado
  num laço* (EP07). Assim cada vídeo mostra a parte do mecanismo que
  acontece naquele estágio.
- **Memory e Writeback** formam um único estágio no RTL (EP06 os trata
  juntos, como pedido) e EP06 também apresenta a **aposentadoria**.
- O EP05 inclui **stalls** e a regra de "escrita superada", específica
  desta implementação.

## Sequência pedagógica

```text
EP01 visão geral ──► EP02 Fetch ──► EP03 Decode/Issue ──► EP04 Execute
                                          │                     │
                                          └──► EP05 Hazards ◄───┘
                                                    │
                                           EP06 Memory/Writeback ──► EP07 programa completo
```

Cada episódio funciona sozinho (abre com o mini-mapa do pipeline e um
lembrete de 1 frase), mas a ordem acima é a recomendada.

## Documentos de produção

| Documento | Para quê |
| --- | --- |
| [visual-style.md](visual-style.md) | paleta, tipografia, componentes, layout, movimento |
| [storyboard-template.md](storyboard-template.md) | modelo e regras dos roteiros |
| [production-guide.md](production-guide.md) | arquitetura Python/Manim, pastas de `./videos`, componentes, render, verificação |
| [episodes/01-overview-visual.md](episodes/01-overview-visual.md) | especificação visual G3 do EP01 (modelo para os demais) |
| [episodes/01-overview-narration.md](episodes/01-overview-narration.md) | roteiro de narração do EP01 (falas, tempos, voz, verificação) |
| [episodes/02-fetch-visual.md](episodes/02-fetch-visual.md) | especificação visual G3 do EP02 |
| [episodes/02-fetch-narration.md](episodes/02-fetch-narration.md) | roteiro de narração do EP02 |
| [episodes/03-decode-issue-visual.md](episodes/03-decode-issue-visual.md) | especificação visual G3 do EP03 |
| [episodes/03-decode-issue-narration.md](episodes/03-decode-issue-narration.md) | roteiro de narração do EP03 |
| [episodes/04-execute-visual.md](episodes/04-execute-visual.md) | especificação visual G3 do EP04 |
| [episodes/04-execute-narration.md](episodes/04-execute-narration.md) | roteiro de narração do EP04 |
| [narration-voice-comparison.md](narration-voice-comparison.md) | Fase 7: motores de TTS investigados, amostras de voz (Piper atual × Kokoro × Google) e próximos passos — **aguardando a escolha do responsável** |
| [technical-validation.md](technical-validation.md) | fontes de verdade, afirmações proibidas, extração de traços, checklists |
| [reference-traces.md](reference-traces.md) | valores ciclo a ciclo usados pelos roteiros |
| [../agents/README.md](../agents/README.md) | fluxo entre agentes |

## Estado

| Episódio | Roteiro | Revisão técnica | Implementação |
| --- | --- | --- | --- |
| 01 | completo; status **`implementado`** | G1 e G2 aprovados ([AUDIT_G1_G2.md](../AUDIT_G1_G2.md)); **G3 aprovado** ([AUDIT_G3_EP01.md](../AUDIT_G3_EP01.md), 2026-12-04), com [especificação visual](episodes/01-overview-visual.md); **G4 PENDENTE DE REVISÃO** ([AUDIT_G4_EP01.md](../AUDIT_G4_EP01.md)) | implementado e renderizado (2026-12-04): `videos/renders/final/rainv_ep01_final.mp4`, 1920×1080, 30 fps, 90,000 s, 2700 quadros, com narração pt-BR ([roteiro de narração](episodes/01-overview-narration.md)), trilha original e logotipo corrigido (arquivo não versionado; regenerar com `videos/tools/produce.py render 01`) |
| 02 | completo; status **`implementado`** | G1 e G2 aprovados; **G3 aprovado** ([AUDIT_G3_EP02.md](../AUDIT_G3_EP02.md)), com [especificação visual](episodes/02-fetch-visual.md); **G4 PENDENTE DE REVISÃO** ([AUDIT_G4_EP02.md](../AUDIT_G4_EP02.md)) | implementado e renderizado (2026-12-04): `videos/renders/final/rainv_ep02_final.mp4`, 1920×1080, 30 fps, 90,000 s, 2700 quadros, traço do front-end `videos/data/t1_frontend.json`, narração ([roteiro](episodes/02-fetch-narration.md)) e a mesma trilha |
| 03 | completo; status **`implementado`** | G1 e G2 aprovados; **G3 aprovado** ([AUDIT_G3_EP03.md](../AUDIT_G3_EP03.md), 2026-12-05), com [especificação visual](episodes/03-decode-issue-visual.md); **G4 PENDENTE DE REVISÃO** ([AUDIT_G4_EP03.md](../AUDIT_G4_EP03.md)) | implementado e renderizado (2026-12-05): `videos/renders/final/rainv_ep03_final.mp4`, 1920×1080, 30 fps, 90,000 s, 2700 quadros, traço de decode/issue `videos/data/t1_decode_issue.json`, narração com a voz R ([roteiro](episodes/03-decode-issue-narration.md)) e a mesma trilha |
| 04 | completo; status **`implementado`** | G1 e G2 aprovados; **G3 aprovado** ([AUDIT_G3_EP04.md](../AUDIT_G3_EP04.md), 2026-12-05), com [especificação visual](episodes/04-execute-visual.md); **G4 PENDENTE DE REVISÃO** ([AUDIT_G4_EP04.md](../AUDIT_G4_EP04.md)) | implementado e renderizado (2026-12-05): `videos/renders/final/rainv_ep04_final.mp4`, 1920×1080, 30 fps, 90,000 s, 2700 quadros, traço de execute `videos/data/t1_execute.json`, narração com a voz R ([roteiro](episodes/04-execute-narration.md)) e a mesma trilha |
| 05 | completo; status **`implementado`** | G1 e G2 aprovados; **G3 aprovado** ([AUDIT_G3_EP05.md](../AUDIT_G3_EP05.md), 2026-12-05), com [especificação visual](episodes/05-hazards-forwarding-visual.md); **G4 PENDENTE DE REVISÃO** ([AUDIT_G4_EP05.md](../AUDIT_G4_EP05.md)) | implementado e renderizado (2026-12-05): `videos/renders/final/rainv_ep05_final.mp4`, 1920×1080, 30 fps, 90,000 s, 2700 quadros, traços `videos/data/t1_forwarding.json` e `videos/data/t2_forwarding.json`, narração com a voz R ([roteiro](episodes/05-hazards-forwarding-narration.md)) e a mesma trilha |
| 06–07 | completo; status `revisado-técnico` | G1 e G2 **aprovados** na [auditoria de 2026-12-04](../AUDIT_G1_G2.md) (com pendências P3 registradas); G3 pendente | não iniciada; registrados como `planejado` em `videos/episodes.toml` (render recusado) |

**Convenção permanente da marca:** RAIN-V se escreve "RAIN-V" e se pronuncia
**"Rain Five"** em todos os episódios (léxico da série,
[videos/audio/README.md](../../videos/audio/README.md#pronúncia)).
