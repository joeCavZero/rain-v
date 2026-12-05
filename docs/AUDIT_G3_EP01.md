# Revisão G3 do EP01 e preparação do ambiente Manim

> Data: 2026-12-04 · RTL: `src/` idêntico ao commit `2d61cd6` (HEAD `a491f11`,
> `git diff -- src tests scripts` vazio) · Escopo: G3 do
> [EP01](videos/episodes/01-overview.md) + infraestrutura em
> [`./videos`](../videos/README.md). Nenhuma cena implementada, nenhum vídeo
> renderizado, nenhum commit.

## A. Resultado

### **G3 APROVADO** — EP01 "RAIN-V: quatro instruções por ciclo"

Aprovação **do roteiro e da especificação visual** (documentos), não de um
vídeo: o vídeo ainda não existe e passará pelo G4
([technical-validation.md §5](videos/technical-validation.md#5-checklist-por-vídeo-renderizado)).

| # | Critério G3 | Situação | Evidência |
| --- | --- | --- | --- |
| 1 | Todas as cenas visualmente especificadas | ✅ | [01-overview-visual.md](videos/episodes/01-overview-visual.md): regiões, geometria, tipografia, cores, estados inicial/final, sequência com tempos absolutos e aceitação para as 8 cenas |
| 2 | Textos revisados | ✅ | §C: 18 textos medidos (palavras, tempo plenamente visível, largura); 1 alterado; rótulos incluídos no texto exato |
| 3 | Duração total 90 s | ✅ | 4+10+12+18+18+12+11+5 = 90 s (verificador de durações; nenhuma cena mudou de duração) |
| 4 | Transições coerentes | ✅ | §B (V-06, V-09, V-17) e [visual §2](videos/episodes/01-overview-visual.md#2-continuidade) |
| 5 | Implementável em Manim | ✅ | só primitivas do Manim CE 0.22.1 (`RoundedRectangle`, `Text`, `VGroup`, `ReplacementTransform`, `Create`, `DashedLine`, `CurvedArrow`); textos medidos com o Pango/fontes instalados (§C) |
| 6 | Identidade visual consistente | ✅ | paleta e cores de estágio inalteradas; `theme.py` testado contra `visual-style.md` (nenhuma cor sem origem) |
| 7 | Sem dados inventados | ✅ | todo valor e toda ocupação mostrados (inclusive fantasmas) vêm de `videos/data/t1_canonical.json`, conferido com o testbench e com reference-traces; IPC reconfirmado com `scripts/benchmark_cpu.sh` |
| 8 | Exemplos fiéis aos traços | ✅ | movimentos só nos ticks; banco atualizado no tick que encerra o ciclo 3; `issue_valid = 0001` no ciclo 2; estado do ciclo 3/4 da tabela §1.1 (V-10, V-11, V-13, V-16) |
| 9 | Sem pendência visual bloqueante | ✅ | pendências da §H não bloqueiam a implementação (a fonte JetBrains Mono bloqueia só o **render final**) |
| 10 | Implementador não precisa tomar decisões visuais fundamentais | ✅ | geometria, modos de token, ícones, convenções M1–M10, nomes de componentes e comandos de render documentados; o que resta (traçado fino do logotipo vetorial) segue forma e cores especificadas e é verificado no G4 |

### Conflitos registrados (hierarquia: visual-style > storyboard > production-guide > novas decisões)

| # | Conflito | Resolução |
| --- | --- | --- |
| C-01 | Roteiros, modelo e guia: 60 fps; pedido do G3: "preferencialmente 30 fps"; `visual-style.md` não define | **30 fps** em toda a série (`manim.cfg`, `theme.FPS`, cabeçalho dos 7 roteiros e do modelo, guia §4–5). Tempos estão em segundos, nada muda nos roteiros. O preset `-qh` do Manim força 60 fps: documentado `-qh --fps 30` ou render sem `-q` |
| C-02 | visual-style §7 (movimento e escrita de registradores **só no tick**) × roteiro: cena 5 "no ciclo 3 o banco recebe 1, 2, 3, 4"; cena 6 "L0 sai (0,6 s)" antes de qualquer tick | prevalece o visual-style: banco atualizado no tick que encerra o ciclo 3 (relógio → 4); na cena 6 a decisão do ciclo 2 aparece como ícones e L0 sai no tick → ciclo 3 |
| C-03 | visual-style "1,2–2 s por ciclo" × roteiro "~3,5 s por ciclo" | regra esclarecida: 1,2–2 s vale para ciclos sem evento novo; ciclo com evento novo pode ter pausa explicativa (visual-style §7). Ciclo 0 da cena 5: 1,8 s |
| C-04 | visual-style "Fila: 8 caixas em linha" × roteiro "5 StageBlocks com 4 lanes" (Fila com lanes) | Fila desenhada como coluna de 8 células, head em cima, sem lanes (orientação vertical documentada no visual-style §4) |
| C-05 | visual-style "painel de código 6–10 linhas" × roteiro (cena 5) 2 linhas | regra passa a "até 10 linhas (6–10 típico)"; trecho de 2 linhas mantido |
| C-06 | Pedido do G3 "PipelineDiagram = estágios e conexões" × guia "`PipelineDiagram` = grade ciclos × instruções" | novo nome `PipelineView` para estágios + conexões; `PipelineDiagram` mantém o sentido do guia (tabela de correspondência no [guia §3.1](videos/production-guide.md#31-componentes-centrais-nomes-pedidos-no-g3--nome-adotado)) |
| C-07 | Estrutura do guia (`requirements.txt`, `videos/rainv/`, `videos/episodes/`) × árvore sugerida no G3 (`pyproject.toml`, `src/rainv/`, `scenes/`) | adotada a árvore do G3 (layout *src*, `pyproject.toml` + `requirements.lock`); guia §2 atualizado |
| C-08 | Roteiro: "o conjunto encolhe para virar o mini-mapa" (fim da cena 4) × cena 5 "diagrama em tamanho cheio" | uma **cópia** encolhe; o diagrama permanece |
| C-09 | Texto da cena 8 "4 estágios" × 5 caixas iguais (cena 4 e mini-mapa) | Fila visualmente diferente (coluna de células; caixa mais baixa no mini-mapa) |

Nenhum problema técnico novo foi encontrado: **nenhum portão reaberto**.

## B. Revisão cena por cena

| ID | Cena | Aspecto | Problema | Decisão |
| --- | --- | --- | --- | --- |
| V-01 | 1 | ritmo, identidade | queda das gotas sem tempo definido podia deixar o subtítulo (6 palavras) < 2 s; o grafite do logotipo some sobre `BG` | gotas terminam em 1,0 s; texto plenamente visível 2,1 s; "RAIN-" em `TEXT`, "V" em `BRAND_BLUE`; logotipo redesenhado em vetor (forma e cores especificadas) |
| V-02 | 2 | continuidade | contador "ciclo 1…4" se confundia com o `ClockIndicator` e com a numeração de T1 (ciclo 0 = primeiro) | contador genérico "ciclos: N" (contagem), sob o bloco, sem forma de onda, fora do canto do relógio |
| V-03 | 2–3 | identidade | cor dos tokens indefinida; cores de estágio antes de apresentar os estágios antecipariam a semântica | tokens **neutros** (`TEXT`/`SURFACE_2`) nas cenas ilustrativas |
| V-04 | 2 | ritmo | 4 tokens a cada 1,5 s + legenda: sem lugar para a legenda sem violar "1 evento/1,5 s" | legenda entra com o 3º token; regra "repetição de padrão não é evento novo" (visual-style §7) |
| V-05 | 3 | clareza | "L0 é sempre a mais antiga" sem âncora visual de "antiga" | pulso simultâneo no rótulo L0, no token `addi x1` e na linha 1 do programa |
| V-06 | 2→3 | estados | estado inicial da cena 3 indefinido (tokens já na saída da cena 2) | tokens voltam ao programa e o contador volta a 0 (0,6 s) antes da divisão |
| V-07 | 4 | fidelidade | Fila com 4 lanes contradizia "guarda até 8" e o visual-style | C-04 |
| V-08 | 4 | composição | legendas de bloco a 36 px não cabem em colunas de 2,4 u (até 540 px) | legendas de bloco a 30 px, até 2 linhas com quebras fixas; larguras medidas ≤ 277 px (2,05 u) |
| V-09 | 4→5 | continuidade | mini-mapa "encolhendo" o diagrama que a cena 5 usa em tamanho cheio | C-08 |
| V-10 | 5 | fidelidade | banco atualizado "no ciclo 3" | C-02 (`register_bank.v:34-42`: escrita em `posedge`) |
| V-11 | 5 | fidelidade | só os 4 `addi` na tela faria Fetch, Fila e Execute parecerem vazios nos ciclos 1–4 (o traço tem 4/4/7/6 entradas na fila etc.) | **fantasmas** (só contorno, sem texto) para as demais instruções, posições lidas do traço (convenção M10) |
| V-12 | 5 | ritmo | "~3,5 s por ciclo" sem sequência | linha do tempo com ticks em 46,4 / 49,4 / 52,4 / 57,9 s (C-03) |
| V-13 | 5 | fidelidade | `retire_valid = 1111` visível com o relógio em 4 seria falso (no ciclo 4 é `0001`) | a máscara sai no tick que encerra o ciclo 3 |
| V-14 | 5 | clareza | "janela = cabeça da fila" sem rótulo | contorno + rótulo "Janela" (26 px) de 47,9 a 52,4 s |
| V-15 | 5 | composição | banco, máscara e código sem posição; risco de cobrir o diagrama | R-MID com três colunas; larguras medidas (código: 569 px num painel de 702 px) |
| V-16 | 6 | fidelidade, clareza | "L0 sai" antes do tick | C-02; no tick, as demais sobem uma lane em ordem (janela do ciclo 3 = 14 18 1C 20), o que reforça "sem ultrapassagens" |
| V-17 | 5→6 | continuidade | relógio termina em 4 na cena 5 e a cena 6 é o ciclo 2 | convenção M8 (salto sem tique) |
| V-18 | 6 | fidelidade | Execute vazio no ciclo 2 seria falso (contém os 4 `addi`) | 4 fantasmas em Execute, que saem no tick |
| V-19 | 6 | clareza | cor/posição da seta de dependência indefinidas; L2 também depende de L1 (`raw_group = 0110`) | os dois "x5" e a seta em `SIG_STALL`, de operando a operando; dependência de L2 não desenhada (simplificação aceita: "esperam" continua verdadeiro) |
| V-20 | 6 | texto | `beq x0,x0` truncado | `beq x0,x0,0x24` (reference-traces §1) |
| V-21 | 7 | viabilidade | gráfico sem geometria/cor; "máximo teórico" fora do texto exato | geometria em R-MAIN, barras `BRAND_CYAN` (uso acrescentado ao visual-style §2.1), rótulos listados |
| V-22 | 7 | fidelidade | relógio visível numa cena que não é de traço | relógio sai no fim da cena 6 |
| V-23 | 8 | ritmo | "Próximo…" (8 palavras) com pouco tempo | entra em 86,5 s; FadeOut final de 0,3 s; plenamente visível 2,8 s ≥ 2,67 |
| V-24 | todas | viabilidade | "px" sem definição no Manim | px = corpo (em); `font_size = px/1,875`, medido (Inter "H" 48 → 65,5 px de maiúscula = 0,727 em de 90 px); `stroke(px)` = px/1,35 |
| V-25 | todas | viabilidade | ✓/✕/cadeado como glifos dependem de fallback de fonte | ícones vetoriais |
| V-26 | todas | texto | rótulos visíveis ("CPU", "Janela", "esperam", eixo) não estavam no texto exato | linha "Rótulos:" em cada cena; regra 10 do [modelo](videos/storyboard-template.md#regras-de-preenchimento) |

## C. Revisão dos textos

Palavras = tokens com letra ou dígito (`rainv.theme.count_words`; "·", "=",
"—" não contam). Mínimo = `max(2 s, palavras/3)`. "Visível" = tempo
plenamente visível na especificação (do fim do FadeIn ao início do
FadeOut). Largura medida com a fonte instalada no tamanho especificado.

| Cena | Texto | Pal. | Mín. (s) | Visível (s) | Largura |
| --- | --- | --- | --- | --- | --- |
| 1 | "EP 01 · Quatro instruções por ciclo" (48 px) | 6 | 2,0 | 2,1 | 787 px |
| 2 | "Uma CPU escalar conclui no máximo 1 instrução por ciclo." | 10 | 3,3 | 5,6 | 983 px |
| 3 | **"O RAIN-V é superescalar 4-wide: até 4 instruções por ciclo."** (alterada) | 10 | 3,3 | 9,0 | 1012 px |
| 3 | "L0 é sempre a mais antiga." | 6 | 2,0 | 4,0 | 451 px |
| 4 | 5 legendas de bloco (30 px, ≤ 2 linhas) | 3–6 | 2,0 | 2,5 cada | ≤ 277 px/linha |
| 5 | "Ciclo 3: as quatro instruções terminam juntas." | 7 | 2,3 | 7,2 | 774 px |
| 5 | "Terminar = aposentar: o resultado vira estado da CPU." | 8 | 2,7 | 3,2 | 919 px |
| 6 | "Se uma instrução precisa esperar, as seguintes esperam também." | 9 | 3,0 | 8,1 | 1115 px |
| 6 | "Sem ultrapassagens: isso é execução em ordem (in-order)." | 8 | 2,7 | 5,1 | 1002 px |
| 7 | "IPC = instruções concluídas por ciclo. O máximo do RAIN-V é 4." | 11 | 3,7 | 9,5 | 1080 px |
| 7 | "Instruções independentes: 3,73 · Cadeia de dependências: 0,99" | 7 | 2,3 | 5,0 | 1080 px |
| 7 | rodapé (26 px) | 9 | 3,0 | 9,9 | 1015 px |
| 8 | "4 lanes · 4 estágios · sempre em ordem" (48 px) | 7 | 2,3 | 4,2 | 902 px |
| 8 | "Próximo: Fetch — buscar 4 e prever o caminho" | 8 | 2,7 | 2,8 | 792 px |

- **Alterada (a de 13 palavras do relatório G1/G2):** "O RAIN-V é
  superescalar 4-wide: até 4 instruções por ciclo, lado a lado." →
  "O RAIN-V é superescalar 4-wide: até 4 instruções por ciclo." (10
  palavras). Mesmo significado técnico; "lado a lado" é exatamente o que as
  4 lanes mostram no mesmo quadro; nenhum termo ou valor novo.
- Todas cabem em **1 linha** (largura útil 1784 px; R-CAP ≤ 11 u = 1485
  px), ≤ 12 palavras, sem sobrepor o selo "ilustrativo" (116 px no canto).
- Complexidade: todas são frases declarativas curtas; o termo menos comum
  ("aposentar") é definido na própria frase ("Terminar = aposentar").
  Mantido "in-order" entre parênteses, termo da documentação.
- Rótulos acrescentados ao texto exato (sem afirmação nova): "CPU",
  "ciclos: N", "Janela", "esperam", "máximo teórico", nomes de blocos,
  lanes, eixo e registradores.

## D. Especificação visual final

- Roteiro revisado: [episodes/01-overview.md](videos/episodes/01-overview.md)
  (status `aprovado`, 30 fps, texto da cena 3, rótulos, ajustes de C-02).
- Especificação visual G3: [episodes/01-overview-visual.md](videos/episodes/01-overview-visual.md).
- Convenções da série (novas, em [visual-style.md](videos/visual-style.md)):
  regiões R-TOP/R-MAIN/R-MID/R-CAP (§5), modos de token e ícones vetoriais
  (§4), mini-mapa (§6), esclarecimentos de ritmo (§7) e convenções de
  movimento **M1–M10** (§7.1: entrada, avanço, execução paralela, stall,
  flush, conclusão, passagem de ciclo, salto no traço, destaque de
  sinal/dado, instruções fora de foco), px = em e conversões (§3).

## E. Preparação do ambiente

| Item | Versão / situação | Como foi verificado |
| --- | --- | --- |
| SO | Ubuntu 24.04.4 LTS (kernel 7.0.0-44) | `lsb_release -ds` |
| Python | CPython 3.12.3 | `python3 --version`; venv local `videos/.venv` (nada instalado globalmente) |
| Manim Community | **0.22.1** (fixada em `pyproject.toml`) | instalação no venv; `import manim` → 0.22.1; `manimgl` ausente |
| Dependências | ManimPango 0.7.1 (Pango 1.52.1), pycairo 1.29.2 (cairo 1.18.0), PyAV 19.0.2, numpy 2.5.5, scipy 1.18.1, moderngl 5.13.0, pillow 13.0.0 | `requirements.lock` (`pip freeze`, 36 pacotes) |
| Nativas | `libcairo2-dev` 1.18.0, `libpango1.0-dev` 1.52.1, `pkg-config`, `python3-dev` | `dpkg -l` |
| FFmpeg / ffprobe | 6.1.1-3ubuntu5 | `-version`; teste automático |
| Icarus Verilog | 12.0 | `iverilog -V` |
| Fonte texto | **Inter** 4.0 (`fonts-inter`) — oficial | `manimpango.list_fonts()`; teste |
| Fonte código | **JetBrains Mono ausente** → fallback documentado **DejaVu Sans Mono** 2.37 (mesmo avanço 0,60 em) | teste `test_mono_font_official` = SKIPPED com motivo; `python -m rainv.fonts` |
| LaTeX | não usado | — |

`manim.cfg`: 1920×1080 (16:9), 30 fps, quadro 14,22 × 8 u, fundo `#0B1020`,
`media_dir = ./media`. Comandos (de `videos/`): prévia `manim render -ql …`
(854×480, 15 fps), intermediária `-qm` (1280×720, 30 fps), final sem `-q`
(1920×1080, 30 fps); `-qh` exige `--fps 30`. Detalhes em
[videos/README.md](../videos/README.md#produção) (seção renomeada na implementação; antes "Renderização (futura)").

## F. Componentes planejados

Interfaces e responsabilidades em
[production-guide.md §3](videos/production-guide.md#3-biblioteca-de-componentes-proposta).
Correspondência com os nomes pedidos: PipelineStage → `StageBlock`;
InstructionToken → `InstrToken`; PipelineDiagram (estágios e conexões) →
`PipelineView`; ClockIndicator → `ClockIndicator`; RegisterBank →
`RegisterFile`; VerilogSnippet → `VerilogPanel`; DataFlowArrow →
`DataFlowArrow` (`Bus`, `ControlSignal`, `ForwardArrow`); LaneGroup →
`LaneStack`; TracePlayer → `TracePlayer`.

Implementado nesta etapa (infraestrutura com comportamento real, testado):
`rainv.theme` (tema), `rainv.fonts` (resolução com relatório),
`rainv.trace` (formato **rainv-trace v1**: `validate`, `Trace`, `MISSING`,
`mask_str` — base do `TracePlayer`), `tools/trace_tb.v` +
`tools/extract_trace.py` e `data/t1_canonical.json`. **Nenhuma** classe
de componente foi criada (sem esqueletos que pareçam prontos);
`components/`, `scenes/`, `utils/` e `assets/` não foram criados para não
deixar pastas/arquivos vazios.

Formato de traço ([videos/data/README.md](../videos/data/README.md)):
ciclo, PC, instruções por estágio (`fetch`, `window`, `ex`, `mem`),
ocupação da fila, emissão (`issue.valid`), stall (`issue.stall`),
dependências (`issue.raw_group`), forwarding (`forward.source`, bits crus),
desvios e flush (`fetch.predicted_taken`, `ex.taken`, `branch.*`),
escritas no banco (`wb.*`), aposentadoria (`retire.*`) e acessos à memória
(`memory_access.*`, reservado, ainda não extraído). Ausente ≠ `null` (X/Z)
≠ 0; arrays `[L0..L3]`; unidades documentadas; grupos `x_*` para extensões.

## G. Testes executados

| Comando | Resultado |
| --- | --- |
| `cd videos && .venv/bin/python -m pytest` | **37 passed, 1 skipped** (skip = JetBrains Mono ausente, motivo impresso). Cobre importação, tema = visual-style (19 cores, nenhuma extra), conversões, regras de leitura, Manim 0.22.1 Community, pins exatos, ffmpeg/ffprobe, H.264 no PyAV, fontes, `manim.cfg` lido pelo `ManimConfig`, `.gitignore`, validação do formato (7 casos inválidos, ausente/`null`/0, contiguidade, extensões, ordem das lanes) e dados |
| `videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical --cycles 19 --check-tb --out videos/data/t1_canonical.json` | "retire.valid/retire.pc idênticos ao testbench nos ciclos 0–18"; 19 ciclos, RTL `2d61cd6`, `rtl_dirty: false` |
| `test_t1_matches_reference_traces_table` | `fetch_pc`, ocupação, janela, `raw_group`, `issue_valid` e MEM/WB idênticos às 19 linhas de reference-traces §1.1 |
| `extract_trace.py --hex inputs/cpu/hazards.hex --cycles 40` (T2, só para exercitar o caminho `+hex`; não gravado em `data/`) | 40 ciclos válidos |
| `sh scripts/test_cpu.sh` | "10 testes da CPU passaram" |
| `sh scripts/benchmark_cpu.sh` | `independent` 194/52 = 3,73; `raw_chain` 131/132 = 0,99 (valores da cena 7 confirmados) |
| `import manim` no venv | 0.22.1 |
| verificador de links e durações (docs/ e videos/) | 0 links quebrados; 7 roteiros com 90 s |
| `git status` / `git diff --stat -- src tests scripts` | só `.gitignore`, `docs/` e `videos/` alterados; `src/`, `tests/`, `scripts/` sem alterações |

Nenhum render foi executado (nem de teste).

## H. Pendências

| # | Pendência | Bloqueia |
| --- | --- | --- |
| P-1 | Instalar **JetBrains Mono** (OFL; `sudo apt install fonts-jetbrains-mono` ou `~/.local/share/fonts`) | só o **render final** do EP01 (prévias com DejaVu Sans Mono são aceitáveis) |
| P-2 | Desenhar o logotipo vetorial para fundo escuro (`videos/assets/`) conforme a cena 1 da especificação; validação do dono do projeto no G4 | não (forma e cores especificadas) |
| P-3 | Implementar `rainv.utils.timing`, `tools/check_durations.py`, `tools/contact_sheet.py` (necessários ao G4) | não (fazem parte da implementação) |
| P-4 | `memory_access.*` reservado no formato, ainda não extraído pelo tracer | não para o EP01 (necessário ao EP06) |
| P-5 | Decodificação de `forward.source` (bits crus) no `TracePlayer` segundo [hazards-forwarding.md](architecture/hazards-forwarding.md) | não para o EP01 (EP05) |
| P-6 | G3 dos episódios 02–07 (só o cabeçalho de fps mudou neles) | não para o EP01 |
| P-7 | Pendências P3 do [AUDIT_G1_G2.md](AUDIT_G1_G2.md) continuam como registradas lá | não |
| P-8 | G4 do EP01 após o render | — (próximo portão) |

> **Atualização (2026-12-04, implementação do EP01 — registro
> administrativo; o veredito G3 acima não muda):** P-1 resolvida
> (JetBrains Mono 2.304 instalada no usuário); P-2 atendida como
> proposta vetorial em código (`videos/src/rainv/components/brand.py`),
> **pendente de aprovação visual em G4**; P-3 resolvida (`Timeline`,
> `check_durations.py`, `contact_sheet.py`); P-8 aberta em
> [AUDIT_G4_EP01.md](AUDIT_G4_EP01.md) (**G4 PENDENTE DE REVISÃO**).

## I. Autorização de implementação

**O EP01 está autorizado a entrar na fase de desenvolvimento** (agente
Manim Developer): roteiro e especificação visual aprovados no G3, ambiente
reproduzível e testado, traço T1 disponível e conferido.

Condições: implementar a partir de [01-overview.md](videos/episodes/01-overview.md)
+ [01-overview-visual.md](videos/episodes/01-overview-visual.md) sem decidir
conteúdo técnico; valores só de `videos/data/t1_canonical.json` e da seção
F do roteiro; nenhum render **final** antes de P-1; o vídeo resultante
**não** está aprovado por este documento — precisa do G4. Os episódios
02–07 **não** estão autorizados (G3 pendente).
