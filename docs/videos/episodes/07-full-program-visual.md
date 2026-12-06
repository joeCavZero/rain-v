# EP07 — Especificação visual de produção

Roteiro: `07-full-execution.md`. Auditoria: `../../AUDIT_G3_EP07.md`.
Fonte única de estados: `videos/data/t1_full_program.json`, simulação RTL
T1 na borda de descida. Quatro lanes L0–L3 de cima para baixo. Máscaras
apresentadas com L3 à esquerda, como no roteiro.

## Quadro e componentes

Fundo grafite, cores e fontes herdadas de `theme.py`, `visual-style.md` e
episódios 01–06. No corpo, quatro colunas visíveis:
**Fetch → Decode/Issue → Execute → Memory/Writeback**. Uma faixa de fila
com ocupação `n/8` fica entre as duas primeiras colunas, sem rótulo de
estágio. Cada coluna lista somente PCs válidos de seu ciclo, L0 no topo;
as lanes inválidas mostram bolha. O bloco de Issue distingue janela e
`issue.valid` e escreve a máscara. O bloco EX distingue `ex.valid` de
`x_exec.effective`; `kill_mask` risca as mais jovens. O bloco final mostra
`retire.valid` e a contagem acumulada. `ClockIndicator` e tira 00–18
compartilham o mesmo ciclo, sem retrospectivas. Valores de ciclos diferentes
só aparecem em comparações explicitamente rotuladas.

## Linha do tempo absoluta

| Cena | Tempo | Estados exibidos | Ênfase |
| --- | --- | --- | --- |
| 1 | 0–4 | abertura | logotipo e quatro estágios |
| 2 | 4–14 | programa T1 | 14 palavras 0x00–0x34, separadas por função |
| 3 | 14–30 | c0–4 | quatro emitidas c1, RAW c2–3, quatro aposentadas c3 |
| 4 | 30–44 | c5–8 | `beq` c5, `1100`, bolhas c6–7, retorno c8 |
| 5 | 44–62 | c9–13 | erro do laço c9, BTB treinado, acerto c13 |
| 6 | 62–72 | c14–18 | saída errada c14, parada do teste c17–18 |
| 7 | 72–85 | contadores finais | 19, 17 e 17 ÷ 19 ≈ 0,89; 4 é largura máxima |
| 8 | 85–90 | encerramento | síntese da série |

Os ciclos de cada intervalo avançam em ordem crescente. O tempo de tela
varia: ciclos de desvio e de aposentadoria recebem mais tempo. O estado
final mostrado é a amostra c18; o contador final do RTL é pós-borda.

## Regras de fidelidade

- `issue.valid` em c5, c9, c14 e c17 é mostrado como emissão especulativa;
  os tokens mais jovens são riscados na correção do desvio.
- EX fica vazio em c6–7, c10–11 e c15–16. O alvo chega a EX três ciclos
  após cada correção, quando o trace o mostra.
- O contador soma somente `retire.valid`; `wb.write_enable` não define
  aposentadoria. `jal x0,0` aposenta sem escrita no banco.
- Fila é de oito entradas; ocupação é a da amostra atual, e fetch/issue
  atuam durante esse ciclo. Não mostrar conteúdo novo como se já estivesse
  registrado antes do tique.
- Rótulos técnicos de PC, máscaras e contadores vêm do JSON. Não usar
  instruções do T2 nesta cena.
