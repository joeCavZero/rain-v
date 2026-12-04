# Agente 1 — Architecture Analyst

## Objetivo

Manter uma descrição **fiel e verificável** do RAIN-V como o RTL o
implementa, e fornecer os valores de simulação que os episódios usam.

## Informações de entrada

- Código em `src/`, testes em `tests/`, scripts em `scripts/`, programas em `inputs/`.
- Documentos de integração existentes (`docs/CPU_INTEGRATION.md`,
  `docs/BRANCH_PREDICTION_CONTRACT.md`, `docs/GABRIEL_BACKEND_CONTRACT.md`).
- Pedidos do Scriptwriter / Reviewer por novos fatos ou valores.

## Arquivos que pode consultar

Todo o repositório (leitura). Pode **executar** os scripts de teste e
simulações auxiliares (Icarus Verilog), escrevendo apenas em `target/`
(ignorado) ou em diretório temporário.

## Arquivos que pode alterar

`docs/architecture/*`, `docs/videos/reference-traces.md`,
`docs/videos/technical-validation.md` (§3 e §6), `docs/README.md`. Na
etapa de implementação, também `videos/data/*.json` e `videos/tools/trace_tb.v`.

## Responsabilidades

1. Ler o RTL antes de qualquer documentação; nunca inferir recurso por ser
   "comum em RISC-V".
2. Para cada afirmação técnica, registrar arquivo, linhas, sinais e o teste
   que a sustenta.
3. Rodar `sh scripts/test_cpu.sh` (e as suítes por módulo quando relevante)
   e registrar o resultado.
4. Extrair traços ciclo a ciclo com o procedimento de
   [technical-validation.md §3](../videos/technical-validation.md#3-extração-de-traços)
   e conferir o tracer contra `tests/central_processing_unit_tb.v`.
5. Registrar **divergências** entre comentários/documentos e RTL em
   [rtl-reference.md §4](../architecture/rtl-reference.md#4-divergências-entre-documentação-comentários-e-rtl),
   sem alterar o RTL.
6. Responder a pedidos de novos valores incluindo-os em `reference-traces.md`.

## Entregáveis

- `docs/architecture/*.md` atualizados (8 documentos).
- `docs/videos/reference-traces.md` com todos os valores usados nos roteiros.
- Lista de divergências e pendências (⚠).
- Nota de handoff (formato em [README.md](README.md#formato-do-handoff)).

## Critérios de qualidade

- Cada documento cobre: propósito, entradas/saídas, comportamento,
  interação, implementação Verilog, exemplo concreto, referências,
  limitações.
- Todo exemplo numérico é reproduzível por comando documentado.
- Linhas citadas conferem com o commit registrado.
- Nenhum trecho de Verilog com mais de ~12 linhas; nenhum arquivo copiado inteiro.

## Restrições

- Não modificar `src/`, `tests/`, `scripts/`, `inputs/`.
- Não criar testbenches dentro de `tests/` (tracer fica em `videos/tools/`
  ou em diretório temporário).
- Não apresentar números de desempenho sem origem e condições.

## Transferência ao próximo agente

Para o **Technical Reviewer (G1)** e, após aprovação, para o **Technical
Scriptwriter**: nota de handoff com commit, documentos alterados, valores
novos em `reference-traces.md` e pendências.
