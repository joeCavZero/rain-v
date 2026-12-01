/* CPU RISC-V RV32I superescalar 4-wide, emissao e aposentadoria in-order.
 * Contrato completo: docs/CPU_INTEGRATION.md.
 *
 *  IF   front_end: PC, ROM 4-wide, preditor + BTB, fila de instrucoes
 *  ID/IS janela de 4 da fila: decode, dependency_checker (RAW no grupo),
 *       leitura do register_bank, hazard_detection_unit + forwarding_unit
 *       (escritas em voo em EX e MEM), issue_unit (prefixo pronto)
 *  EX   registrador ID/EX -> execution_unit (ALU, endereco, desvios).
 *       Desvios resolvidos AQUI (branch_control/branch_recovery do
 *       front_end): mispredict limpa fila + ID/EX e anula as lanes mais
 *       jovens do proprio grupo (branch_kill_mask)
 *  MEM/WB registrador EX/MEM -> memory_subsystem_4wide (loads
 *       combinacionais, stores na borda) -> writeback_unit -> register_bank
 *       (escrita na borda). A instrucao APOSENTA ao sair deste estagio.
 *
 * Ordem: a emissao e in-order (prefixo da janela) e todo grupo percorre
 * EX e MEM/WB em lockstep, um estagio por ciclo, sem stall apos a emissao;
 * logo a aposentadoria e in-order e um grupo mais antigo nunca e
 * ultrapassado. Desvio so anula instrucoes MAIS JOVENS (fila, ID/EX
 * seguinte e lanes de maior indice do mesmo grupo); MEM/WB e sempre mais
 * antigo e nunca e anulado.
 *
 * retire_*: instrucoes que aposentam neste ciclo (lane 0 = mais antiga).
 * perf_*: contadores de desempenho desde o reset (secao "Contadores" do
 * documento).
 */
module central_processing_unit #(
    parameter IMEM_WORDS=256,
    parameter IMEM_FILE="",
    parameter DMEM_WORDS=256,
    parameter BRANCH_PREDICTION=1,
    parameter BP_ENTRIES=64,
    parameter BTB_ENTRIES=16,
    parameter QUEUE_DEPTH=8
) (
    input  wire         clk,
    input  wire         reset,
    output wire [31:0]  fetch_pc,
    output wire [3:0]   retire_valid,
    output wire [127:0] retire_pc,
    output reg  [31:0]  perf_cycles,
    output reg  [31:0]  perf_retired,
    output reg  [31:0]  perf_branches,
    output reg  [31:0]  perf_correct_predictions,
    output reg  [31:0]  perf_mispredicts,
    output reg  [31:0]  perf_squashed,
    output reg  [31:0]  perf_stall_cycles,
    output reg  [31:0]  perf_empty_cycles,
    output reg  [31:0]  perf_redirects
);
    genvar g;

    // ============================ IF + janela ============================
    wire [127:0] decoded_instructions, decoded_pcs, decoded_immediate;
    wire [3:0] decoded_valid, decoded_uses_rs1, decoded_uses_rs2, decoded_reg_write;
    wire [3:0] decoded_mem_read, decoded_mem_write, decoded_alu_src_imm, decoded_illegal;
    wire [19:0] decoded_rs1, decoded_rs2, decoded_rd, decoded_alu_op;
    wire [7:0] decoded_wb_sel;
    wire [15:0] decoded_branch_type;
    wire [3:0] decoded_predicted_taken;
    wire [127:0] decoded_predicted_target;

    wire stall;
    wire [2:0] issue_count;
    wire mispredict;
    wire [31:0] mispredict_target;
    wire [1:0] mispredict_lane;
    wire [3:0] kill_mask;
    wire fetch_predicted_redirect;

    // Registrador ID/EX (lane i = slot i da janela emitida).
    reg [3:0]   ex_valid;
    reg [127:0] ex_pc, ex_instruction, ex_immediate, ex_rs1_value, ex_rs2_value;
    reg [127:0] ex_predicted_target;
    reg [19:0]  ex_alu_op, ex_rd;
    reg [3:0]   ex_alu_src_imm, ex_uses_rs1, ex_reg_write, ex_mem_read, ex_mem_write;
    reg [3:0]   ex_predicted_taken;
    reg [7:0]   ex_wb_sel;
    reg [15:0]  ex_branch_type;
    wire [127:0] ex_result, ex_store_data, ex_lane_target;
    wire [3:0]   ex_lane_taken;

    front_end #(
        .IMEM_WORDS(IMEM_WORDS), .IMEM_FILE(IMEM_FILE),
        .BRANCH_PREDICTION(BRANCH_PREDICTION), .BP_ENTRIES(BP_ENTRIES),
        .BTB_ENTRIES(BTB_ENTRIES), .QUEUE_DEPTH(QUEUE_DEPTH)
    ) fe (
        .clk(clk), .reset(reset), .stall(stall),
        .redirect(1'b0), .redirect_target(32'b0), .issue_count(issue_count),
        .pc(fetch_pc),
        .decoded_instructions(decoded_instructions), .decoded_pcs(decoded_pcs),
        .decoded_valid(decoded_valid), .decoded_rs1(decoded_rs1), .decoded_rs2(decoded_rs2),
        .decoded_rd(decoded_rd), .decoded_alu_op(decoded_alu_op),
        .decoded_immediate(decoded_immediate), .decoded_uses_rs1(decoded_uses_rs1),
        .decoded_uses_rs2(decoded_uses_rs2), .decoded_reg_write(decoded_reg_write),
        .decoded_mem_read(decoded_mem_read), .decoded_mem_write(decoded_mem_write),
        .decoded_alu_src_imm(decoded_alu_src_imm), .decoded_illegal(decoded_illegal),
        .decoded_wb_sel(decoded_wb_sel), .decoded_branch_type(decoded_branch_type),
        .decoded_predicted_taken(decoded_predicted_taken),
        .decoded_predicted_target(decoded_predicted_target),
        // resolucao em EX (um ciclo depois da emissao)
        .resolve_valid(ex_valid), .resolve_pc(ex_pc),
        .resolve_branch_type(ex_branch_type),
        .resolve_predicted_taken(ex_predicted_taken),
        .resolve_predicted_target(ex_predicted_target),
        .resolve_taken(ex_lane_taken), .resolve_target(ex_lane_target),
        .resolve_hold(1'b0),
        .branch_mispredict(mispredict), .branch_mispredict_target(mispredict_target),
        .branch_mispredict_lane(mispredict_lane), .branch_kill_mask(kill_mask),
        .fetch_predicted_redirect(fetch_predicted_redirect));

    // ============================ ID/IS ============================
    wire [3:0] raw_group;
    /* verilator lint_off PINCONNECTEMPTY */
    dependency_checker dependencies (
        .valid(decoded_valid), .uses_rs1(decoded_uses_rs1), .uses_rs2(decoded_uses_rs2),
        .reg_write(decoded_reg_write), .rs1(decoded_rs1), .rs2(decoded_rs2),
        .rd(decoded_rd), .raw_dependency(raw_group), .waw_dependency());
    /* verilator lint_on PINCONNECTEMPTY */

    // Escritas em voo, fonte 0 = mais jovem: 0..3 = EX lanes 3..0,
    // 4..7 = MEM/WB lanes 3..0. Uma fonte e "superada" quando uma fonte
    // mais jovem escreve o mesmo rd: so a escrita mais jovem de cada
    // registrador conta (evita encaminhar um valor antigo quando a escrita
    // mais nova, p.ex. um load em EX, ainda nao tem dado).
    reg  [3:0]   mem_valid;
    reg  [127:0] mem_pc, mem_result, mem_store_data;
    reg  [19:0]  mem_rd;
    reg  [3:0]   mem_reg_write, mem_read, mem_write;
    reg  [11:0]  mem_funct3;
    reg  [7:0]   mem_wb_sel;
    wire [3:0]   wb_write_enable;
    wire [19:0]  wb_write_address;
    wire [127:0] wb_write_data;

    wire [7:0]   source_write, source_has_data;
    wire [39:0]  source_rd;
    wire [255:0] source_data;
    generate for (g = 0; g < 4; g = g + 1) begin : SOURCES
        localparam integer LANE = 3 - g;
        assign source_write[g] = ex_valid[LANE] && ex_reg_write[LANE] &&
                                 (ex_rd[LANE*5 +: 5] != 5'd0);
        assign source_rd[g*5 +: 5] = ex_rd[LANE*5 +: 5];
        assign source_has_data[g] = !ex_mem_read[LANE];          // load: dado so em MEM
        assign source_data[g*32 +: 32] = ex_result[LANE*32 +: 32];
        assign source_write[g+4] = wb_write_enable[LANE];
        assign source_rd[(g+4)*5 +: 5] = wb_write_address[LANE*5 +: 5];
        assign source_has_data[g+4] = 1'b1;
        assign source_data[(g+4)*32 +: 32] = wb_write_data[LANE*32 +: 32];
    end endgenerate

    reg [7:0] superseded;
    integer p, q;
    always @(*) begin
        superseded = 8'b0;
        for (p = 1; p < 8; p = p + 1)
            for (q = 0; q < p; q = q + 1)
                if (source_write[q] && source_write[p] &&
                    (source_rd[q*5 +: 5] == source_rd[p*5 +: 5]))
                    superseded[p] = 1'b1;
    end
    wire [7:0] pending_source = source_write & ~superseded;
    wire [7:0] forward_source = pending_source & source_has_data;

    wire [3:0] pending_rs1, pending_rs2;
    /* verilator lint_off PINCONNECTEMPTY */
    hazard_detection_unit #(.PENDINGS(8)) hazards (
        .uses_rs1(decoded_uses_rs1), .uses_rs2(decoded_uses_rs2),
        .reg_write(decoded_reg_write), .rs1(decoded_rs1), .rs2(decoded_rs2),
        .rd(decoded_rd), .pending_valid(pending_source), .pending_rd(source_rd),
        .rs1_mask(), .rs2_mask(), .waw_mask(),
        .pending_rs1(pending_rs1), .pending_rs2(pending_rs2), .pending_waw());
    /* verilator lint_on PINCONNECTEMPTY */

    wire [255:0] bank_read;
    wire [127:0] rs1_values, rs2_values;
    wire [3:0] rs1_resolved, rs2_resolved;
    register_bank registers (
        .clk(clk), .reset(reset), .read_addresses({decoded_rs2, decoded_rs1}),
        .read_data(bank_read), .write_enable(wb_write_enable),
        .write_addresses(wb_write_address), .write_data(wb_write_data));

    /* verilator lint_off PINCONNECTEMPTY */
    forwarding_unit #(.SOURCES(8)) forwarding (
        .uses_rs1(decoded_uses_rs1), .uses_rs2(decoded_uses_rs2),
        .rs1(decoded_rs1), .rs2(decoded_rs2),
        .rs1_bank(bank_read[127:0]), .rs2_bank(bank_read[255:128]),
        .pending_rs1(pending_rs1), .pending_rs2(pending_rs2),
        .source_valid(forward_source), .source_rd(source_rd), .source_data(source_data),
        .rs1_values(rs1_values), .rs2_values(rs2_values),
        .rs1_forwarded(), .rs2_forwarded(),
        .rs1_resolved(rs1_resolved), .rs2_resolved(rs2_resolved));
    /* verilator lint_on PINCONNECTEMPTY */

    wire [3:0] issue_valid;
    wire stall_request;
    /* verilator lint_off PINCONNECTEMPTY */
    issue_unit issue (
        .group_valid(decoded_valid), .illegal(decoded_illegal), .raw_group(raw_group),
        .rs1_resolved(rs1_resolved), .rs2_resolved(rs2_resolved),
        .issue_valid(issue_valid), .consumed(), .issue_count(issue_count),
        .stall_request(stall_request));

    // Stall da janela; o redirect corretivo silencia o stall. O rastro
    // inflight_* nao e usado: os registradores ID/EX e EX/MEM ja carregam
    // rd e dado de cada escrita em voo (fontes acima).
    pipeline_control #(.INFLIGHT_STAGES(0)) control (
        .clk(clk), .reset(reset),
        .redirect(mispredict), .redirect_target(mispredict_target),
        .stall_request(stall_request), .push_valid(4'b0), .push_rd(20'b0),
        .stall_out(stall), .redirect_out(), .redirect_target_out(),
        .inflight_valid(), .inflight_rd());
    /* verilator lint_on PINCONNECTEMPTY */

    // ID/EX: mispredict em EX descarta o que esta sendo emitido (mais jovem).
    always @(posedge clk) begin
        if (reset || mispredict)
            ex_valid <= 4'b0;
        else
            ex_valid <= issue_valid;
        ex_pc <= decoded_pcs;
        ex_instruction <= decoded_instructions;
        ex_immediate <= decoded_immediate;
        ex_rs1_value <= rs1_values;
        ex_rs2_value <= rs2_values;
        ex_alu_op <= decoded_alu_op;
        ex_rd <= decoded_rd;
        ex_alu_src_imm <= decoded_alu_src_imm;
        ex_uses_rs1 <= decoded_uses_rs1;
        ex_reg_write <= decoded_reg_write;
        ex_mem_read <= decoded_mem_read;
        ex_mem_write <= decoded_mem_write;
        ex_wb_sel <= decoded_wb_sel;
        ex_branch_type <= decoded_branch_type;
        ex_predicted_taken <= decoded_predicted_taken;
        ex_predicted_target <= decoded_predicted_target;
    end

    // ============================ EX ============================
    // lane_valid/redirect do execution_unit supoem fetch sequencial (anulam
    // tudo apos um desvio TOMADO); com predicao quem anula e a recuperacao.
    /* verilator lint_off PINCONNECTEMPTY */
    execution_unit execution (
        .issue_valid(ex_valid), .instruction_pcs(ex_pc), .immediates(ex_immediate),
        .rs1_values(ex_rs1_value), .rs2_values(ex_rs2_value), .alu_ops(ex_alu_op),
        .alu_src_imm(ex_alu_src_imm), .uses_rs1(ex_uses_rs1), .wb_sels(ex_wb_sel),
        .branch_types(ex_branch_type), .results(ex_result), .store_datas(ex_store_data),
        .lane_valid(), .redirect(), .redirect_target(), .target_misaligned(),
        .lane_taken(ex_lane_taken), .lane_target(ex_lane_target));
    /* verilator lint_on PINCONNECTEMPTY */

    wire [3:0] ex_effective = ex_valid & ~kill_mask;

    // EX/MEM
    integer l;
    always @(posedge clk) begin
        if (reset)
            mem_valid <= 4'b0;
        else
            mem_valid <= ex_effective;
        mem_pc <= ex_pc;
        mem_result <= ex_result;
        mem_store_data <= ex_store_data;
        mem_rd <= ex_rd;
        mem_reg_write <= ex_reg_write;
        mem_read <= ex_mem_read;
        mem_write <= ex_mem_write;
        mem_wb_sel <= ex_wb_sel;
        for (l = 0; l < 4; l = l + 1)
            mem_funct3[l*3 +: 3] <= ex_instruction[l*32 + 12 +: 3];
    end

    // ============================ MEM/WB ============================
    wire [127:0] load_result;
    wire [3:0] misaligned, illegal_op, out_of_range;
    /* verilator lint_off PINCONNECTEMPTY */
    memory_subsystem_4wide #(.WORDS(DMEM_WORDS)) memory (
        .clk(clk), .lane_valid(mem_valid), .mem_read(mem_read), .mem_write(mem_write),
        .effective_address(mem_result), .store_data(mem_store_data), .funct3(mem_funct3),
        .load_result(load_result), .request_grant(), .memory_valid(), .load_valid(),
        .misaligned(misaligned), .illegal_op(illegal_op), .out_of_range(out_of_range));
    /* verilator lint_on PINCONNECTEMPTY */

    // Acesso a memoria com erro nao escreve registrador (sem trap: ver docs).
    writeback_unit writeback (
        .valid_in(mem_valid), .reg_write_in(mem_reg_write),
        .exception_mask((misaligned | illegal_op | out_of_range) & (mem_read | mem_write)),
        .rd_in(mem_rd), .wb_sel(mem_wb_sel), .alu_result(mem_result),
        .mem_result(load_result), .pc_plus4(mem_result), .upper_immediate(mem_result),
        .write_enable(wb_write_enable), .write_addresses(wb_write_address),
        .write_data(wb_write_data));

    assign retire_valid = mem_valid;
    assign retire_pc = mem_pc;

    // ============================ contadores ============================
    function [2:0] popcount4;
        input [3:0] bits;
        begin
            popcount4 = {2'b0, bits[0]} + {2'b0, bits[1]} + {2'b0, bits[2]} + {2'b0, bits[3]};
        end
    endfunction

    wire [3:0] ex_control;
    generate for (g = 0; g < 4; g = g + 1) begin : CONTROL
        assign ex_control[g] = ex_branch_type[g*4 +: 4] != 4'd0;
    end endgenerate
    wire [2:0] resolved_branches = popcount4(ex_effective & ex_control);
    wire mispredicted_branch = mispredict && ex_control[mispredict_lane];

    always @(posedge clk) begin
        if (reset) begin
            perf_cycles <= 32'b0;
            perf_retired <= 32'b0;
            perf_branches <= 32'b0;
            perf_correct_predictions <= 32'b0;
            perf_mispredicts <= 32'b0;
            perf_squashed <= 32'b0;
            perf_stall_cycles <= 32'b0;
            perf_empty_cycles <= 32'b0;
            perf_redirects <= 32'b0;
        end else begin
            perf_cycles <= perf_cycles + 32'd1;
            perf_retired <= perf_retired + {29'b0, popcount4(retire_valid)};
            perf_branches <= perf_branches + {29'b0, resolved_branches};
            perf_correct_predictions <= perf_correct_predictions + {29'b0, resolved_branches}
                                        - {31'b0, mispredicted_branch};
            perf_mispredicts <= perf_mispredicts + {31'b0, mispredict};
            perf_squashed <= perf_squashed + {29'b0, popcount4(ex_valid & kill_mask)}
                             + (mispredict ? {29'b0, popcount4(issue_valid)} : 32'b0);
            perf_stall_cycles <= perf_stall_cycles + {31'b0, stall_request};
            perf_empty_cycles <= perf_empty_cycles + {31'b0, !decoded_valid[0]};
            perf_redirects <= perf_redirects + {31'b0, mispredict}
                              + {31'b0, fetch_predicted_redirect};
        end
    end
endmodule
