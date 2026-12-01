`timescale 1ns/1ps
/* Integracao da predicao de desvios com o processador 4-wide.
 *
 * Modo "resolucao no mesmo ciclo" do front_end (a CPU completa, com EX
 * registrado, e testada em cpu_program_tb). Este testbench monta um
 * backend real com os modulos existentes (backend combinacional,
 * INFLIGHT_STAGES = 0): dependency_checker, hazard_detection_unit,
 * forwarding_unit, issue_unit, register_bank, execution_unit,
 * memory_subsystem_4wide, writeback_unit e pipeline_control.
 *
 * Ligacoes da predicao:
 *   resolve_valid  = issue_valid
 *   resolve_taken  = execution.lane_taken   (valid && taken por lane)
 *   resolve_target = execution.lane_target
 *   resolve_pc/branch_type/predicted_* = janela emitida; resolve_hold = stall
 *   lane efetiva   = issue_valid & ~branch_kill_mask
 *     (NAO execution.lane_valid: apos um desvio previsto tomado as lanes
 *      seguintes da janela ja sao o caminho previsto, que e o correto)
 *     (memoria e write back so enxergam lanes efetivas)
 *   pipeline_control.redirect = branch_mispredict (silencia o stall)
 *   redirect externo da CPU = 0 (o redirect agora e da recuperacao)
 *
 * Programa: inputs/branch_prediction_program.hex. Referencia gerada por
 * scripts/gen_branch_prediction_program.py (simulador ISA sequencial):
 * traco de PCs retirados, registradores e memoria finais.
 *
 * Verificacoes (todas com $fatal):
 *   - cada instrucao retirada (lane efetiva) tem exatamente o PC esperado,
 *     na ordem do programa: nada do caminho errado retira, nada se repete;
 *   - estado final x0..x31, M[0x100] e M[0x104] identicos a referencia
 *     (x23 = 0 e M[0x104] = 0 provam que o caminho errado nao escreveu);
 *   - apos cada mispredict, o proximo grupo buscado comeca no PC correto;
 *   - com predicao: houve acerto de desvio tomado, erro de direcao nos dois
 *     sentidos, erro de destino (JALR) e previsao tomada em cada slot 0..3;
 *   - sem predicao (BRANCH_PREDICTION = 0): nada e previsto tomado;
 *   - uma terceira instancia com stalls pseudoaleatorios injetados chega
 *     ao mesmo resultado (stall durante previsao e durante recuperacao).
 */
module bp_system #(
    parameter BRANCH_PREDICTION = 1,
    parameter STALL_INJECTION = 0,
    parameter NAME = "sistema"
) (
    input  wire clk,
    input  wire reset,
    output reg  done
);
    localparam MAX_TRACE = 256;
    // ---------------- referencia ----------------
    reg [31:0] expected_trace [0:MAX_TRACE-1];
    reg [31:0] expected_state [0:35];
    integer trace_length;
    reg [31:0] halt_pc;
    initial begin
        $readmemh("inputs/branch_prediction_expected_state.hex", expected_state);
        trace_length = expected_state[34];
        halt_pc = expected_state[35];
        if (trace_length < 1 || trace_length > MAX_TRACE)
            $fatal(1, "traco de referencia invalido (%0d)", trace_length);
        $readmemh("inputs/branch_prediction_expected_trace.hex", expected_trace,
                  0, trace_length - 1);
    end

    // ---------------- front-end ----------------
    wire stall;
    wire [2:0] issue_count;
    wire [31:0] pc;
    wire [127:0] decoded_instructions, decoded_pcs, decoded_immediate;
    wire [3:0] decoded_valid, decoded_uses_rs1, decoded_uses_rs2, decoded_reg_write;
    wire [3:0] decoded_mem_read, decoded_mem_write, decoded_alu_src_imm, decoded_illegal;
    wire [19:0] decoded_rs1, decoded_rs2, decoded_rd, decoded_alu_op;
    wire [7:0] decoded_wb_sel;
    wire [15:0] decoded_branch_type;
    wire [3:0] resolve_valid, resolve_taken;
    wire [127:0] resolve_target;
    wire [3:0] decoded_predicted_taken, branch_kill_mask;
    wire [127:0] decoded_predicted_target;
    wire branch_mispredict;
    wire [31:0] branch_mispredict_target;

    wire [1:0] branch_mispredict_lane;
    wire fetch_predicted_redirect;
    front_end #(
        .IMEM_WORDS(64),
        .IMEM_FILE("inputs/branch_prediction_program.hex"),
        .BRANCH_PREDICTION(BRANCH_PREDICTION)
    ) fe (
        .clk(clk), .reset(reset), .stall(stall),
        .redirect(1'b0), .redirect_target(32'b0), .issue_count(issue_count),
        .pc(pc), .decoded_instructions(decoded_instructions), .decoded_pcs(decoded_pcs),
        .decoded_valid(decoded_valid), .decoded_rs1(decoded_rs1), .decoded_rs2(decoded_rs2),
        .decoded_rd(decoded_rd), .decoded_alu_op(decoded_alu_op),
        .decoded_immediate(decoded_immediate), .decoded_uses_rs1(decoded_uses_rs1),
        .decoded_uses_rs2(decoded_uses_rs2), .decoded_reg_write(decoded_reg_write),
        .decoded_mem_read(decoded_mem_read), .decoded_mem_write(decoded_mem_write),
        .decoded_alu_src_imm(decoded_alu_src_imm), .decoded_illegal(decoded_illegal),
        .decoded_wb_sel(decoded_wb_sel), .decoded_branch_type(decoded_branch_type),
        .resolve_valid(resolve_valid), .resolve_pc(decoded_pcs),
        .resolve_branch_type(decoded_branch_type),
        .resolve_predicted_taken(decoded_predicted_taken),
        .resolve_predicted_target(decoded_predicted_target),
        .resolve_taken(resolve_taken), .resolve_target(resolve_target),
        .resolve_hold(stall), .branch_mispredict_lane(branch_mispredict_lane),
        .fetch_predicted_redirect(fetch_predicted_redirect),
        .decoded_predicted_taken(decoded_predicted_taken),
        .decoded_predicted_target(decoded_predicted_target),
        .branch_mispredict(branch_mispredict),
        .branch_mispredict_target(branch_mispredict_target),
        .branch_kill_mask(branch_kill_mask));

    // ---------------- stall injetado (opcional) ----------------
    reg [7:0] lfsr;
    always @(posedge clk)
        if (reset) lfsr <= 8'hA5;
        else lfsr <= {lfsr[6:0], lfsr[7] ^ lfsr[5] ^ lfsr[4] ^ lfsr[3]};
    wire inject_stall = (STALL_INJECTION != 0) && (lfsr[1:0] == 2'b00);

    // ---------------- controle superescalar ----------------
    wire [3:0] issue_group = decoded_valid & {4{!inject_stall}};
    wire [3:0] raw_group, waw_group;
    dependency_checker deps (
        .valid(issue_group), .uses_rs1(decoded_uses_rs1), .uses_rs2(decoded_uses_rs2),
        .reg_write(decoded_reg_write), .rs1(decoded_rs1), .rs2(decoded_rs2),
        .rd(decoded_rd), .raw_dependency(raw_group), .waw_dependency(waw_group));

    wire [7:0] inflight_valid;
    wire [39:0] inflight_rd;
    wire [31:0] rs1_mask, rs2_mask, waw_mask;
    wire [3:0] pending_rs1, pending_rs2, pending_waw;
    hazard_detection_unit hazards (
        .uses_rs1(decoded_uses_rs1), .uses_rs2(decoded_uses_rs2),
        .reg_write(decoded_reg_write), .rs1(decoded_rs1), .rs2(decoded_rs2),
        .rd(decoded_rd), .pending_valid(inflight_valid), .pending_rd(inflight_rd),
        .rs1_mask(rs1_mask), .rs2_mask(rs2_mask), .waw_mask(waw_mask),
        .pending_rs1(pending_rs1), .pending_rs2(pending_rs2), .pending_waw(pending_waw));

    wire [255:0] bank_read;
    wire [127:0] rs1_values, rs2_values;
    wire [3:0] rs1_forwarded, rs2_forwarded, rs1_resolved, rs2_resolved;
    forwarding_unit forwarding (
        .uses_rs1(decoded_uses_rs1), .uses_rs2(decoded_uses_rs2),
        .rs1(decoded_rs1), .rs2(decoded_rs2),
        .rs1_bank(bank_read[127:0]), .rs2_bank(bank_read[255:128]),
        .pending_rs1(pending_rs1), .pending_rs2(pending_rs2),
        .source_valid(8'b0), .source_rd(40'b0), .source_data(256'b0),
        .rs1_values(rs1_values), .rs2_values(rs2_values),
        .rs1_forwarded(rs1_forwarded), .rs2_forwarded(rs2_forwarded),
        .rs1_resolved(rs1_resolved), .rs2_resolved(rs2_resolved));

    wire [3:0] issue_valid, consumed;
    wire stall_request;
    issue_unit issue (
        .group_valid(issue_group), .illegal(decoded_illegal), .raw_group(raw_group),
        .rs1_resolved(rs1_resolved), .rs2_resolved(rs2_resolved),
        .issue_valid(issue_valid), .consumed(consumed), .issue_count(issue_count),
        .stall_request(stall_request));

    wire stall_out, redirect_out;
    wire [31:0] redirect_target_out;
    pipeline_control #(.INFLIGHT_STAGES(0)) control (
        .clk(clk), .reset(reset),
        .redirect(branch_mispredict), .redirect_target(branch_mispredict_target),
        .stall_request(stall_request), .push_valid(4'b0), .push_rd(20'b0),
        .stall_out(stall_out), .redirect_out(redirect_out),
        .redirect_target_out(redirect_target_out),
        .inflight_valid(inflight_valid), .inflight_rd(inflight_rd));
    // Stall injetado tambem e silenciado por redirect (nunca coincide: com
    // stall injetado nada e emitido, logo nao ha resolucao).
    assign stall = stall_out | inject_stall;

    // ---------------- execucao ----------------
    wire [127:0] results, store_datas;
    wire [3:0] lane_valid;
    wire exec_redirect, target_misaligned;
    wire [31:0] exec_redirect_target;
    execution_unit execution (
        .issue_valid(issue_valid), .instruction_pcs(decoded_pcs),
        .immediates(decoded_immediate), .rs1_values(rs1_values), .rs2_values(rs2_values),
        .alu_ops(decoded_alu_op), .alu_src_imm(decoded_alu_src_imm),
        .uses_rs1(decoded_uses_rs1), .wb_sels(decoded_wb_sel),
        .branch_types(decoded_branch_type), .results(results), .store_datas(store_datas),
        .lane_valid(lane_valid), .redirect(exec_redirect),
        .lane_taken(resolve_taken), .lane_target(resolve_target),
        .redirect_target(exec_redirect_target), .target_misaligned(target_misaligned));

    assign resolve_valid  = issue_valid;

    wire [3:0] effective_valid = issue_valid & ~branch_kill_mask;

    // ---------------- memoria e write back ----------------
    wire [11:0] funct3;
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : FUNCT3
        assign funct3[g*3 +: 3] = decoded_instructions[g*32 + 12 +: 3];
    end endgenerate
    wire [127:0] load_result;
    wire [3:0] request_grant, memory_valid, load_valid, misaligned, illegal_op, out_of_range;
    memory_subsystem_4wide #(.WORDS(256)) memory (
        .clk(clk), .lane_valid(effective_valid), .mem_read(decoded_mem_read),
        .mem_write(decoded_mem_write), .effective_address(results),
        .store_data(store_datas), .funct3(funct3), .load_result(load_result),
        .request_grant(request_grant), .memory_valid(memory_valid),
        .load_valid(load_valid), .misaligned(misaligned), .illegal_op(illegal_op),
        .out_of_range(out_of_range));

    wire [3:0] write_enable;
    wire [19:0] write_addresses;
    wire [127:0] write_data;
    writeback_unit writeback (
        .valid_in(effective_valid), .reg_write_in(decoded_reg_write),
        .exception_mask(misaligned | illegal_op | out_of_range), .rd_in(decoded_rd),
        .wb_sel(decoded_wb_sel), .alu_result(results), .mem_result(load_result),
        .pc_plus4(results), .upper_immediate(results),
        .write_enable(write_enable), .write_addresses(write_addresses),
        .write_data(write_data));

    register_bank registers (
        .clk(clk), .reset(reset), .read_addresses({decoded_rs2, decoded_rs1}),
        .read_data(bank_read), .write_enable(write_enable),
        .write_addresses(write_addresses), .write_data(write_data));

    // ---------------- verificacao do traco ----------------
    integer retired, cycles, i;
    integer mispredicts, direction_errors, target_errors, correct_taken;
    integer taken_to_not_taken, not_taken_to_taken;
    reg [3:0] fetch_slot_predicted;
    reg pending_redirect;
    reg [31:0] pending_target;
    initial begin
        // RAM de dados zerada (a referencia supoe memoria inicial 0).
        for (i = 0; i < 256; i = i + 1) memory.ram.mem[i] = 32'b0;
    end
    always @(posedge clk) begin
        if (reset) begin
            retired = 0; cycles = 0; done = 0;
            mispredicts = 0; direction_errors = 0; target_errors = 0;
            correct_taken = 0; taken_to_not_taken = 0; not_taken_to_taken = 0;
            fetch_slot_predicted = 4'b0; pending_redirect = 0; pending_target = 0;
        end else if (!done) begin
            cycles = cycles + 1;
            if (cycles > 2000) $fatal(1, "%0s: nao chegou ao halt", NAME);

            // Fluxo de fetch coerente na janela: cada slot seguinte e o
            // proximo PC previsto do anterior (alvo previsto ou PC + 4).
            for (i = 0; i < 3; i = i + 1)
                if (decoded_valid[i+1] && decoded_pcs[(i+1)*32 +: 32] !==
                    (decoded_predicted_taken[i] ? decoded_predicted_target[i*32 +: 32]
                                                : decoded_pcs[i*32 +: 32] + 32'd4))
                    $fatal(1, "%0s: slot %0d nao segue o fluxo previsto do slot %0d",
                           NAME, i + 1, i);

            // Recuperacao: o primeiro grupo apos o mispredict comeca no PC correto.
            if (pending_redirect && decoded_valid[0]) begin
                if (decoded_pcs[31:0] !== pending_target)
                    $fatal(1, "%0s: apos mispredict o grupo comecou em %h, esperado %h",
                           NAME, decoded_pcs[31:0], pending_target);
                pending_redirect = 0;
            end

            // Retirada em ordem: lanes efetivas, da mais antiga para a mais jovem.
            for (i = 0; i < 4; i = i + 1)
                if (effective_valid[i] && !done) begin
                    if (retired == trace_length) begin
                        if (decoded_pcs[i*32 +: 32] !== halt_pc)
                            $fatal(1, "%0s: depois do traco esperava o halt, pc=%h",
                                   NAME, decoded_pcs[i*32 +: 32]);
                        done = 1;
                    end else begin
                        if (decoded_pcs[i*32 +: 32] !== expected_trace[retired])
                            $fatal(1, "%0s: retirada #%0d (lane %0d) pc=%h, esperado %h",
                                   NAME, retired, i, decoded_pcs[i*32 +: 32],
                                   expected_trace[retired]);
                        if (decoded_predicted_taken[i] && resolve_taken[i] &&
                            !(branch_mispredict && branch_mispredict_lane == i))
                            correct_taken = correct_taken + 1;
                        retired = retired + 1;
                    end
                end

            if (branch_mispredict && !done) begin
                mispredicts = mispredicts + 1;
                if (decoded_predicted_taken[branch_mispredict_lane] !==
                    resolve_taken[branch_mispredict_lane]) begin
                    direction_errors = direction_errors + 1;
                    if (decoded_predicted_taken[branch_mispredict_lane])
                        taken_to_not_taken = taken_to_not_taken + 1;
                    else
                        not_taken_to_taken = not_taken_to_taken + 1;
                end else
                    target_errors = target_errors + 1;
                // lanes mortas pela recuperacao nunca retiram
                if ((effective_valid & branch_kill_mask) !== 4'b0)
                    $fatal(1, "%0s: lane anulada chegou ao write back", NAME);
                pending_redirect = 1;
                pending_target = branch_mispredict_target;
            end

            // observacao (so testbench): slot do grupo de fetch previsto tomado
            if (fetch_predicted_redirect)
                fetch_slot_predicted = fetch_slot_predicted |
                                       fe.branch_ctrl.fetch_predicted_taken;
        end
    end

    task check_final_state;
        integer r;
        begin
            for (r = 1; r < 32; r = r + 1)
                if (registers.registers[r] !== expected_state[r])
                    $fatal(1, "%0s: x%0d = %h, esperado %h", NAME, r,
                           registers.registers[r], expected_state[r]);
            if (memory.ram.mem[32'h100 >> 2] !== expected_state[32])
                $fatal(1, "%0s: M[0x100] = %h, esperado %h", NAME,
                       memory.ram.mem[32'h100 >> 2], expected_state[32]);
            if (memory.ram.mem[32'h104 >> 2] !== 32'b0 || expected_state[33] !== 32'b0)
                $fatal(1, "%0s: store do caminho errado escreveu M[0x104]", NAME);
            if (registers.registers[23] !== 32'b0)
                $fatal(1, "%0s: instrucao do caminho errado escreveu x23", NAME);
            if (registers.registers[30] !== 32'd1)
                $fatal(1, "%0s: instrucao apos a saida do laco nao retirou exatamente 1 vez", NAME);
        end
    endtask
endmodule

module branch_prediction_integration_tb;
    reg clk = 0, reset = 1;
    always #5 clk = ~clk;

    wire done_bp, done_static, done_stall;
    bp_system #(.BRANCH_PREDICTION(1), .NAME("com predicao")) with_bp (
        .clk(clk), .reset(reset), .done(done_bp));
    bp_system #(.BRANCH_PREDICTION(0), .NAME("sem predicao")) without_bp (
        .clk(clk), .reset(reset), .done(done_static));
    bp_system #(.BRANCH_PREDICTION(1), .STALL_INJECTION(1), .NAME("predicao + stalls")) with_stalls (
        .clk(clk), .reset(reset), .done(done_stall));

    // Fluxo sequencial sem desvios: o primeiro grupo e 0x00..0x0C completo.
    initial begin
        @(posedge clk); #1;
        @(posedge clk); #1; reset = 0;
        @(posedge clk); #1;
        if (with_bp.decoded_valid !== 4'b1111 || with_bp.decoded_pcs !== {32'hC, 32'h8, 32'h4, 32'h0})
            $fatal(1, "fluxo sequencial: primeiro grupo incorreto");
        if (with_bp.decoded_predicted_taken !== 4'b0)
            $fatal(1, "nada deve ser previsto tomado com as tabelas vazias");
    end

    initial begin
        wait (done_bp && done_static && done_stall);
        @(negedge clk);
        with_bp.check_final_state;
        without_bp.check_final_state;
        with_stalls.check_final_state;

        // Com predicao: todos os casos de previsao aconteceram.
        if (with_bp.correct_taken == 0) $fatal(1, "nenhum desvio tomado previsto corretamente");
        if (with_bp.taken_to_not_taken == 0) $fatal(1, "nenhum erro previsto T / real NT");
        if (with_bp.not_taken_to_taken == 0) $fatal(1, "nenhum erro previsto NT / real T");
        if (with_bp.target_errors == 0) $fatal(1, "nenhum erro de destino (JALR)");
        if (with_bp.fetch_slot_predicted !== 4'b1111)
            $fatal(1, "previsao tomada nao exercitou os 4 slots: %b", with_bp.fetch_slot_predicted);
        if (with_stalls.correct_taken == 0 || with_stalls.target_errors == 0)
            $fatal(1, "instancia com stalls nao exercitou a predicao");
        // Sem predicao: nada previsto tomado, todo desvio tomado e erro NT->T.
        if (without_bp.correct_taken != 0 || without_bp.fetch_slot_predicted !== 4'b0 ||
            without_bp.taken_to_not_taken != 0 || without_bp.target_errors != 0)
            $fatal(1, "BRANCH_PREDICTION=0 nao deveria prever tomado");
        if (with_bp.mispredicts >= without_bp.mispredicts)
            $fatal(1, "predicao nao reduziu os redirecionamentos (%0d >= %0d)",
                   with_bp.mispredicts, without_bp.mispredicts);

        $display("com predicao : %0d instr, %0d ciclos, %0d mispredicts (%0d T->NT, %0d NT->T, %0d destino), %0d tomados acertados",
                 with_bp.retired, with_bp.cycles, with_bp.mispredicts, with_bp.taken_to_not_taken,
                 with_bp.not_taken_to_taken, with_bp.target_errors, with_bp.correct_taken);
        $display("sem predicao : %0d instr, %0d ciclos, %0d redirecionamentos",
                 without_bp.retired, without_bp.cycles, without_bp.mispredicts);
        $display("pred + stalls: %0d instr, %0d ciclos, %0d mispredicts",
                 with_stalls.retired, with_stalls.cycles, with_stalls.mispredicts);
        $display("PASS branch_prediction_integration");
        $finish;
    end
endmodule
