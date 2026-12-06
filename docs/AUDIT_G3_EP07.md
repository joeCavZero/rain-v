# G3 — EP07: Programa Completo

**Resultado: G3 APROVADO TECNICAMENTE** para a implementação descrita em
[`07-full-program-visual.md`](videos/episodes/07-full-program-visual.md).
Esta é revisão documental e técnica; não substitui G4 humano. Fonte:
`tests/central_processing_unit_tb.v`, `videos/data/t1_canonical.json` e uma
simulação nova de 19 ciclos com `extract_trace.py --check-tb --frontend
--decode --execute --forward --memory`. O cronograma de aposentadoria foi
comparado ao testbench e coincide nos ciclos 0–18.

## Decisões e conflitos

| Item | Roteiro anterior | Decisão do G3 |
| --- | --- | --- |
| Voz | Cabeçalho dizia “sem narração” | Adicionar voz R, mantendo oito cenas e 90 s. |
| Cinco colunas | A tabela F.2 tem F/Q/I/E/W | Mostrar quatro estágios; Q é a fila de oito entradas entre Fetch e Decode/Issue. |
| Emissão anulada | F.2 omite várias instâncias emitidas e descartadas | Painel de ciclo usa `issue.valid` bruto e marca descarte quando há `branch.mispredict`; nenhuma entra no contador. |
| Desvios | O texto destaca o primeiro erro | Mostrar os quatro erros em c5, c9, c14 e c17, e o acerto em c13. Em c5 `kill_mask=1100`; nos outros, `1110`. |
| Bolhas | “Dois ciclos” pode parecer duração total de toda recuperação | EX vazio em c6–7, c10–11 e c15–16; caminho correto em EX em c8, c12 e c17. |
| Aposentadoria | Uma tabela grande de 19 colunas seria ilegível | Mostrar um ciclo de cada vez, com tira temporal e contador acumulado; painel final traz a conta. |
| Métrica | Roteiro antigo compara T4 `independent` | EP07 usa só T1 para métricas; largura 4 é capacidade estrutural, IPC 17/19 é observado neste programa. |
| `halt` | `jal x0,0` é convenção do teste | Dizer “parada do teste”; ele aposenta em c18 apesar de causar correção em c17. |

## Conferência temporal

| Ciclos | Fetch/Issue/Execute/Memory-Writeback | Aposentadas acumuladas |
| --- | --- | ---: |
| 0–4 | Fetch 0x00; emissão 1111 em c1; RAW reduz c2–3 a 0001; c3 aposenta 0x00–0x0C | 0, 0, 0, 4, 5 |
| 5–8 | `beq` em EX c5, flush; EX vazio c6–7; caminho certo 0x24–0x2C em EX c8 | 6, 8, 8, 8 |
| 9–13 | `blt` erra c9; EX vazio c10–11; 0x2C em EX c12; `blt` acerta c13 | 11, 12, 12, 12, 13 |
| 14–18 | `blt` erra saída c14; EX vazio c15–16; `jal` erra c17; `jal` aposenta c18 | 15, 16, 16, 16, 17 |

O total vem de `popcount(retire.valid)` por ciclo. O RTL incrementa
`perf_retired` pelo mesmo `popcount4` na borda. Resultado: **19 ciclos,
17 aposentadas, IPC = 17/19 ≈ 0,89**. As instruções mortas aparecem na
visualização com ✕ e não são aposentadas. Forwarding de T1: c2 (x1/x2
de EX), c3 (x5 de EX e x3 de MEM/WB), c4 (x6 de EX), c8 (x10/x11 de EX).

## Aprovação da implementação

O storyboard revisado permanece em `07-full-execution.md`; a especificação
visual fecha geometria, dados e tempo. O G3 aprova a implementação apenas
sob estas decisões. Exigir no G4 inspeção visual da legibilidade, escuta
da pronúncia e mixagem, e confirmação do MP4 de 2700 quadros.
