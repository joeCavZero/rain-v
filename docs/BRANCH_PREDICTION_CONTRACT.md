# RAIN-V — Predicao de desvios 4-wide: contrato de integracao

Parte originalmente atribuida a Benjamin (assumida por Joao Cavalcante).
Modulos: `branch_predictor.v`, `branch_target_buffer.v`, `branch_recovery.v`,
`branch_control.v`, integrados em `central_processing_unit.v`.

Convencoes (iguais ao resto do projeto): vetores por lane/slot com o slot 0
nos bits menos significativos (`[i*32 +: 32]`, `[i*4 +: 4]`, `[i*2 +: 2]`);
slot/lane 0 = instrucao mais antiga, 3 = mais jovem. `branch_type` do
decoder: 0 nenhum, 1 BEQ, 2 BNE, 3 BLT, 4 BGE, 5 BLTU, 6 BGEU, 7 JAL, 8 JALR.

## 1. Arquitetura real encontrada (antes desta entrega)

| Ponto | Como funciona no repositorio |
| --- | --- |
| PC | `program_counter`: `redirect` (prioritario) carrega `redirect_target`; `enable` soma `advance_words*4` (sempre 16). |
| Fetch 4-wide | `instruction_fetch` le 4 palavras de `pc` combinacionalmente; `valid[i]=0` alem do fim da ROM. |
| Instrucoes validas | `pipeline_registers` (buffer de 1 grupo): `valid_out[i]` por slot, PC por slot. |
| Consumo parcial | o buffer so carrega quando `empty`; `consume_count` (= `issue_count`) retira um prefixo e compacta o restante para o slot 0. |
| Emissao | `issue_unit` emite o prefixo pronto (in-order); lane `i` do grupo emitido = slot `i` do buffer. |
| Resolucao de desvio | `execution_unit`/`branch_unit`, **no mesmo ciclo** em que o grupo sai do buffer (backend combinacional, `INFLIGHT_STAGES=0`). Antes desta entrega, todo desvio tomado gerava `redirect` (predicao estatica not-taken) e anulava as lanes mais jovens (`lane_valid`). |
| Stall / flush | `pipeline_control.stall_out = stall_request && !redirect`; `redirect` limpa o buffer inteiro e carrega o PC. |
| Ordem | in-order: tudo que fica no buffer e mais jovem que tudo que foi emitido. |
| Efeitos arquiteturais | `lane_valid` alimenta memoria (`memory_subsystem_4wide`) e write back (`writeback_unit` -> `register_bank`), que confirmam na borda de subida. |
| Backend em `src/` | **nao existe** top com backend: `central_processing_unit` e so front-end; o backend so e montado em testbenches. |

## 2. Branch Predictor (`branch_predictor.v`)

- Tabela de mapeamento direto, **sem tag**, `ENTRIES` contadores de 2 bits
  (parametro; potencia de 2, >= 4; padrao 64 na CPU).
- Indice: `PC[INDEX_BITS+1:2]`, `INDEX_BITS = $clog2(ENTRIES)`. PCs com o
  mesmo indice compartilham o contador (aliasing, aceito e testado).
- Estados: `00` fortemente NT, `01` fracamente NT, `10` fracamente T,
  `11` fortemente T. Predicao = bit 1. T incrementa ate `11`, NT decrementa
  ate `00` (sem overflow/underflow).
- Reset: todas as entradas em `01` (fracamente nao tomado).
- Consulta: 4 portas combinacionais (`lookup_pc` -> `predict_taken`,
  `predict_state`), latencia 0. Como os 4 slots de um grupo tem PCs
  consecutivos, caem sempre em 4 entradas distintas.
- Atualizacao: ate 4 por ciclo (`update_valid/update_pc/update_taken`),
  efetiva na borda de subida. Para cada entrada as lanes sao aplicadas
  **em ordem 0 -> 3** sobre o valor corrente: duas atualizacoes do mesmo
  indice no mesmo ciclo se acumulam, nenhuma e perdida.
- Consulta e atualizacao no mesmo ciclo: a consulta ve o valor anterior
  (read-before-write).
- So recebe desvios condicionais; JAL/JALR sao filtrados pelo `branch_control`.

## 3. Branch Target Buffer (`branch_target_buffer.v`)

- Mapeamento direto, `ENTRIES` entradas (padrao 16 na CPU).
- Entrada: `valid`, `tag = PC[31:INDEX_BITS+2]` (tag completa: sem falso
  hit), `target` (32 bits) e `kind` (0 condicional, 1 JAL, 2 JALR, 3 reservado).
- Consulta: 4 portas combinacionais (`hit`, `target`, `kind`), latencia 0;
  em miss `target`/`kind` saem 0.
- Atualizacao (insercao ou troca de alvo): ate 4 por ciclo, na borda.
  Substituicao: mapeamento direto, a escrita nova expulsa a entrada do
  mesmo indice. Duas escritas no mesmo indice no mesmo ciclo: vence a lane
  mais jovem (ordem do programa).
- Reset limpa apenas os bits de validade.
- Direcao x alvo: o BTB **nao** decide se o desvio e tomado; so fornece o
  destino e o tipo. A direcao de condicionais vem do preditor.

## 4. Branch Recovery (`branch_recovery.v`)

Combinacional, para o grupo em execucao (ate 4 lanes). Por lane valida:

```
proximo previsto = predicted_taken ? predicted_target : pc + 4
proximo real     = actual_taken    ? actual_target    : pc + 4
lane_mispredict  = resolve_valid && (previsto != real)
```

- Erro de direcao: `predicted_taken != actual_taken`. Erro de destino:
  ambos tomados com alvos diferentes (tipicamente JALR).
- Vence a lane **mais antiga** com erro (`mispredict_lane`);
  `correct_pc` = proximo PC real dela.
- `kill_mask`: lanes mais jovens que ela (caminho errado).
  `commit_mask = resolve_valid & ~kill_mask`: lanes mais antigas e a
  propria lane do desvio sao preservadas.
- Instrucao que nao e desvio mas foi prevista tomada (impossivel com tag
  completa e ROM fixa, mas tratado) tambem e recuperada para `pc + 4`.

## 5. Branch Control (`branch_control.v`)

Parametros: `ENABLE` (1 = predicao dinamica, 0 = sempre not-taken, sem
treino), `BP_ENTRIES`, `BTB_ENTRIES`.

### 5.1 Sinais

| Sinal | Largura | Dir. | Significado / validade |
| --- | --- | --- | --- |
| `fetch_pc` | 32 | in | PC do slot 0 do grupo buscado (`pc`). Combinacional. |
| `fetch_valid` | 4 | in | slots existentes na ROM. |
| `buffer_empty` | 1 | in | `pipeline_registers.empty`. |
| `stall` | 1 | in | front-end retido (`pipeline_control.stall_out`). |
| `external_redirect`, `external_redirect_target` | 1, 32 | in | redirect externo/legado (porta `redirect` da CPU). |
| `fetch_valid_out` | 4 | out | `valid_in` do buffer: `fetch_valid` sem os slots apos o primeiro previsto tomado. |
| `fetch_predicted_taken` | 4 | out | one-hot do slot que encerra o grupo (0 = nenhum). |
| `fetch_predicted_target` | 128 | out | alvo do BTB por slot (0 em miss). Significativo onde `fetch_predicted_taken=1`. |
| `fetch_enable` | 1 | out | carrega o buffer e avanca o PC nesta borda. |
| `pc_load`, `pc_load_value` | 1, 32 | out | `program_counter.redirect/redirect_target`. |
| `buffer_flush` | 1 | out | limpa o buffer (redirect externo ou mispredict). |
| `exec_slot_valid`, `exec_pc`, `exec_branch_type` | 4, 128, 16 | in | slots do buffer (`decoded_valid/pcs/branch_type`). |
| `exec_predicted_taken`, `exec_predicted_target` | 4, 128 | in | previsao gravada junto do slot no fetch. |
| `resolve_valid` | 4 | in | lane `i` executou neste ciclo (`issue_valid`). |
| `resolve_taken` | 4 | in | lane `i` realmente desviou (`branch_unit`: valid && taken; 0 para nao-desvio). |
| `resolve_target` | 128 | in | alvo real da lane `i` (vale se `resolve_taken[i]`). |
| `mispredict`, `mispredict_target`, `mispredict_lane` | 1, 32, 2 | out | redirect corretivo deste ciclo. |
| `direction_error`, `target_error` | 1, 1 | out | tipo do erro vencedor (so com `mispredict`). |
| `kill_mask` | 4 | out | lanes do grupo emitido a anular (nao escrevem RF nem memoria). |
| `predictor_update`, `btb_update` | 4, 4 | out | lanes que treinaram cada tabela nesta borda (observabilidade). |

### 5.2 Previsao no fetch

Slot `i` e candidato a tomado se `fetch_valid[i]`, hit no BTB e
(`kind == condicional ? contador >= 10 : 1`). O **primeiro** candidato `k`
encerra o grupo: slots `> k` nao entram no buffer e o proximo PC de fetch e
o alvo do BTB do slot `k` (via `pc_load`), em vez de `pc + 16`. Sem
candidato: fetch sequencial. Varios desvios no grupo: so o primeiro
previsto tomado importa; desvios anteriores a ele estao previstos NT.

### 5.3 Prioridade por ciclo (da maior para a menor)

1. `reset`.
2. `external_redirect`: PC <- alvo externo, flush; resolucoes e previsoes
   do ciclo sao ignoradas (sem mispredict, sem treino, `kill_mask = 0`).
3. `mispredict`: PC <- `mispredict_target`, flush do buffer. **Vale mesmo
   com `stall = 1`** (redirect corretivo vence o stall; o
   `pipeline_control` tambem silencia o stall quando recebe esse redirect).
4. `stall`: nada e buscado, PC parado, buffer retido.
5. fetch com previsao tomada: PC <- alvo previsto.
6. fetch sequencial: PC <- PC + 16.

`fetch_enable = buffer_empty && !stall && !buffer_flush`.

### 5.4 Treino (momento e politica)

Na borda de subida do ciclo em que a lane foi resolvida:

```
aceita = resolve_valid & exec_slot_valid & commit_mask
         & !external_redirect & (!stall | mispredict)
preditor <- aceita & condicional,                  resultado real
BTB      <- aceita & (cond | JAL | JALR) & tomado,  alvo real e kind
```

- Lanes do caminho errado (`kill_mask`) nao treinam.
- Com stall e sem mispredict, o grupo fica no buffer e sera resolvido de
  novo: nao treina agora, para nao contar o mesmo desvio duas vezes.
- Desvio NT nao remove a entrada do BTB (o contador decide a direcao).
- Ate 4 atualizacoes por ciclo em cada tabela, sem perda (secoes 2 e 3).

### 5.5 Branches x jumps

| Tipo | Direcao | Alvo | Preditor | BTB |
| --- | --- | --- | --- | --- |
| BEQ..BGEU | contador de 2 bits | BTB | treinado sempre que resolvido | escrito quando tomado |
| JAL | sempre tomado se hit no BTB | BTB | nunca usado nem treinado | escrito ao executar |
| JALR | sempre tomado se hit no BTB | BTB (ultimo alvo visto) | nunca usado nem treinado | escrito ao executar; alvo diferente = erro de destino |

Em miss no BTB qualquer desvio e previsto NT; se for tomado, a recuperacao
corrige e o BTB aprende.

## 6. Integracao em `central_processing_unit.v`

Alteracao aditiva; portas antigas e comportamento antigo preservados.

- Novos parametros: `BRANCH_PREDICTION` (padrao 1), `BP_ENTRIES` (64),
  `BTB_ENTRIES` (16).
- Novas portas:
  - entradas `resolve_valid[3:0]`, `resolve_taken[3:0]`, `resolve_target[127:0]`;
  - saidas `decoded_predicted_taken[3:0]`, `decoded_predicted_target[127:0]`,
    `branch_mispredict`, `branch_mispredict_target[31:0]`, `branch_kill_mask[3:0]`.
- `valid_in` do buffer agora e `fetch_valid_out` (grupo cortado no
  primeiro desvio previsto tomado).
- Metadados por slot: um segundo `pipeline_registers` (`prediction_buffer`)
  com o mesmo `load/consume/flush/stall` do buffer de instrucoes guarda
  `predicted_taken` e `predicted_target`, entao eles ficam alinhados slot a
  slot mesmo com consumo parcial. Nenhuma alteracao em `pipeline_registers.v`.
- `program_counter` recebe `pc_load/pc_load_value` (redirect externo,
  mispredict ou alvo previsto); nenhuma alteracao em `program_counter.v`.
- `redirect/redirect_target` continuam sendo um redirect externo forcado.
  **Compatibilidade:** com `resolve_* = 0` as tabelas nunca treinam, nada
  e previsto tomado e o front-end se comporta exatamente como antes.

### Como ligar o backend (feito em `tests/branch_prediction_integration_tb.v`)

```
cpu.resolve_valid  = issue_unit.issue_valid
cpu.resolve_taken  = valid && taken de cada lane (execution_unit.lane_redirect)
cpu.resolve_target = alvo de cada lane         (execution_unit.lane_targets)
cpu.redirect       = 0 (ou um redirect externo real, p.ex. trap)
cpu.issue_count    = issue_unit.issue_count
cpu.stall          = pipeline_control.stall_out
pipeline_control.redirect        = cpu.branch_mispredict
pipeline_control.redirect_target = cpu.branch_mispredict_target
lane efetiva (memoria, write back, push do pipeline_control)
                   = execution_unit.lane_valid & ~cpu.branch_kill_mask
```

Nao ligar `execution_unit.redirect` na porta `redirect` da CPU quando a
predicao estiver ativa: isso descartaria tambem os desvios tomados
previstos corretamente.

## 7. Tratamento dos 4 slots e da ordem

- Desvio previsto tomado no slot `k` (0..3): slots `> k` nunca entram no
  buffer; o grupo seguinte e buscado no alvo.
- Consumo parcial: os slots restantes e seus metadados deslocam juntos;
  um desvio pode ser resolvido em qualquer lane do grupo emitido.
- Mispredict na lane `m`: lanes `<= m` confirmam normalmente (instrucoes
  mais antigas preservadas); lanes `> m` sao anuladas (`kill_mask`, e
  tambem `execution_unit.lane_valid` quando o desvio e tomado); o resto do
  buffer (tudo mais jovem) e limpo; o PC vai para o endereco correto.
- Como a resolucao acontece no mesmo ciclo em que o grupo sai do buffer,
  nenhuma instrucao mais jovem que um desvio nao resolvido chega a
  escrever registradores ou memoria antes dele.

## 8. Exemplo real: previsao incorreta e recuperacao

Trecho do programa de integracao (`inputs/branch_prediction_program.hex`),
segunda iteracao do laco externo. O `blt` em `0x2C` (slot 3) ja foi
aprendido como tomado; na ultima volta do laco interno ele nao e tomado.
Valores amostrados da simulacao (instancia com predicao):

| Ciclo (ns) | PC de fetch | Buffer (slot 0..) | Prev. | Emitidas | Evento |
| --- | --- | --- | --- | --- | --- |
| 175 | 0x20 | 0x20 add, 0x24 addi, 0x28 sw, 0x2C blt | slot 3 = T | 0011 | `sw` espera RAW de `x3`; o grupo foi buscado com o PC ja no alvo previsto 0x20 |
| 185 | 0x20 | 0x28 sw, 0x2C blt | lane 1 = T | 0011 | `blt` resolve NT: **erro de direcao**, `mispredict_target = 0x30`, `kill_mask = 1100`; `sw` (mais antiga) confirma; buffer limpo, PC <- 0x30 |
| 195 | 0x30 | vazio | - | - | fetch do caminho correto |
| 205 | 0x40 | 0x30 addi, 0x34 beq, 0x38 sw, 0x3C addi | nenhuma | 1111 | primeira vez do `beq` (BTB miss): previsto NT, tomado -> erro NT->T, alvo 0x40; `sw 0x38` e `addi x23` anulados (lanes efetivas 0011) |
| 215 | 0x40 | vazio | - | - | fetch em 0x40 |

Nas iteracoes seguintes o `beq` de 0x34 e previsto tomado no fetch: os slots
0x38/0x3C nem entram no buffer. O teste verifica que `M[0x104]` e `x23`
nunca sao escritos e que cada instrucao retira exatamente uma vez, na ordem
do simulador ISA de referencia.

## 9. Latencias

| Operacao | Latencia |
| --- | --- |
| Consulta preditor/BTB | 0 ciclos (combinacional, no ciclo de fetch) |
| Deteccao de mispredict | 0 ciclos (combinacional, no ciclo de execucao) |
| Redirect do PC / flush | aplicado na borda seguinte |
| Treino das tabelas | visivel a partir da borda seguinte |

## 10. Testes

```sh
sh scripts/test_benjamin.sh
```

Compila com `iverilog -g2012 -Wall`, roda com `vvp`, para no primeiro erro
(codigo de saida != 0) e grava binarios/logs em `target/benjamin/`.

| Testbench | Cobertura |
| --- | --- |
| `branch_predictor_tb` | reset, 4 estados, saturacao superior/inferior, PCs distintos, aliasing, 4 consultas, read-before-write, 4 atualizacoes paralelas, mesmo indice em varias lanes (ordem e acumulo) |
| `branch_target_buffer_tb` | reset, miss inicial, insercao, hit, troca de alvo, tag, colisao/substituicao, 4 consultas, 4 escritas, mesmo indice no mesmo ciclo |
| `branch_recovery_tb` | acertos T/NT, erro de direcao nos dois sentidos em cada lane, erro de destino, varios erros (vence o mais antigo), lanes invalidas, nao-desvio previsto tomado |
| `branch_control_tb` | previsao em cada slot, varios desvios no grupo, JAL sem contador, JALR com erro de destino, BTB hit + contador NT, treino so de lanes preservadas, stall x redirect x redirect externo, stall sem treino, `ENABLE=0` |
| `branch_prediction_integration_tb` | CPU + backend real (dependency/hazard/forwarding/issue/execution/memoria/WB/RF/pipeline_control); traco de PCs retirados e estado final contra simulador ISA; caminho errado sem efeito; PC correto apos cada mispredict; metadados de previsao alinhados ao buffer e slot previsto tomado sempre o ultimo valido; 3 instancias: com predicao, sem predicao e com stalls aleatorios |

O programa e a referencia sao gerados por
`python3 scripts/gen_branch_prediction_program.py` (montador + simulador
ISA); os arquivos gerados ficam versionados em `inputs/`, entao o teste nao
precisa de Python.

Os testes foram validados por mutacao (alteracoes propositais na RTL, como
remover o corte do grupo, trocar `pc+4`, treinar lanes mortas, ignorar a
tag, deixar o stall vencer o redirect, desalinhar os metadados): todas
detectadas por pelo menos um
testbench.

## 11. Sintese

Lint `verilator --lint-only -Wall` sem avisos nos modulos novos e nas
alteracoes do `central_processing_unit.v`. `yosys synth` generico sem
latches nem avisos (celulas genericas, nao e estimativa de area ASIC):
preditor 64 entradas ~5,0k celulas / 128 FFs; BTB 16 entradas ~8,6k
celulas / 976 FFs; recuperacao ~1,3k celulas. `librelane/config.json`
recebeu os 4 arquivos novos (o top `central_processing_unit` os
instancia). O fluxo fisico completo nao foi executado.

## 12. Limitacoes conhecidas e pendencias

1. **Sem ganho de ciclos na microarquitetura atual.** O front-end so busca
   quando o buffer esta vazio e o backend resolve desvios no mesmo ciclo
   da emissao; com isso um desvio tomado custa o mesmo com ou sem
   predicao (no teste: 101 ciclos nos dois casos; 16 x 26
   redirecionamentos). A predicao passa a render quando houver fetch
   antecipado (recarregar o buffer na mesma borda em que ele esvazia) ou
   backend com estagios entre emissao e resolucao. Nao foi alterado aqui
   porque muda o protocolo de `pipeline_registers` dos outros integrantes.
2. **Backend com resolucao atrasada.** O contrato supoe que a lane
   resolvida ainda e o slot `i` do buffer (resolucao no ciclo da emissao,
   `INFLIGHT_STAGES=0`). Se o desvio passar a ser resolvido estagios
   depois, `predicted_taken/target` e `pc` precisam viajar com a
   instrucao no pipeline (e a recuperacao deve anular tambem os estagios
   mais jovens ja ocupados); o `branch_recovery` ja e independente do
   buffer e pode ser reaproveitado.
3. **`execution_unit` nao exporta resultado por lane.** O teste de
   integracao le `lane_redirect`/`lane_targets` por referencia hierarquica.
   Pendente: adicionar portas `lane_taken[3:0]`/`lane_targets[127:0]` no
   `execution_unit` (exige ajustar `execution_unit_tb`, que usa `.*`).
4. **Nao existe top com backend em `src/`.** A integracao completa existe
   somente no testbench; quando o top for criado, seguir a secao 6.
5. **Sem pilha de enderecos de retorno (RAS).** Retornos de funcao (JALR)
   usam o ultimo alvo do BTB; chamadas de sites diferentes geram erro de
   destino.
6. **BTB de mapeamento direto pequeno.** Desvios a `16*4` bytes de
   distancia colidem (no programa de teste, `0x4C` e `0x8C`); aumentar
   `BTB_ENTRIES` reduz conflitos ao custo de area.
7. **Preditor sem historico** (bimodal puro, sem tag): padroes
   alternantes erram sempre.
8. `branch_kill_mask` e redundante com o corte do grupo no fetch e com o
   `lane_valid` do `execution_unit` no backend atual; foi mantido para que
   a anulacao nao dependa desses dois mecanismos.
9. Fora do escopo, encontrado na validacao: `scripts/test_dielson.sh`
   referencia `tests/dielson_backend_1stage_integration_tb.v`, que nao
   existe no repositorio (falha pre-existente).

## 13. Arquivos alterados fora dos modulos novos

| Arquivo | Motivo |
| --- | --- |
| `src/central_processing_unit.v` | integracao (secao 6), aditiva. |
| `tests/central_processing_unit_tb.v`, `tests/execution_integration_tb.v` | usam `.*`; receberam so a declaracao das novas portas (entradas em 0). Nenhuma verificacao foi alterada. |
| `scripts/test_execution.sh` | lista explicita de fontes do `execution_integration` passou a incluir os 4 modulos novos. |
| `librelane/config.json` | 4 arquivos novos em `VERILOG_FILES`. |
