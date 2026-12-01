# RAIN-V — CPU RV32I superescalar 4-wide integrada

Top-level: `src/central_processing_unit.v`. Emissao e aposentadoria
**in-order**, ate 4 instrucoes por ciclo em cada estagio, predicao dinamica
de desvios (preditor bimodal + BTB) com resolucao em EX.

Convencoes: vetores por lane com a lane 0 nos bits menos significativos
(`[i*32 +: 32]`, `[i*5 +: 5]`...); lane 0 = instrucao mais antiga do grupo.
Sem extensao C, sem CSR/ECALL/FENCE, sem excecoes precisas (ver Limitacoes).

## 1. Arquitetura

```text
           +--------------------------- front_end ----------------------------+
           |  program_counter --> instruction_fetch (ROM, 4 palavras/ciclo)   |
 IF        |        ^                    |                                    |
           |        |  pc_load      branch_control: branch_predictor (direcao) |
           |        +-------------- + branch_target_buffer (alvo)             |
           |                        | corta o grupo no 1o previsto tomado      |
           |                        v                                         |
 fila      |            instruction_queue (8 entradas: instr, PC, previsao)   |
           |                        |  janela = 4 mais antigas                |
 ID/IS     |               4 x instruction_decoder                            |
           +------------------------|-----------------------------------------+
                                    v
 ID/IS   dependency_checker (RAW no grupo) + register_bank (8 leituras)
         + hazard_detection_unit / forwarding_unit (escritas em voo de EX e MEM)
         + issue_unit (prefixo pronto)  -> pop da fila (issue_count)
                                    |
                           [ registrador ID/EX ]  (dados + previsao por lane)
                                    v
 EX      execution_unit: 4 x execution_lane (ALU, endereco, branch_unit)
         lane_taken/lane_target --> branch_recovery (no front_end):
             mispredict -> flush da fila e do ID/EX, PC <- correto,
             branch_kill_mask anula as lanes mais jovens do grupo
                                    |
                           [ registrador EX/MEM ]  (so lanes efetivas)
                                    v
 MEM/WB  memory_subsystem_4wide (4 LSU, RAM 4R/4W; loads combinacionais,
         stores na borda) -> writeback_unit -> register_bank (4 escritas
         na borda)          ==> APOSENTADORIA (retire_valid/retire_pc)
```

Modulos de todos os integrantes estao no caminho de producao; nenhum mock.
`pipeline_registers.v` (buffer antigo, recarga so quando vazio) foi
substituido pela `instruction_queue` no front-end e continua no repositorio
com seu teste.

### Estagios e latencias

| Estagio | Ciclo | O que acontece |
| --- | --- | --- |
| IF | t | consulta preditor/BTB; empurra ate 4 instrucoes na fila (se ha >= 4 livres) |
| fila/ID/IS | t+1 | janela decodificada, dependencias, leitura de registradores, forwarding, emissao do prefixo pronto |
| EX | t+2 | ALU, enderecos, resolucao de desvios e recuperacao |
| MEM/WB | t+3 | memoria de dados; escrita no banco e aposentadoria na borda final |

Uma instrucao independente aposenta 3 ciclos depois de entrar na fila. Uma
previsao errada custa 3 ciclos de bolha (redirect em EX -> fetch -> fila ->
emissao); um desvio tomado previsto corretamente nao custa nada.

## 2. Interfaces

### `central_processing_unit` (top)

| Porta | Larg. | Significado |
| --- | --- | --- |
| `clk`, `reset` | 1 | reset sincrono, ativo alto |
| `fetch_pc` | 32 | PC do grupo sendo buscado |
| `retire_valid` | 4 | lanes que aposentam neste ciclo (saem de MEM/WB) |
| `retire_pc` | 128 | PC de cada lane aposentada |
| `perf_*` | 32 cada | contadores (secao 9) |

Parametros: `IMEM_WORDS`, `IMEM_FILE`, `DMEM_WORDS`, `BRANCH_PREDICTION`
(1 = preditor + BTB; 0 = predicao estatica not-taken), `BP_ENTRIES`,
`BTB_ENTRIES`, `QUEUE_DEPTH`.

Memoria de instrucoes: ROM do `instruction_fetch` (Harvard). Memoria de
dados: `memory_subsystem_4wide` (`DMEM_WORDS` palavras, comeca em 0x0).

### Alteracoes de interface (todas documentadas nos cabecalhos)

| Modulo | Mudanca | Motivo |
| --- | --- | --- |
| `central_processing_unit` | virou a CPU completa (portas acima) | pedido de top-level completo |
| `front_end` (novo) | e o antigo front-end, com fila no lugar do buffer e portas `resolve_*` explicitas (`resolve_pc`, `resolve_branch_type`, `resolve_predicted_*`, `resolve_hold`), `branch_mispredict_lane`, `fetch_predicted_redirect` | fetch continuo e resolucao tardia: a previsao viaja com a instrucao ate EX |
| `instruction_queue` (novo) | FIFO 4-push/4-pop | fetch continuo com consumo parcial |
| `execution_unit` | + saidas `lane_taken[3:0]`, `lane_target[127:0]` (aditivo) | resolucao por lane sem referencia hierarquica |
| `branch_control` | `buffer_empty` -> `fetch_ready`; + `resolve_hold` | separar "fila aceita grupo" de "grupo resolvido sera reapresentado" |

Testes afetados atualizados sem perder verificacoes: `execution_unit_tb`
(+ checagens de `lane_taken/lane_target`), `execution_integration_tb` e
`branch_prediction_integration_tb` (agora instanciam `front_end`),
`branch_control_tb` (stall de fetch x `resolve_hold`), `front_end_tb` (o
antigo teste "somente front-end"; a unica expectativa alterada e o consumo
parcial, que agora e reabastecido pela fila — exatamente o comportamento
que precisava mudar — e ganhou checagens de backpressure e stall).

## 3. Fluxo das quatro lanes

- **Fetch**: grupo de 4 palavras consecutivas a partir do PC; se o slot `k`
  e o primeiro previsto tomado, os slots `> k` nao entram e o PC vai ao
  alvo previsto; senao PC + 16. A fila so aceita com >= 4 livres
  (backpressure sem caminho combinacional emissao -> fetch).
- **Janela**: as 4 entradas mais antigas da fila; podem vir de grupos de
  fetch diferentes (inclusive alvo previsto logo apos o desvio).
- **Emissao** (`issue_unit`): prefixo consecutivo da janela em que cada
  lane esta valida, sem RAW com lane mais antiga do grupo e com operandos
  resolvidos. Ilegal e consumida como no-op. A lane `i` emitida vai para a
  lane `i` do ID/EX (podem existir buracos por ilegais; a ordem por lane e
  preservada).
- **EX -> MEM/WB**: o grupo inteiro avanca um estagio por ciclo, sem stall
  depois da emissao; lanes anuladas viram bolhas.

## 4. Politicas de emissao e aposentadoria

- In-order estrito: nada e emitido fora do prefixo; nenhum grupo
  ultrapassa outro (todos tem a mesma latencia ate MEM/WB).
- Aposentadoria = saida de MEM/WB, na borda em que o banco e a RAM sao
  escritos; dentro do grupo, ordem de lane (`register_bank` e
  `memory_4wide` ja resolvem WAW/stores no mesmo ciclo por ordem de lane).
- Desvios so anulam instrucoes mais jovens: fila e janela (flush), grupo
  emitido no mesmo ciclo (ID/EX vira bolha) e lanes de maior indice do
  grupo em EX (`branch_kill_mask`). MEM/WB e sempre mais antigo e nunca e
  anulado; portanto nenhum store/escrita do caminho errado chega ao estado.

## 5. Hazards e forwarding

- **RAW no grupo**: `dependency_checker` -> a lane dependente e as seguintes
  ficam para o proximo ciclo (com o dado encaminhado de EX).
- **RAW entre grupos**: 8 fontes em voo (EX lanes 3..0, MEM/WB lanes 3..0;
  fonte 0 = mais jovem). Regra de composicao: o `forwarding_unit` prioriza
  o menor indice, entao as lanes sao entregues invertidas (lane 3 primeiro);
  e uma escrita **superada** por outra mais jovem do mesmo `rd` e retirada
  das fontes. Sem isso, um load mais jovem ainda sem dado deixaria passar o
  valor de uma escrita mais antiga (coberto pelo programa `hazards`).
- **Dado disponivel**: EX tem o resultado de ALU/JAL/LUI/AUIPC; load em EX
  ainda nao tem dado -> `hazard_detection_unit` marca pendente,
  `rs*_resolved = 0`, 1 ciclo de stall (load-use). MEM/WB tem tudo,
  inclusive o dado do load (leitura combinacional da RAM).
- **Memoria**: store em MEM escreve na borda; um load mais jovem chega a MEM
  depois. Store->load no mesmo grupo: bypass por ordem de lane da RAM.
- **x0**: nunca e fonte, nunca e escrito.
- `pipeline_control`: usado para `stall_out = stall_request && !redirect`
  (redirect corretivo silencia o stall). O rastro `inflight_*` nao e usado
  na CPU porque ID/EX e EX/MEM ja carregam rd **e dado**; ele e exercitado
  no `dielson_backend_1stage_integration_tb`.

## 6. Predicao e recuperacao

Detalhes dos quatro modulos em `docs/BRANCH_PREDICTION_CONTRACT.md`.

- O fetch consulta preditor + BTB **antes** da resolucao e ja segue o alvo
  previsto; cada entrada da fila guarda `predicted_taken/predicted_target`,
  copiados para o ID/EX.
- Em EX, `branch_recovery` compara proximo PC previsto x real por lane
  (`execution_unit.lane_taken/lane_target`). A lane mais antiga com erro
  vence: PC <- correto, flush da fila, ID/EX <- bolha, lanes mais jovens do
  grupo anuladas. Erro de direcao e de destino (JALR) sao tratados.
- Treino na borda da resolucao, so com lanes preservadas; a CPU usa
  `resolve_hold = 0` porque EX nunca para (cada desvio treina uma vez).
- JAL/JALR: sempre tomados se ha hit no BTB, sem contador.
- `BRANCH_PREDICTION = 0`: nunca preve tomado; todo desvio tomado e um
  mispredict resolvido em EX (politica explicita "not-taken").

Prioridades por ciclo: reset > mispredict (vence o stall) > stall da
janela > fetch previsto tomado > fetch sequencial. O fetch para apenas por
fila cheia ou redirect.

## 7. Stalls e flushes

| Evento | Efeito |
| --- | --- |
| RAW sem dado / load-use | `issue_unit` emite o prefixo antes da lane bloqueada; nada emitido -> `stall_request`; a fila segue enchendo ate ficar cheia |
| fila cheia | fetch parado (PC nao avanca) |
| mispredict | flush da fila e do ID/EX, `kill_mask` no grupo de EX, PC <- correto; tem prioridade sobre stall |

## 8. Exemplos ciclo a ciclo

Valores verificados por `tests/central_processing_unit_tb.v` (ciclo 0 =
primeiro apos o reset; "janela" = PCs no inicio da fila; aposentadoria =
saida de MEM/WB).

Programa: `0x00-0x0C` addi x1..x4 (independentes); `0x10 add x5,x1,x2`;
`0x14 add x6,x5,x3`; `0x18 add x7,x6,x4`; `0x1C beq x0,x0,0x24`;
`0x20 addi x8,x0,99` (caminho errado); `0x24 addi x9`; `0x28 addi x11,x0,3`;
`0x2C L: addi x10,x10,1`; `0x30 blt x10,x11,L`; `0x34 halt`.

### 8.1 Quatro instrucoes independentes e dependencia RAW

| Ciclo | Fetch | Janela | Emitidas | EX | Aposentam |
| --- | --- | --- | --- | --- | --- |
| 0 | 0x00 | vazia | - | - | - |
| 1 | 0x10 | 00 04 08 0C | 1111 | - | - |
| 2 | 0x20 | 10 14 18 1C | 0001 (14 depende de 10 no grupo) | 00..0C | - |
| 3 | 0x30 | 14 18 1C 20 | 0001 (x5 encaminhado de EX) | 10 | **00 04 08 0C (4 no mesmo ciclo)** |
| 4 | 0x30 (fila cheia) | 18 1C 20 24 | 1111 | 14 | 10 |
| 5 | 0x30 | ... | flush | 18 1C 20 24 | 14 |

### 8.2 Desvio previsto incorretamente

Ciclo 5: o `beq` (lane 1 em EX) e tomado mas foi previsto NT (BTB vazio).
`branch_mispredict = 1`, alvo 0x24, `kill_mask = 1100`: 0x20 e 0x24 desse
grupo sao anulados; fila e grupo sendo emitido sao descartados; o `beq` e
o 0x18 (mais antigos) seguem. Ciclo 6: fetch em 0x24; aposentam 18 e 1C.
0x20 **nunca** aposenta (x8 = 0). Ciclo 9: aposentam 24, 28, 2C.

### 8.3 Desvio previsto corretamente

O `blt` de 0x30 erra na 1a volta (ciclo 9, previsto NT) e treina preditor
e BTB. Ciclo 10: o fetch em 0x2C ja preve o `blt` tomado, corta o grupo
(janela do ciclo 11: `2C, 30`) e volta a buscar 0x2C; ciclo 12: a janela
contem `30, 2C, 30` — o fetch seguiu o alvo previsto sem bolha.
A 2a volta aposenta sem redirect (ciclo 14, `perf_correct_predictions`).
A saida do laco (previsto T, real NT) e recuperada no ciclo 14; o halt
aposenta no ciclo 18. Total: 17 instrucoes em 19 ciclos, 4 mispredicts.

## 9. Contadores de desempenho

Todos zerados no reset e incrementados a cada ciclo fora do reset.

| Contador | Definicao |
| --- | --- |
| `perf_cycles` | ciclos desde o reset |
| `perf_retired` | instrucoes aposentadas (lanes que saem de MEM/WB) |
| `perf_branches` | instrucoes de controle (BEQ..BGEU, JAL, JALR) resolvidas em EX e nao anuladas (todas aposentam) |
| `perf_correct_predictions` | dessas, as que nao geraram mispredict |
| `perf_mispredicts` | redirecionamentos corretivos (= flushes) |
| `perf_squashed` | instrucoes ja emitidas descartadas (lanes anuladas em EX + grupo emitido no ciclo do flush); entradas da fila descartadas nao entram |
| `perf_stall_cycles` | ciclos com janela valida e nada emitido (RAW/load-use) |
| `perf_empty_cycles` | ciclos com a janela vazia (front-end sem instrucoes: apos flush/inicio) |
| `perf_redirects` | mudancas de PC nao sequenciais: mispredicts + fetch seguindo alvo previsto |

IPC = `perf_retired / perf_cycles`. O `cpu_program_tb` confere
`perf_cycles` e `perf_retired` contra uma contagem independente feita no
testbench, congelada no ciclo em que o halt aposenta.

## 10. Resultados (sh scripts/benchmark_cpu.sh)

Todas as execucoes conferidas instrucao a instrucao contra o simulador ISA
de referencia (`scripts/gen_cpu_programs.py`), com estado final identico
nas duas configuracoes. Ciclos ate a aposentadoria do halt.

| Programa | Instr. | Ciclos sem pred. | Ciclos com pred. | IPC sem | IPC com | Ganho | Mispred. sem/com | Stalls | Ciclos 4-wide |
|---|---|---|---|---|---|---|---|---|---|
| independent | 194 | 52 | 52 | 3.73 | 3.73 | 0.0% | 1 / 1 | 0 | 48 |
| raw_chain | 131 | 132 | 132 | 0.99 | 0.99 | 0.0% | 1 / 1 | 0 | 0 |
| memory | 386 | 418 | 292 | 0.92 | 1.32 | 30.1% | 47 / 5 | 26 | 3 |
| loop | 662 | 650 | 271 | 1.02 | 2.44 | 58.3% | 160 / 8 | 0 | 78 |
| alternating | 358 | 515 | 365 | 0.70 | 0.98 | 29.1% | 128 / 68 | 0 | 1 |
| mixed | 1397 | 1776 | 1110 | 0.79 | 1.26 | 37.5% | 317 / 65 | 136 | 47 |
| hazards | 52 | 39 | 39 | 1.33 | 1.33 | 0.0% | 4 / 4 | 4 | 4 |

Leitura:
- `independent`: 48 de 52 ciclos aposentam 4 instrucoes; IPC 3,73 (o resto
  e enchimento do pipeline e o halt). Evidencia de execucao 4-wide.
- `raw_chain`: cadeia RAW pura roda a 1 instrucao/ciclo gracas ao
  forwarding de EX (sem ele cairia para ~0,5).
- Desvios previsiveis (`loop`): 160 -> 8 mispredicts e IPC 1,02 -> 2,44.
- `alternating`: o desvio interno alterna e o bimodal erra quase sempre
  (68 mispredicts); o ganho vem do desvio do laco, que e previsivel.
- Sem desvios (`independent`, `raw_chain`), as duas configuracoes empatam:
  a predicao nao altera o caminho sem desvios.

## 11. Simulacao

```sh
sh scripts/test_cpu.sh          # fila, front-end, CPU ciclo a ciclo, 7 programas x 2 configs
sh scripts/benchmark_cpu.sh     # tabela da secao 10 (target/cpu/benchmark_report.md)
python3 scripts/gen_cpu_programs.py   # so para alterar/regenerar os programas
```

Suites por integrante continuam: `test_joao.sh`, `test_execution.sh`,
`test_dielson.sh`, `test_gabriel.sh`, `test_benjamin.sh`.

## 12. Sintese

Lint `verilator --lint-only -Wall` sem avisos em `central_processing_unit.v`,
`front_end.v`, `instruction_queue.v` e `branch_*.v`. Avisos restantes sao de
modulos pre-existentes e aparecem tambem com eles isolados (p.ex.
`UNOPTFLAT` em `memory_subsystem_4wide`, larguras em `issue_unit`,
`memory_4wide`).

`yosys synth -top central_processing_unit` generico (Yosys 0.62), sem
erros; unicos avisos: `pipeline_control` converte arrays em
registradores. Celulas genericas (nao e area ASIC):

| Bloco | Celulas |
| --- | --- |
| CPU completa | ~174 000 (~12 600 flip-flops) |
| `memory_4wide` (1 KiB, 4R/4W em flip-flops) | ~82 900 (48%) |
| `register_bank` (8R/4W) | ~13 800 |
| `branch_target_buffer` (16) / `branch_predictor` (64) | ~8 600 / ~5 000 |
| `instruction_queue` (8 x 97 bits, 4 push/4 pop) | ~5 700 |
| `forwarding_unit` (8 fontes) | ~5 000 |

Com `IMEM_FILE = ""` a ROM de instrucoes e constante (NOPs) e o Yosys a
elimina; uma sintese util precisa de `IMEM_FILE` ou de uma macro de
memoria. Consequencia observada no LibreLane (Sky130, `config.json`
atual): como so ha NOPs, nenhuma instrucao escreve registrador ou memoria
e quase todo o datapath e removido por propagacao de constantes; restam
~1 445 celulas / 17 796 um2 (497 flip-flops). Esse numero NAO representa
a area da CPU.

`Checker.YosysSynthChecks` (LibreLane): a versao anterior de
`memory_4wide` lia a RAM num `always @(*)` com contadores `integer`
atribuidos so dentro de `if`; o Yosys inferia `$dlatch` para `older` e
`byte_no`, e o `byte_no` travado realimentava a propria cadeia de muxes
(32 bits x 2 lacos = 64 problemas em `pre_synth_chk.rpt`). A leitura agora
e gerada por `genvar` (cadeia de forwarding por lane, por byte, so com
`assign`): 0 problemas e o checker passa. `latch.rpt` ainda lista latches
de contadores `i` em `hazard_detection_unit` e `forwarding_unit` (mesmo
padrao, sem laco e sem carga: descartados, nao contam como problema). `librelane/config.json` lista todos os arquivos do novo top
(`pipeline_registers.v` saiu: o top nao o instancia mais); o fluxo fisico
nao foi executado.

## 13. Limitacoes conhecidas

1. **Area.** A RAM de dados (`memory_4wide`, 256 x 32 com 4 leituras e 4
   escritas) e o banco de registradores (8R/4W) sao flip-flops com muitos
   multiplexadores; a ROM de instrucoes e um array com conteudo inicial
   (`$readmemh`), adequado a simulacao/FPGA mas nao a ASIC sem uma macro de
   ROM. O fluxo LibreLane do top completo deve ser caro em area/tempo;
   reduzir `DMEM_WORDS`/`IMEM_WORDS` para experimentos fisicos.
2. **Sem excecoes precisas/traps.** Acesso de memoria invalido nao escreve
   registrador e bloqueia stores mais jovens do grupo (contrato do
   Gabriel), mas nao ha trap; ilegal vira no-op; sem ECALL/CSR. A parada
   dos programas e `jal x0, 0`.
3. **Caminho combinacional longo.** Forwarding a partir do resultado de EX
   e do dado de load em MEM alimenta a emissao no mesmo ciclo
   (RAM -> LSU -> writeback -> forwarding -> issue). Correto, mas limita a
   frequencia; o periodo de 10 ns do LibreLane nao foi verificado.
4. Fila exige 4 entradas livres para aceitar um grupo (simples, sem
   caminho combinacional), o que as vezes atrasa o fetch em 1 ciclo.
5. Predicao bimodal sem historico e sem RAS; BTB direto de 16 entradas.
6. Desvio com alvo desalinhado (JALR para endereco nao multiplo de 4) nao
   gera excecao; o fetch busca a palavra alinhada.
