# Referência do RTL

Índice verificável de módulos, sinais, testes e divergências. Linhas
referem-se ao commit `2d61cd6` (branch `dev`). O commit seguinte,
`14a5ab7`, só adiciona documentação: `git diff 2d61cd6 14a5ab7 -- src tests
scripts inputs` é vazio, então as linhas valem também nele (conferido na
auditoria [AUDIT_G1_G2.md](../AUDIT_G1_G2.md)). Ao citar linhas em roteiros,
confira-as novamente se o RTL mudar.

## 1. Hierarquia de instâncias da CPU

```text
central_processing_unit                         src/central_processing_unit.v
├── fe : front_end                              src/front_end.v
│   ├── pc_unit : program_counter               src/program_counter.v
│   ├── fetch_unit : instruction_fetch          src/instruction_fetch.v      (ROM: fe.fetch_unit.rom)
│   ├── branch_ctrl : branch_control            src/branch_control.v
│   │   ├── predictor : branch_predictor        src/branch_predictor.v
│   │   ├── btb : branch_target_buffer          src/branch_target_buffer.v
│   │   └── recovery : branch_recovery          src/branch_recovery.v
│   ├── queue : instruction_queue               src/instruction_queue.v
│   └── DECODE[0..3].decoder : instruction_decoder   src/instruction_decoder.v
│       └── imm_gen : immediate_generator       src/immediate_generator.v
├── dependencies : dependency_checker           src/dependency_checker.v
├── hazards : hazard_detection_unit             src/hazard_detection_unit.v
├── registers : register_bank                   src/register_bank.v          (estado: registers.registers[])
├── forwarding : forwarding_unit                src/forwarding_unit.v
├── issue : issue_unit                          src/issue_unit.v
├── control : pipeline_control                  src/pipeline_control.v       (INFLIGHT_STAGES = 0)
├── execution : execution_unit                  src/execution_unit.v
│   └── LANE[0..3].lane : execution_lane        src/execution_lane.v
│       ├── operands : operand_selection        src/operand_selection.v
│       ├── alu : arithmetic_logic_unit         src/arithmetic_logic_unit.v
│       └── branch : branch_unit                src/branch_unit.v
├── memory : memory_subsystem_4wide             src/memory_subsystem_4wide.v
│   ├── LANE[0..3].lsu : load_store_unit        src/load_store_unit.v
│   ├── arbiter : memory_arbiter                src/memory_arbiter.v
│   └── ram : memory_4wide                      src/memory_4wide.v           (dados: memory.ram.mem[])
└── writeback : writeback_unit                  src/writeback_unit.v
```

Módulos **no repositório mas fora da CPU** (mantidos com seus testes):
`pipeline_registers.v` (buffer antigo, substituído pela fila),
`memory.v` (RAM legada 1 porta), `memory_byte_enabled.v` (RAM 1 porta com
byte enable). Não devem aparecer nos vídeos como parte do RAIN-V atual.

## 2. Índice de módulos

| Módulo | Estágio | Papel | Linhas-chave | Teste unitário | Suíte |
| --- | --- | --- | --- | --- | --- |
| `central_processing_unit` | todos | top, registradores ID/EX e EX/MEM, fontes de forwarding, contadores | 139–163, 216–271, 293–336 | `central_processing_unit_tb`, `cpu_program_tb` | `test_cpu.sh` |
| `front_end` | IF | PC, ROM, predição, fila, janela, decoders | 80–153 | `front_end_tb` | `test_cpu.sh` |
| `program_counter` | IF | PC com redirect e +16 | 10–14 | `program_counter_tb` | `test_joao.sh` |
| `instruction_fetch` | IF | ROM 4 leituras combinacionais | 22–31 | `instruction_fetch_tb` | `test_joao.sh` |
| `branch_control` | IF/EX | previsão no fetch, recuperação, treino | 131–218 | `branch_control_tb` | `test_benjamin.sh` |
| `branch_predictor` | IF | 64 contadores de 2 bits | 50–97 | `branch_predictor_tb` | `test_benjamin.sh` |
| `branch_target_buffer` | IF | 16 entradas, tag completa | 59–116 | `branch_target_buffer_tb` | `test_benjamin.sh` |
| `branch_recovery` | EX | detecção de erro e `kill_mask` | 41–73 | `branch_recovery_tb` | `test_benjamin.sh` |
| `instruction_queue` | IF→ID | FIFO 8 × 97 bits, 4 push/4 pop | 38–84 | `instruction_queue_tb` | `test_cpu.sh` |
| `instruction_decoder` | ID | controles RV32I + MUL | 25–98 | `instruction_decoder_tb` | `test_joao.sh` |
| `immediate_generator` | ID | imediatos I/S/B/U/J | 7–20 | `immediate_generator_tb` | `test_joao.sh` |
| `dependency_checker` | ID/IS | RAW/WAW no grupo | 22–34 | `dependency_checker_tb` | `test_dielson.sh` |
| `register_bank` | ID/WB | 8R/4W, x0 = 0 | 23–45 | `register_bank_tb` | `test_gabriel.sh` |
| `hazard_detection_unit` | IS | lanes × fontes pendentes | 24–47 | `hazard_detection_unit_tb` | `test_dielson.sh` |
| `forwarding_unit` | IS | bypass com prioridade por idade | 27–52 | `forwarding_unit_tb` | `test_dielson.sh` |
| `issue_unit` | IS | prefixo pronto, stall_request | 21–39 | `issue_unit_tb` | `test_dielson.sh` |
| `pipeline_control` | IS | `stall_out` | 68 | `pipeline_control_tb` | `test_dielson.sh` |
| `execution_unit` | EX | 4 lanes, `lane_taken/target` | 47–84 | `execution_unit_tb` | `test_execution.sh` |
| `execution_lane` | EX | operandos, ALU, branch, mux de resultado | 36–76 | `execution_lane_tb` | `test_execution.sh` |
| `operand_selection` | EX | mux de operandos | 20–23 | `operand_selection_tb` | `test_execution.sh` |
| `arithmetic_logic_unit` | EX | 14 operações | 73–282 | `arithmetic_logic_unit_tb` | `test_execution.sh` |
| `branch_unit` | EX | condição e alvo | 30–54 | `branch_unit_tb` | `test_execution.sh` |
| `memory_subsystem_4wide` | MEM | 4 LSU + RAM | 44–100 | `memory_subsystem_4wide_tb` | `test_gabriel.sh` |
| `load_store_unit` | MEM | formatação e alinhamento | 27–85 | `load_store_unit_tb` | `test_gabriel.sh` |
| `memory_arbiter` | MEM | distribuidor 4→4 | 26–33 | `memory_arbiter_tb` | `test_gabriel.sh` |
| `memory_4wide` | MEM | RAM 4R/4W com bypass por lane | 36–85 | `memory_4wide_tb`, `memory_4wide_random_tb` | `test_gabriel.sh` |
| `writeback_unit` | WB | seleção e write enable | 25–40 | `writeback_unit_tb` | `test_gabriel.sh` |

Testes de integração: `execution_integration_tb`, `branch_prediction_integration_tb`,
`dielson_backend_1stage_integration_tb`, `gabriel_integration_tb`.

## 3. Glossário de sinais usados nos vídeos

Caminhos hierárquicos a partir do `dut` (`central_processing_unit`).

| Sinal | Largura | Estágio | Significado |
| --- | --- | --- | --- |
| `fetch_pc` | 32 | IF | PC do grupo buscado |
| `fe.fetch_enable` | 1 | IF | o grupo deste ciclo entra na fila |
| `fe.predicted_valid` | 4 | IF | slots mantidos após o corte da previsão |
| `fe.fetch_predicted_taken` | 4 | IF | one-hot do slot previsto tomado |
| `fe.pc_load`, `fe.pc_load_value` | 1, 32 | IF | PC vai para alvo (previsto ou correto) |
| `fe.queue.occupancy` | 4 | fila | entradas ocupadas (0–8) |
| `decoded_valid`, `decoded_pcs`, `decoded_instructions` | 4, 128, 128 | janela | as 4 entradas mais antigas |
| `raw_group` | 4 | IS | RAW dentro do grupo |
| `pending_rs1`, `pending_rs2` | 4 | IS | operando depende de escrita em voo |
| `forward_source` | 8 | IS | fontes em voo que têm dado e não foram superadas |
| `forwarding.hit_rs1`, `forwarding.hit_rs2` | 4 | IS | operando foi encaminhado |
| `rs1_resolved`, `rs2_resolved` | 4 | IS | operando pronto |
| `issue_valid`, `issue_count` | 4, 3 | IS | lanes emitidas / consumo da fila |
| `stall_request`, `stall` | 1 | IS | nada emitido com janela válida |
| `ex_valid`, `ex_pc`, `ex_result` | 4, 128, 128 | EX | conteúdo e resultado de EX |
| `ex_lane_taken`, `ex_lane_target` | 4, 128 | EX | resolução real de desvios |
| `mispredict`, `mispredict_target`, `mispredict_lane` | 1, 32, 2 | EX | recuperação |
| `kill_mask` | 4 | EX | lanes mais jovens anuladas |
| `mem_valid` (= `retire_valid`), `mem_pc` | 4, 128 | MEM/WB | instruções que aposentam |
| `wb_write_enable`, `wb_write_address`, `wb_write_data` | 4, 20, 128 | WB | escritas no banco |

## 4. Divergências entre documentação, comentários e RTL

Nenhuma divergência afeta o comportamento verificado pelos testes; todas
são textos desatualizados ou incorretos. **O RTL não foi alterado.** Os
vídeos seguem o RTL.

| # | Onde | Texto | Comportamento real (RTL) |
| --- | --- | --- | --- |
| D1 | `docs/GABRIEL_BACKEND_CONTRACT.md`, "Base e compatibilidade" | `central_processing_unit.v` é "somente front-end"; não há pipeline EX/MEM/WB | A CPU completa existe; o front-end virou `front_end.v` |
| D2 | `docs/GABRIEL_BACKEND_CONTRACT.md`, "Testes" | Icarus não disponível; não afirmar PASS | `sh scripts/test_gabriel.sh` executado nesta análise: termina com código 0 |
| D3 | `src/branch_control.v`, cabeçalho (l. 4) | liga ao "buffer de instruções (pipeline_registers)" | o destino é a `instruction_queue` |
| D4 | `src/branch_unit.v`, cabeçalho (l. 1–3) | front-end busca sempre em sequência; todo desvio tomado gera redirect | na CPU há predição; `redirect` da branch unit fica desconectado e a `branch_recovery` decide |
| D5 | `src/issue_unit.v`, cabeçalho (l. 6–7) | "Branch + jovens no grupo: execution_unit anula as jovens" | quem anula é `branch_recovery` via `kill_mask` |
| D6 | `src/hazard_detection_unit.v`, cabeçalho (l. 3) | fontes vêm do rastro `inflight_*` da `pipeline_control` | fontes vêm de ID/EX e da saída do writeback (`central_processing_unit.v` 139–150) |
| D7 | `src/pipeline_control.v`, cabeçalho (l. 4–5) | lanes jovens anuladas saem da `execution_unit` (`lane_valid`) | anulação via `kill_mask` |
| D8 | `src/operand_selection.v`, cabeçalho (l. 3–4) | "Enquanto não houver forwarding" | o forwarding existe, mas ocorre antes do ID/EX |
| D9 | `docs/CPU_INTEGRATION.md` (título) e cabeçalho do decoder (l. 1) | "RV32I" | o decoder também aceita `MUL/MULH/MULHSU/MULHU` (M parcial, sem DIV/REM); o próprio cabeçalho do decoder menciona "MUL=10..13 (M parcial)" na l. 3, mas o título do contrato não |
| D10 | `docs/CPU_INTEGRATION.md` §8.1, ciclo 3 | coluna Fetch "0x30", com "(fila cheia)" só no ciclo 4 | no ciclo 3 o fetch **já** está parado (`fetch_enable = 0`, ocupação 7) |
| D11 | `ideas/` (ignorado pelo Git) | menciona TL-Verilog | o RTL é Verilog-2005/SystemVerilog simples (`iverilog -g2012`) |
| D12 | `docs/CPU_INTEGRATION.md` §13, item 6 | "Desvio com alvo desalinhado (JALR para endereço não múltiplo de 4) não gera exceção; o fetch busca a palavra alinhada." | não há realinhamento: com `pc[1:0] != 0`, `instruction_fetch` devolve `valid = 0000` e o fetch nunca mais entrega instruções (simulado na auditoria; ver [fetch.md §6](fetch.md#6-particularidades-e-limitações)) |
| D13 | `docs/CPU_INTEGRATION.md` §1 | "Uma previsão errada custa 3 ciclos de bolha" | a instrução correta chega a EX 3 ciclos depois do desvio; EX fica vazio por 2 ciclos (programa canônico: mispredict em 5/9/14, EX vazio em 6–7/10–11/15–16) — ver [pipeline.md §4](pipeline.md#4-latências) |

## 5. Saídas de módulos deixadas desconectadas na CPU

`execution_unit.lane_valid/redirect/redirect_target/target_misaligned`,
`dependency_checker.waw_dependency`, `hazard_detection_unit.*_mask` e
`pending_waw`, `forwarding_unit.rs*_forwarded` (os sinais internos
`hit_rs*` existem), `issue_unit.consumed`,
`memory_subsystem_4wide.request_grant/memory_valid/load_valid`,
`pipeline_control.redirect_out/inflight_*`, `branch_control.direction_error/
target_error/predictor_update/btb_update`. **Não representar nos vídeos
como caminhos ativos.**
