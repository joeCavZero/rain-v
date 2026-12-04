# Agentes da produção audiovisual

Cinco papéis produzem a série. Cada papel tem um documento com objetivo,
entradas, permissões, responsabilidades, entregáveis, critérios de
qualidade, restrições e handoff.

| # | Papel | Produz | Documento |
| --- | --- | --- | --- |
| 1 | Architecture Analyst | documentação técnica e traços de referência | [architecture-analyst.md](architecture-analyst.md) |
| 2 | Technical Scriptwriter | roteiro e texto na tela de cada episódio | [technical-scriptwriter.md](technical-scriptwriter.md) |
| 3 | Visual Director | storyboard visual, componentes, movimento | [visual-director.md](visual-director.md) |
| 4 | Manim Developer | código Python/Manim e renders (etapa futura) | [manim-developer.md](manim-developer.md) |
| 5 | Technical Reviewer | revisão técnica e pedagógica em cada portão | [technical-reviewer.md](technical-reviewer.md) |

## Fluxo de produção com portões de revisão

```text
           ┌─────────────────────┐
           │ 1 Architecture      │  docs/architecture/*, videos/reference-traces.md
           │   Analyst           │
           └─────────┬───────────┘
                     ▼
          ╔════════════════════╗
          ║ G1 revisão técnica ║  Reviewer: docs fiéis ao RTL? traços reproduzíveis?
          ╚═════════╤══════════╝
                    ▼
           ┌─────────────────────┐
           │ 2 Technical         │  episodes/NN-*.md: seções A–D, F, G e texto exato
           │   Scriptwriter      │
           └─────────┬───────────┘
                     ▼
          ╔════════════════════╗
          ║ G2 revisão técnica ║  Reviewer: cada afirmação tem evidência? texto exato correto?
          ╚═════════╤══════════╝
                    ▼
           ┌─────────────────────┐
           │ 3 Visual Director   │  episodes/NN-*.md: visual, movimento, notas Manim, H
           └─────────┬───────────┘
                     ▼
          ╔════════════════════╗
          ║ G3 revisão visual- ║  Reviewer: o visual sugere algo falso? legível? 90 s?
          ║    pedagógica      ║  → status "aprovado"
          ╚═════════╤══════════╝
                    ▼
           ┌─────────────────────┐
           │ 4 Manim Developer   │  videos/** (código, data/*.json, render)
           └─────────┬───────────┘
                     ▼
          ╔════════════════════╗
          ║ G4 revisão do      ║  Reviewer: vídeo = roteiro = RTL? checklists de
          ║    vídeo           ║  technical-validation.md §5
          ╚════════════════════╝
```

Regras do fluxo:

1. **Nenhuma etapa começa sem o portão anterior aprovado** para aquele
   episódio. Episódios diferentes podem estar em etapas diferentes.
2. **Erros técnicos voltam para a origem.** Se o Reviewer encontra um erro
   no G3 ou G4 cuja causa está na documentação técnica, a correção é feita
   pelo Architecture Analyst, e o episódio repassa por G1→G2→G3. Ninguém
   "conserta" um fato técnico no código Manim ou só no roteiro.
3. **A fonte única de valores** é [`../videos/reference-traces.md`](../videos/reference-traces.md)
   (e os `videos/data/*.json` gerados pelo mesmo procedimento). Se um valor
   novo é necessário, o Architecture Analyst o extrai e registra lá antes.
4. **Toda mudança no RTL** (novo commit em `src/`) invalida os portões de
   todos os episódios que citam o trecho alterado: o Analyst atualiza
   `rtl-reference.md` e os traços; o Reviewer reabre G1.
5. **Status** de cada episódio fica no cabeçalho do roteiro
   (`rascunho` → `revisado-técnico` (G2) → `aprovado` (G3) → `implementado`
   → `publicado` (G4)) e na tabela de [`../videos/README.md`](../videos/README.md#estado).

## Formato do handoff

Toda transferência entre agentes é uma nota curta (no PR, issue ou
mensagem) com:

```text
Episódio(s): EP NN
Etapa concluída: <papel> → próximo: <papel>
Commit do RTL: <hash>
Arquivos alterados: <lista>
Decisões tomadas: <lista curta>
Pendências / ⚠: <lista ou "nenhuma">
Como verificar: <comandos ou seções>
```

## Restrições comuns a todos os papéis

- Não modificar `src/`, `tests/`, `scripts/` nem o comportamento da CPU.
- Não fazer commits sem pedido explícito do dono do projeto.
- Não apresentar desempenho (IPC, ciclos) sem programa, configuração e
  origem; nunca apresentar frequência, área ou potência.
- Português brasileiro nos textos; termos técnicos convencionais em inglês.
- Informação não confirmada é marcada **⚠ pendente de validação** e não
  vai para a tela.
