# Modelo de roteiro/storyboard de episódio

Copie esta estrutura para `episodes/NN-slug.md`. Todas as seções são
obrigatórias. Valores técnicos devem vir de
[reference-traces.md](reference-traces.md) ou de um traço gerado pelo
procedimento de [technical-validation.md](technical-validation.md).

```markdown
# EP NN — <Título>

> Duração-alvo: 90 s · Formato: 1920×1080, 30 fps · Sem narração
> Status: rascunho | revisado-técnico | aprovado | implementado | publicado

## A. Objetivo didático
<O que o espectador deve saber explicar ao fim. 2–4 itens verificáveis.>

## B. Pré-requisitos
<Conceitos assumidos; episódios anteriores que os fornecem.>

## C. Conceitos técnicos
<Arquitetura de computadores + Verilog apresentados.>

## D. Referências ao RTL
| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |

## E. Storyboard cronometrado

### Cena N — <nome> (MM:SS–MM:SS, X s)
- **Objetivo:**
- **Visual:**
- **Movimento/transições:**
- **Texto na tela (exato):**
  > "..."
- **Verilog:** <arquivo:linhas + trecho, ou "nenhum">
- **Sinais/valores:**
- **Relação com o RTL:**
- **Notas Manim:**

(Soma das durações = **90 s exatos**, cenas contíguas.)

## F. Exemplo de execução
<Programa, ciclos, valores esperados, fonte do traço.>

## G. Critérios de validação
<Lista checável: cada afirmação → evidência (arquivo:linha, traço, teste).>

## H. Notas de produção
<Componentes reutilizados/criados; assets; riscos.
Natureza das cenas: para cada cena, **traço** (Tn, ciclos x–y), **estado final**, **estrutural** (sem ciclos) ou **ilustrativa**.>
```

## Regras de preenchimento

1. **Texto na tela é exato.** O Manim Developer copia literalmente; o
   Technical Reviewer verifica literalmente. Use aspas retas e o mesmo
   português do roteiro.
2. **Tempos são absolutos** (desde o início do vídeo), em `MM:SS`, com
   duração entre parênteses. Não deixe lacunas entre cenas.
3. **Um conceito novo por cena.** Se a cena precisa de dois "Texto na tela"
   que competem, divida a cena.
4. **Toda afirmação técnica tem evidência** em D ou G.
5. **Trechos de Verilog** têm no máximo 10 linhas, copiados do RTL (pode
   omitir linhas com `// ...`), com o intervalo de linhas indicado. Nunca
   reescreva o código para ficar "mais bonito".
6. **Nomes de componentes Manim** seguem o catálogo de
   [production-guide.md §3](production-guide.md#3-biblioteca-de-componentes-proposta).
7. Informação não confirmada: marque **⚠ pendente de validação** e não a
   coloque em texto na tela até ser confirmada.
8. **Natureza da cena** declarada em H. Toda cena **ilustrativa** exibe o
   selo "ilustrativo" (26 px, `TEXT_DIM`); se mostrar passagem de tempo,
   usa um contador genérico, nunca o `ClockIndicator` com números de ciclo
   de um traço.
9. **Várias linhas em "Texto na tela"** aparecem na ordem escrita, cada uma
   no momento do evento que ela descreve; no máximo 2 linhas visíveis ao
   mesmo tempo (a mais antiga sai quando entra a terceira). Rodapés de
   26 px não contam nesse limite.
10. **Especificação visual (G3).** Antes da implementação, o episódio
    ganha `episodes/NN-slug-visual.md` (modelo:
    [01-overview-visual.md](episodes/01-overview-visual.md)): regiões,
    geometria, tipografia, sequência com tempos absolutos, estados
    inicial/final e critérios de aceitação por cena, usando as convenções
    M1–M10 de [visual-style.md §7.1](visual-style.md#71-convenções-de-movimento-das-instruções-g3-todos-os-episódios).
    Rótulos visíveis (nomes de blocos, contadores, eixos) também entram em
    "Texto na tela", na linha "Rótulos:".
