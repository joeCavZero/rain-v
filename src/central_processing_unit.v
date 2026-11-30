/* FRONT-END INTEGRAVEL (nao e uma CPU completa).
   O modulo fornece ate 4 instrucoes decodificadas para a Issue Unit externa.
   issue_count informa quantas instrucoes consecutivas foram ACEITAS pelo backend.
   Nao implementa execucao, commit, LSU, forwarding ou hazards.
   Contrato: nao emitir branch/jump e instrucao mais jovem no mesmo grupo
   sem tratamento de redirecionamento/flush pelo backend.

   Predicao de desvios (branch_control; docs/BRANCH_PREDICTION_CONTRACT.md):
   - No fetch, preditor + BTB escolhem o proximo PC; slots apos o primeiro
     desvio previsto tomado nao entram no buffer.
   - decoded_predicted_* acompanham cada slot do buffer (segundo
     pipeline_registers, em lockstep com o buffer de instrucoes).
   - O backend informa a resolucao real das lanes emitidas (resolve_*); o
     front-end detecta a previsao incorreta, redireciona o PC, limpa o
     buffer e devolve branch_kill_mask (lanes mais jovens do grupo emitido
     que o backend deve anular).
   - redirect/redirect_target continuam como redirect externo/forcado
     (comportamento original). Com resolve_* = 0 as tabelas nunca treinam
     e o front-end se comporta exatamente como antes (sempre sequencial).
*/
module central_processing_unit #(
    parameter IMEM_WORDS=256,
    parameter IMEM_FILE="",
    parameter BRANCH_PREDICTION=1,
    parameter BP_ENTRIES=64,
    parameter BTB_ENTRIES=16
) (
    input wire clk, reset,
    input wire stall,
    input wire redirect,
    input wire [31:0] redirect_target,
    input wire [2:0] issue_count,
    output wire [31:0] pc,
    output wire [127:0] decoded_instructions,
    output wire [127:0] decoded_pcs,
    output wire [3:0] decoded_valid,
    output wire [19:0] decoded_rs1, decoded_rs2, decoded_rd, decoded_alu_op,
    output wire [127:0] decoded_immediate,
    output wire [3:0] decoded_uses_rs1, decoded_uses_rs2,
    output wire [3:0] decoded_reg_write, decoded_mem_read, decoded_mem_write,
    output wire [3:0] decoded_alu_src_imm, decoded_illegal,
    output wire [7:0] decoded_wb_sel,
    output wire [15:0] decoded_branch_type,
    // ---- predicao de desvios ----
    input wire [3:0] resolve_valid,          // lane i emitida/executada neste ciclo
    input wire [3:0] resolve_taken,          // desvio da lane i realmente tomado
    input wire [127:0] resolve_target,       // alvo real da lane i
    output wire [3:0] decoded_predicted_taken,
    output wire [127:0] decoded_predicted_target,
    output wire branch_mispredict,           // redirect corretivo neste ciclo
    output wire [31:0] branch_mispredict_target,
    output wire [3:0] branch_kill_mask       // lanes a anular no grupo emitido
);
    wire [127:0] fetched_instructions;
    wire [3:0] fetched_valid;
    wire [127:0] fetched_pcs;
    wire buffer_empty;
    wire fetch_enable;
    wire [3:0] predicted_valid;
    wire [3:0] fetch_predicted_taken;
    wire [127:0] fetch_predicted_target;
    wire pc_load, buffer_flush;
    wire [31:0] pc_load_value;
    wire [2:0] safe_issue_count = issue_count>4 ? 3'd4 : issue_count;
    program_counter pc_unit(.clk(clk),.reset(reset),.enable(fetch_enable),
        .redirect(pc_load),.redirect_target(pc_load_value),
        .advance_words(3'd4),.value(pc));
    instruction_fetch #(.WORDS(IMEM_WORDS),.INIT_FILE(IMEM_FILE)) fetch_unit (
        .pc(pc),.instructions(fetched_instructions),.valid(fetched_valid));
    genvar i;
    generate for(i=0;i<4;i=i+1) begin: FETCH_PC
        assign fetched_pcs[i*32 +: 32]=pc+(i*4);
    end endgenerate
    pipeline_registers buffer_unit(.clk(clk),.reset(reset),.flush(buffer_flush),
        .stall(stall),.load(fetch_enable),.consume_count(safe_issue_count),
        .instructions_in(fetched_instructions),.pc_in(fetched_pcs),.valid_in(predicted_valid),
        .instructions_out(decoded_instructions),.pc_out(decoded_pcs),
        .valid_out(decoded_valid),.empty(buffer_empty));

    // Metadados de previsao por slot: mesmo load/consume/flush/stall do
    // buffer de instrucoes, logo sempre alinhados slot a slot.
    // instructions_* carrega predicted_taken no bit 0 de cada slot;
    // pc_* carrega o alvo previsto.
    // Saidas redundantes do segundo buffer (iguais as do primeiro) e bits
    // 31:1 de cada slot de flags ficam sem uso.
    wire [127:0] prediction_flags_in;
    /* verilator lint_off UNUSEDSIGNAL */
    wire [127:0] prediction_flags_out;
    wire [3:0] prediction_valid_out;
    wire prediction_empty;
    /* verilator lint_on UNUSEDSIGNAL */
    generate for(i=0;i<4;i=i+1) begin: PRED_FLAGS
        assign prediction_flags_in[i*32 +: 32] = {31'b0, fetch_predicted_taken[i]};
        assign decoded_predicted_taken[i] = decoded_valid[i] & prediction_flags_out[i*32];
    end endgenerate
    pipeline_registers prediction_buffer(.clk(clk),.reset(reset),.flush(buffer_flush),
        .stall(stall),.load(fetch_enable),.consume_count(safe_issue_count),
        .instructions_in(prediction_flags_in),.pc_in(fetch_predicted_target),
        .valid_in(predicted_valid),
        .instructions_out(prediction_flags_out),.pc_out(decoded_predicted_target),
        .valid_out(prediction_valid_out),.empty(prediction_empty));

    // Saidas de depuracao do branch_control ficam abertas.
    /* verilator lint_off PINCONNECTEMPTY */
    branch_control #(.ENABLE(BRANCH_PREDICTION),.BP_ENTRIES(BP_ENTRIES),
        .BTB_ENTRIES(BTB_ENTRIES)) branch_ctrl (
        .clk(clk),.reset(reset),
        .fetch_pc(pc),.fetch_valid(fetched_valid),.buffer_empty(buffer_empty),
        .stall(stall),.external_redirect(redirect),
        .external_redirect_target(redirect_target),
        .fetch_valid_out(predicted_valid),
        .fetch_predicted_taken(fetch_predicted_taken),
        .fetch_predicted_target(fetch_predicted_target),
        .fetch_enable(fetch_enable),.pc_load(pc_load),.pc_load_value(pc_load_value),
        .buffer_flush(buffer_flush),
        .exec_slot_valid(decoded_valid),.exec_pc(decoded_pcs),
        .exec_branch_type(decoded_branch_type),
        .exec_predicted_taken(decoded_predicted_taken),
        .exec_predicted_target(decoded_predicted_target),
        .resolve_valid(resolve_valid),.resolve_taken(resolve_taken),
        .resolve_target(resolve_target),
        .mispredict(branch_mispredict),.mispredict_target(branch_mispredict_target),
        .mispredict_lane(),.direction_error(),.target_error(),
        .kill_mask(branch_kill_mask),.predictor_update(),.btb_update());
    /* verilator lint_on PINCONNECTEMPTY */

    generate for(i=0;i<4;i=i+1) begin: DECODE
        instruction_decoder decoder (
            .instruction(decoded_instructions[i*32 +: 32]),
            .rs1(decoded_rs1[i*5 +: 5]),.rs2(decoded_rs2[i*5 +: 5]),
            .rd(decoded_rd[i*5 +: 5]),
            .uses_rs1(decoded_uses_rs1[i]),.uses_rs2(decoded_uses_rs2[i]),
            .reg_write(decoded_reg_write[i]),.mem_read(decoded_mem_read[i]),
            .mem_write(decoded_mem_write[i]),.alu_src_imm(decoded_alu_src_imm[i]),
            .illegal(decoded_illegal[i]),.alu_op(decoded_alu_op[i*5 +: 5]),
            .wb_sel(decoded_wb_sel[i*2 +: 2]),
            .branch_type(decoded_branch_type[i*4 +: 4]),
            .immediate(decoded_immediate[i*32 +: 32]));
    end endgenerate
endmodule
