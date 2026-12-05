# Traços de simulação (`videos/data/`)

Traços ciclo a ciclo **extraídos da simulação do RTL**, que os episódios
consomem. Nada aqui é escrito à mão.

| Arquivo | Programa | Ciclos | RTL | Conferido contra |
| --- | --- | --- | --- | --- |
| `t1_canonical.json` | T1, ROM de `tests/central_processing_unit_tb.v:43-56` (gravada em `program`) | 0–18 | `2d61cd6` | cronograma `at(...)` do testbench (ciclos 0–18, `--check-tb`); tabela de [reference-traces.md §1.1](../../docs/videos/reference-traces.md#11-tabela-ciclo-a-ciclo) (`tests/test_data.py`); desmontagem da ROM = tabela do programa (`tests/test_traces.py`) |
| `t1_frontend.json` | T1 (mesma ROM) + grupos `x_*` do front-end (tracer `+frontend`) | 0–18 | `2d61cd6` | grupos padrão **idênticos** a `t1_canonical.json`; `--check-tb`; estados do preditor/BTB de [reference-traces.md §1.3](../../docs/videos/reference-traces.md#13-estado-do-preditor-e-do-btb-para-o-blt-pc-0x30) e linha F do EP02 (`tests/test_ep02_data.py`) |
| `t1_decode_issue.json` | T1 (mesma ROM) + `x_*` do front-end + grupos `x_decode`/`x_issue` (tracer `+frontend +decode`) | 0–18 | `2d61cd6` | grupos padrão **idênticos** a `t1_canonical.json` e `x_*` do front-end a `t1_frontend.json`; `--check-tb`; Tabela F do EP03; o JSON é igual a uma simulação nova do RTL (`tests/test_ep03.py`); conferências do `issue_unit` no carregamento (`rainv.utils.decode_issue`) |
| `t1_execute.json` | T1 (mesma ROM) + `x_*` do front-end e de decode/issue + grupos `x_exec`/`x_recovery`/`x_mem`/`x_regs` (tracer `+frontend +decode +execute`) | 0–18 | `2d61cd6` | grupos comuns **idênticos** a `t1_decode_issue.json`; `--check-tb`; caso `kill_mask = 1100` e penalidade do EP04; o JSON é igual a uma simulação nova do RTL (`tests/test_ep04.py`); conferências de ALU, `wb_sel`, recuperação e escrita no carregamento (`rainv.utils.execute`) |
| `t1_forwarding.json` | T1 (mesma ROM) + `x_*` anteriores + grupos `x_forward`/`x_regfile`/`x_dmem` (tracer `+frontend +decode +execute +forward`) | 0–18 | `2d61cd6` | grupos comuns **idênticos** a `t1_execute.json`; `--check-tb`; forwarding de x5 (fonte 3) e x3 (fonte 5) no ciclo 3 do EP05; o JSON é igual a uma simulação nova do RTL (`tests/test_ep05.py`); fontes, superação, prioridade e banco conferidos no carregamento (`rainv.utils.forwarding`) |
| `t2_forwarding.json` | T2: programa `hazards` de `inputs/cpu/hazards.hex` (load-use, escrita superada, x0), mesmos grupos de `t1_forwarding.json` | 0–39 | `2d61cd6` | `--check-program`: PCs aposentados = `hazards.trace.hex`, banco e RAM finais = `hazards.state.hex`; caso 7 × 0x55 e stall de 1 ciclo do EP05; o JSON é igual a uma simulação nova do RTL (`tests/test_ep05.py`) |
| `t1_memory_writeback.json` | T1 (mesma ROM) + `x_*` anteriores + grupos `x_memwb`/`x_bypass`/`x_ram` (tracer `+frontend +decode +execute +forward +memory`) | 0–18 | `2d61cd6` | grupos comuns **idênticos** a `t1_forwarding.json`; `--check-tb`; aposentadoria do EP06 (17 aposentadas, 12 escritas, `perf_retired`); o JSON é igual a uma simulação nova do RTL (`tests/test_ep06.py`); LSU, cadeia de bypass, RAM ciclo a ciclo, `write_enable` e contagem conferidos no carregamento (`rainv.utils.memwb`); a RAM é zerada pelo tracer como em `tests/cpu_program_tb.v:67` (o RTL não tem reset de RAM) |
| `t2_memory_writeback.json` | T2: programa `hazards`, mesmos grupos de `t1_memory_writeback.json` | 0–39 | `2d61cd6` | grupos comuns **idênticos** a `t2_forwarding.json`; `--check-program`; `sw`/`lw` em 0x110 no ciclo 23 (bypass L1←L0) do EP06; o JSON é igual a uma simulação nova do RTL (`tests/test_ep06.py`) |
| `t4_benchmark.json` | T4: programas `independent` e `raw_chain` de `tests/cpu_program_tb.v` (`+program=<nome>`) | totais | `2d61cd6` | linha `PASS` do próprio testbench (exigida pelo extrator); `ipc` = `retired / cycles` (`tests/test_data.py`); valores de [reference-traces.md](../../docs/videos/reference-traces.md) |

## Regras

1. **Só dados gerados** por `tools/extract_trace.py` (que roda
   `tools/trace_tb.v` com o Icarus Verilog sobre `src/*.v`). Não edite os
   JSON à mão, não complete lacunas, não "arredonde" valores.
2. Cada arquivo registra em `source` o programa, o commit do RTL
   (`git log -1 -- src`), se `src/` tinha alterações (`rtl_dirty`), o
   simulador e a convenção de amostragem. Traço com `rtl_dirty: true`
   não pode ser versionado.
3. Ao mudar o RTL: regenerar, rodar os testes (`pytest`) e conferir as
   tabelas de `docs/videos/reference-traces.md`. Se divergirem, o
   documento e os roteiros precisam de revisão técnica (G2) antes do
   vídeo.
4. Novo programa: adicionar uma linha à tabela acima e um teste que o
   confira com uma fonte independente (testbench ou estado final
   esperado).

Regenerar (da raiz do repositório):

```sh
videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical \
    --cycles 19 --check-tb --out videos/data/t1_canonical.json
videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical \
    --cycles 19 --check-tb --frontend --out videos/data/t1_frontend.json
videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical \
    --cycles 19 --check-tb --frontend --decode --out videos/data/t1_decode_issue.json
videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical \
    --cycles 19 --check-tb --frontend --decode --execute --out videos/data/t1_execute.json
videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical \
    --cycles 19 --check-tb --frontend --decode --execute --forward --out videos/data/t1_forwarding.json
videos/.venv/bin/python videos/tools/extract_trace.py --program t2_hazards --hex inputs/cpu/hazards.hex \
    --cycles 40 --check-program --frontend --decode --execute --forward --out videos/data/t2_forwarding.json
videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical \
    --cycles 19 --check-tb --frontend --decode --execute --forward --memory --out videos/data/t1_memory_writeback.json
videos/.venv/bin/python videos/tools/extract_trace.py --program t2_hazards --hex inputs/cpu/hazards.hex \
    --cycles 40 --check-program --frontend --decode --execute --forward --memory --out videos/data/t2_memory_writeback.json
videos/.venv/bin/python videos/tools/extract_benchmark.py --out videos/data/t4_benchmark.json
```

`t4_benchmark.json` usa o formato `rainv-benchmark` v1: `source` (mesma
proveniência) e `programs.<nome>.<configuração>` com os campos da linha
`RESULT` do testbench (`cycles`, `retired`, `ipc` como texto, `branches`,
`mispredicts`, …); `predicao` = configuração padrão
(`BRANCH_PREDICTION=1`), `sem_predicao` = `BRANCH_PREDICTION=0`.

## Formato `rainv-trace`, versão 1

```jsonc
{
  "format": "rainv-trace",
  "format_version": 1,
  "source": {                 // obrigatório: proveniência
    "program": "t1_canonical",
    "program_source": "...",  // caminho do .hex ou do testbench de origem
    "rtl_commit": "2d61cd6",
    "rtl_dirty": false,
    "simulator": "Icarus Verilog version 12.0 ...",
    "generator": "videos/tools/extract_trace.py + videos/tools/trace_tb.v",
    "sampling": "borda de descida; ciclo 0 = primeiro ciclo após o reset"
  },
  "program": [                // opcional: palavras da ROM (rom[0..63] do fetch)
    {"pc": 0, "word": 1048723}, ...
  ],
  "cycles": [                 // contíguos e crescentes
    {"cycle": 0, "fetch": {...}, "queue": {...}, ...}
  ]
}
```

### Convenções

| Item | Regra |
| --- | --- |
| Ciclo | inteiro ≥ 0; ciclo 0 = primeiro ciclo após o reset; valores amostrados na borda de **descida** (meio do ciclo), como `tests/central_processing_unit_tb.v` |
| Lanes | todo array de 4 itens é indexado pela lane: `[L0, L1, L2, L3]`, L0 = mais antiga. **Atenção:** nos documentos as máscaras são escritas com a lane 3 à esquerda (`1110` = L1–L3). Use `rainv.trace.mask_str()` para exibir |
| PC / endereço | inteiro sem sinal, em **bytes** (`16` = `0x10`) |
| Dados / resultados | inteiro sem sinal de 32 bits (complemento de 2 não é desfeito) |
| Registrador | número 0–31 (`5` = `x5`) |
| Campo **ausente** | o sinal não foi extraído neste traço (consultar → `MISSING`) |
| `null` | o sinal foi extraído, mas era X/Z na simulação |
| `0` / `false` | valor zero real |
| Valor de lane inválida | mantido como no RTL (ex.: `ex.pc` de uma lane com `ex.valid = false` é o conteúdo antigo do registrador). Sempre consultar o `valid` correspondente; não reinterpretar |

### Grupos e campos

Todos os grupos são opcionais por ciclo; campos desconhecidos são erro de
validação. Extensões de um episódio usam grupos com prefixo `x_`.

| Grupo.campo | Tipo | Sinal RTL (`dut.`…) | Requisito do G3 |
| --- | --- | --- | --- |
| `fetch.pc` | u32 | `fetch_pc` | PC |
| `fetch.enable` | bool | `fe.fetch_enable` (o grupo entra na fila) | instruções por estágio |
| `fetch.predicted_taken` | lanes bool | `fe.fetch_predicted_taken` | branches |
| `queue.occupancy` | 0–8 | `fe.queue.occupancy` | ocupação da fila |
| `window.valid`, `window.pc` | lanes | `decoded_valid`, `decoded_pcs` (4 entradas mais antigas da fila) | instruções por estágio |
| `issue.raw_group` | lanes bool | `raw_group` | dependências |
| `issue.valid` | lanes bool | `issue_valid` | emissão |
| `issue.stall` | bool | `stall` | stalls |
| `forward.source` | 0–255 | `forward_source` (8 bits crus; significado em [hazards-forwarding.md](../../docs/architecture/hazards-forwarding.md)) | forwarding |
| `ex.valid`, `ex.pc`, `ex.result`, `ex.taken` | lanes | `ex_valid`, `ex_pc`, `ex_result`, `ex_lane_taken` | instruções por estágio, branches |
| `branch.mispredict`, `branch.target` | bool, u32 | `mispredict`, `mispredict_target` | branches, flushes |
| `branch.kill_mask` | lanes bool | `kill_mask` | flushes |
| `mem.valid`, `mem.pc` | lanes | `mem_valid`, `mem_pc` | instruções por estágio |
| `wb.write_enable`, `wb.rd`, `wb.data` | lanes | `wb_write_enable`, `wb_write_address`, `wb_write_data` | escritas em registradores (gravadas na borda que **encerra** o ciclo) |
| `retire.valid`, `retire.pc` | lanes | `retire_valid`, `retire_pc` (= `mem_valid`, `mem_pc`) | aposentadoria |
| `memory_access.*` | lanes (`valid`, `write`, `address`, `byte_enable`, `data`) | **reservado — ainda não extraído** | acessos à memória (EP06) |

Validação: `rainv.trace.validate(doc)` devolve a lista de erros;
`rainv.trace.Trace(doc)` recusa documentos inválidos e oferece
`.cycle(n)` e `.get(n, "grupo.campo")` (→ valor, `None` = X/Z, ou
`MISSING`).

### Extensões do front-end (`--frontend`, EP02)

Lidas por hierarquia no mesmo instante (borda de descida) pela linha "X" do
tracer; nenhum sinal é forçado e `src/` não muda. Registradores largos são
impressos em binário (um dígito hexadecimal que mistura bits conhecidos e X
sairia todo X). **Tabelas e ponteiros** mostram o estado **durante** o ciclo;
`push_amount`, `pop_amount` e `x_train` dizem o que a borda que **encerra** o
ciclo vai gravar (o efeito aparece no ciclo seguinte).

| Grupo.campo | Tipo | Sinal RTL (`dut.fe.`…) |
| --- | --- | --- |
| `x_fetch.slot_valid` | lanes bool | `fetched_valid` (slot existe na ROM) |
| `x_fetch.btb_hit`, `.btb_target`, `.btb_kind` | lanes | `branch_ctrl.btb_hit`, `btb_target` (0 em falha), `btb_kind` (0 cond., 1 JAL, 2 JALR) |
| `x_fetch.counter_taken` | lanes bool | `branch_ctrl.bp_taken` (bit 1 do contador consultado) |
| `x_fetch.slot_taken`, `.first_taken`, `.keep` | lanes bool | `branch_ctrl.slot_taken`, `first_taken`, `keep_slots` |
| `x_fetch.push` | lanes bool | `predicted_valid & {4{fetch_enable}}` (= `push_valid` da fila) |
| `x_fetch.pc_load`, `.pc_load_value`, `.predicted_target` | bool, u32, u32 | `pc_load`, `pc_load_value`, `branch_ctrl.predicted_fetch_target` |
| `x_queue.head`, `.tail` | 0–7 | `queue.head`, `queue.tail` (índices físicos do buffer circular) |
| `x_queue.can_push`, `.push_amount`, `.pop_amount`, `.flush` | bool, 0–4, 0–4, bool | `queue.can_push`, `push_amount`, `pop_amount`, `flush` |
| `x_queue.entries[k]` | 8 × {`word`, `pc`, `predicted_taken`, `predicted_target`} | `queue.storage[k*97 +: 97]`; **inclui conteúdo velho**: a entrada só é válida se estiver entre `head` e `head + occupancy − 1` (módulo 8) |
| `x_train.predictor_update`, `.btb_update` | lanes bool | `branch_ctrl.bp_update_valid`, `btb_update_valid` |
| `x_train.pc`, `.taken`, `.target`, `.kind` | lanes | `branch_ctrl.exec_pc`, `resolve_taken`, `resolve_target`, `btb_update_kind` (valem só nas lanes com update) |
| `x_predictor.counters[e]` | 64 × 0–3 | `branch_ctrl.predictor.counters[e*2 +: 2]` (índice = `PC[7:2]`) |
| `x_btb.valid[e]`, `.tag[e]`, `.target[e]`, `.kind[e]` | 16 × … | `branch_ctrl.btb.entry_valid/entry_tag/entry_target/entry_kind` (índice = `PC[5:2]`, tag = `PC[31:6]`; campos de entrada nunca escrita são `null`) |

### Extensões de decode/issue (`--decode`, EP03)

Linha "D" do tracer (`+decode`), lida por hierarquia na mesma borda de
descida; nenhum sinal é forçado e `src/` não muda. Os arquivos sem
`--decode` saem byte a byte iguais aos anteriores. Listas por lane
`[L0, L1, L2, L3]` (L0 = mais antiga, a cabeça da fila).

| Grupo.campo | Tipo | Sinal RTL (`dut.`…) |
| --- | --- | --- |
| `x_decode.word` | lanes u32 | `decoded_instructions` (a janela = 4 entradas a partir de `head`) |
| `x_decode.rs1`, `.rs2`, `.rd` | lanes 0–31 | `decoded_rs1`, `decoded_rs2`, `decoded_rd` (campos da palavra, mesmo quando não usados) |
| `x_decode.uses_rs1`, `.uses_rs2`, `.reg_write`, `.illegal` | lanes bool | `decoded_uses_rs1/2`, `decoded_reg_write`, `decoded_illegal` |
| `x_issue.rs1_resolved`, `.rs2_resolved` | lanes bool | `rs1_resolved`, `rs2_resolved` (operando disponível: banco ou encaminhamento) |
| `x_issue.pending_block` | lanes bool | `issue.pending_block` = `~rs1_resolved \| ~rs2_resolved` |
| `x_issue.consumed` | lanes bool | `issue.consumed` (a cadeia do prefixo, `issue_unit.v:24-30`) |
| `x_issue.count` | 0–4 | `issue_count` |
| `x_issue.waw` | lanes bool | `dependencies.waw_bits` (registrado; o EP03 não usa) |

`rainv.utils.decode_issue.DecodeIssueTrace` confere em cada ciclo: as
comparações `j < l` recalculadas pela fórmula de `dependency_checker.v`
têm OU igual a `issue.raw_group`; o prefixo das candidatas prontas é igual
a `x_issue.consumed`; `consumed & ~illegal` é igual a `issue.valid`; a
soma é `x_issue.count`; a palavra decodificada é a da ROM.

### Extensões de execute (`--execute`, EP04)

Linha "E" do tracer (`+execute`), lida por hierarquia na mesma borda de
descida; nenhum sinal é forçado e `src/` não muda. Os arquivos sem
`--execute` saem byte a byte iguais aos anteriores. Listas por lane
`[L0, L1, L2, L3]` (L0 = mais antiga).

| Grupo.campo | Tipo | Sinal RTL (`dut.`…) |
| --- | --- | --- |
| `x_exec.instruction` | lanes u32 | `ex_instruction` (registrador ID/EX) |
| `x_exec.alu_op`, `.wb_sel`, `.branch_type` | lanes int | `ex_alu_op` (0 ADD … 13 MULHU), `ex_wb_sel` (2 = PC+4, 3 = imediato), `ex_branch_type` (1 BEQ … 8 JALR) |
| `x_exec.immediate`, `.rs1_value`, `.rs2_value` | lanes u32 | `ex_immediate`, `ex_rs1_value`, `ex_rs2_value` |
| `x_exec.rd`, `.reg_write` | lanes | `ex_rd`, `ex_reg_write` |
| `x_exec.predicted_taken`, `.predicted_target` | lanes | `ex_predicted_taken`, `ex_predicted_target` (a previsão do Fetch, levada pela fila) |
| `x_exec.operand_a`, `.operand_b`, `.alu_result` | lanes u32 | `execution.LANE[i].lane.operand_a/operand_b/alu_result` |
| `x_exec.target` | lanes u32 | `ex_lane_target` (alvo calculado pela branch unit) |
| `x_exec.effective` | lanes bool | `ex_effective` = `ex_valid & ~kill_mask` (`central_processing_unit.v:252`) |
| `x_recovery.lane_mispredict`, `.commit_mask` | lanes bool | `fe.branch_ctrl.recovery.lane_mispredict`, `.commit_mask` |
| `x_recovery.mispredict_lane`, `.correct_pc`, `.direction_error` | int / u32 / bool | `recovery.mispredict_lane`, `.correct_pc`, `.direction_error` |
| `x_mem.rd`, `.reg_write`, `.result` | lanes | `mem_rd`, `mem_reg_write`, `mem_result` (registrador EX/Mem) |
| `x_regs` | 16 × u32 | `registers.registers[0..15]` (estado do banco no ciclo) |

`rainv.utils.execute.ExecuteTrace` confere em cada ciclo: a ALU
recalculada (14 operações) é igual a `alu_result`; `ex.result` é a
seleção por `wb_sel`; `lane_mispredict` recalculado da previsão e do
resultado real; `mispredict`; `kill_mask` = lanes mais jovens que um erro;
`effective` = `valid & ~kill`; lane vencedora e PC correto;
`mem.valid` do ciclo seguinte = `effective`; nenhuma escrita sem lane válida.
