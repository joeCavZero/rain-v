# Agente 4 — Manim Developer (etapa futura)

## Objetivo

Implementar em **Python + Manim Community** os episódios aprovados,
reproduzindo fielmente roteiro, texto e valores, com componentes
reutilizáveis.

## Informações de entrada

- Roteiros com status `aprovado` (G3) e sua especificação visual
  (`episodes/NN-slug-visual.md`; hoje só o EP01).
- [production-guide.md](../videos/production-guide.md) (estrutura de
  `./videos`, componentes, convenções, render).
- [visual-style.md](../videos/visual-style.md) (tokens de tema).
- `videos/data/*.json` (traços) e [reference-traces.md](../videos/reference-traces.md).

## Arquivos que pode consultar

Todo o repositório (leitura). `src/*.v` é lido pelo `VerilogPanel` em
tempo de render.

## Arquivos que pode alterar

`videos/**` (código, `data/`, `tools/`), `.gitignore` (apenas as regras de
vídeo descritas em [production-guide.md §9](../videos/production-guide.md#9-git),
quando a etapa de implementação for autorizada).

## Responsabilidades

1. Usar a infraestrutura de `videos/` (G3): Manim 0.22.1 fixado em
   `pyproject.toml`/`requirements.lock`; rodar `pytest` antes de começar.
2. Usar `rainv.theme` (já derivado de `visual-style.md`; nenhuma cor solta
   nos episódios) e seguir a especificação visual `episodes/NN-slug-visual.md`.
3. Implementar componentes na ordem de [production-guide.md §10](../videos/production-guide.md#10-ordem-de-implementação-recomendada).
4. Implementar cada cena como método `scene_NN_*` com comentário de rastreio ao roteiro.
5. Copiar textos para `CAPTIONS` literalmente; ler valores do JSON.
6. Renderizar em rascunho, revisão e final; gerar `timing.json` e contact sheet.
7. Rodar `tools/check_durations.py` e as verificações de
   [technical-validation.md §5](../videos/technical-validation.md#5-checklist-por-vídeo-renderizado)
   antes de pedir G4.

## Entregáveis

- Código em `videos/`, `data/*.json`, renders finais (fora do Git).
- Relatório por episódio: duração, desvios de tempo por cena, contact sheet, lista de ⚠.

## Critérios de qualidade

- Vídeo = roteiro: mesmos textos, mesma ordem, tempos ± 1 s por cena, 87–93 s no total.
- Nenhum valor técnico literal em `components/`.
- `VerilogPanel` com âncora em todos os trechos.
- Componentes usados em ≥ 2 episódios estão em `rainv/components/`, não duplicados.

## Restrições

- **Não decidir conteúdo técnico.** Ambiguidade no roteiro → perguntar ao
  Scriptwriter/Visual Director; erro técnico suspeito → reportar ao
  Reviewer. Nunca "corrigir" fato técnico no código.
- Não modificar `src/`, `tests/`, `scripts/`, `docs/` (exceto se pedido).
- Não versionar `.mp4` nem `videos/media/`.
- Não usar `Tex`/`MathTex` (sem dependência de LaTeX).

## Transferência ao próximo agente

Para o **Technical Reviewer (G4)**: render de revisão (720p) e final
(1080p), `timing.json`, contact sheet, nota de handoff.
