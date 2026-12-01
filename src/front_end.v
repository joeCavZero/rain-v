/* FRONT-END 4-wide com fetch continuo e predicao de desvios.
 * (Ate esta revisao este modulo se chamava central_processing_unit; o
 * nome passou para a CPU completa, que instancia este front-end.)
 *
 *   PC -> instruction_fetch (4 palavras) -> branch_control (preditor+BTB)
 *      -> instruction_queue (DEPTH entradas) -> janela de 4 -> 4 decoders
 *
 * Fetch: busca um grupo de 4 por ciclo sempre que a fila tem >= 4
 * entradas livres (fetch_ready), sem esperar a emissao esvaziar nada.
 * O grupo e cortado no primeiro desvio previsto tomado e o PC segue para
 * o alvo previsto; senao, PC + 16.
 * Janela (decoded_*): as 4 instrucoes mais antigas da fila, em ordem de
 * programa (podem vir de grupos de fetch diferentes). decoded_predicted_*
 * e a previsao gravada junto da instrucao no fetch.
 * Consumo: issue_count retira o prefixo emitido (consumo parcial ok);
 * stall = 1 retem a janela (issue_count ignorado). O fetch nao para com
 * stall: so com a fila cheia (backpressure) ou redirect.
 *
 * Resolucao (resolve_*): quem resolve os desvios informa, por lane, PC,
 * tipo, previsao, se executou, se desviou e o alvo real. Na CPU completa
 * vem do registrador ID/EX (resolucao em EX, um ciclo depois da emissao,
 * resolve_hold = 0). Num backend combinacional (testbenches) vem da
 * propria janela e resolve_hold = stall.
 * Mispredict: flush da fila, PC <- correto, branch_kill_mask = lanes mais
 * jovens do grupo resolvido. redirect/redirect_target: redirect externo
 * forcado (prioritario, sem treino).
 * Com resolve_valid = 0 nada e treinado e nada e previsto tomado: o fetch
 * e sempre sequencial (comportamento original).
 */
module front_end #(
    parameter IMEM_WORDS=256,
    parameter IMEM_FILE="",
    parameter BRANCH_PREDICTION=1,
    parameter BP_ENTRIES=64,
    parameter BTB_ENTRIES=16,
    parameter QUEUE_DEPTH=8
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
    output wire [3:0] decoded_predicted_taken,
    output wire [127:0] decoded_predicted_target,
    // ---- resolucao de desvios (lane i do grupo resolvido) ----
    input wire [3:0] resolve_valid,            // lane executou neste ciclo
    input wire [127:0] resolve_pc,
    input wire [15:0] resolve_branch_type,
    input wire [3:0] resolve_predicted_taken,
    input wire [127:0] resolve_predicted_target,
    input wire [3:0] resolve_taken,            // desviou de fato
    input wire [127:0] resolve_target,         // alvo real
    input wire resolve_hold,                   // grupo sera reapresentado (nao treina)
    output wire branch_mispredict,             // redirect corretivo neste ciclo
    output wire [31:0] branch_mispredict_target,
    output wire [1:0] branch_mispredict_lane,
    output wire [3:0] branch_kill_mask,        // lanes do grupo resolvido a anular
    output wire fetch_predicted_redirect       // fetch seguiu um alvo previsto
);
    localparam integer ENTRY_WIDTH = 97;       // {alvo previsto, previsto T, PC, instrucao}

    wire [127:0] fetched_instructions;
    wire [3:0] fetched_valid;
    wire fetch_enable, pc_load, queue_flush, queue_can_push;
    wire [31:0] pc_load_value;
    wire [3:0] predicted_valid, fetch_predicted_taken;
    wire [127:0] fetch_predicted_target;

    program_counter pc_unit(.clk(clk),.reset(reset),.enable(fetch_enable),
        .redirect(pc_load),.redirect_target(pc_load_value),
        .advance_words(3'd4),.value(pc));
    instruction_fetch #(.WORDS(IMEM_WORDS),.INIT_FILE(IMEM_FILE)) fetch_unit (
        .pc(pc),.instructions(fetched_instructions),.valid(fetched_valid));

    // Saidas de depuracao do branch_control ficam abertas.
    /* verilator lint_off PINCONNECTEMPTY */
    branch_control #(.ENABLE(BRANCH_PREDICTION),.BP_ENTRIES(BP_ENTRIES),
        .BTB_ENTRIES(BTB_ENTRIES)) branch_ctrl (
        .clk(clk),.reset(reset),
        .fetch_pc(pc),.fetch_valid(fetched_valid),.fetch_ready(queue_can_push),
        .stall(1'b0),.external_redirect(redirect),
        .external_redirect_target(redirect_target),
        .fetch_valid_out(predicted_valid),
        .fetch_predicted_taken(fetch_predicted_taken),
        .fetch_predicted_target(fetch_predicted_target),
        .fetch_enable(fetch_enable),.pc_load(pc_load),.pc_load_value(pc_load_value),
        .buffer_flush(queue_flush),
        .exec_slot_valid(resolve_valid),.exec_pc(resolve_pc),
        .exec_branch_type(resolve_branch_type),
        .exec_predicted_taken(resolve_predicted_taken),
        .exec_predicted_target(resolve_predicted_target),
        .resolve_valid(resolve_valid),.resolve_taken(resolve_taken),
        .resolve_target(resolve_target),.resolve_hold(resolve_hold),
        .mispredict(branch_mispredict),.mispredict_target(branch_mispredict_target),
        .mispredict_lane(branch_mispredict_lane),.direction_error(),.target_error(),
        .kill_mask(branch_kill_mask),.predictor_update(),.btb_update());
    /* verilator lint_on PINCONNECTEMPTY */

    assign fetch_predicted_redirect = fetch_enable && (|fetch_predicted_taken);

    // ---- fila: cada entrada leva instrucao, PC e previsao ----
    wire [4*ENTRY_WIDTH-1:0] push_data, head_data;
    wire [3:0] head_valid;
    genvar i;
    generate for(i=0;i<4;i=i+1) begin: PUSH
        wire [31:0] slot_pc = pc + (i*4);
        assign push_data[i*ENTRY_WIDTH +: ENTRY_WIDTH] = {
            fetch_predicted_target[i*32 +: 32], fetch_predicted_taken[i],
            slot_pc, fetched_instructions[i*32 +: 32]};
    end endgenerate

    wire [2:0] pop_count = stall ? 3'd0 : ((issue_count > 3'd4) ? 3'd4 : issue_count);

    /* verilator lint_off PINCONNECTEMPTY */
    instruction_queue #(.WIDTH(ENTRY_WIDTH),.DEPTH(QUEUE_DEPTH)) queue (
        .clk(clk),.reset(reset),.flush(queue_flush),
        .push_valid(predicted_valid & {4{fetch_enable}}),.push_data(push_data),
        .can_push(queue_can_push),.pop_count(pop_count),
        .head_valid(head_valid),.head_data(head_data),.count());
    /* verilator lint_on PINCONNECTEMPTY */

    assign decoded_valid = head_valid;
    generate for(i=0;i<4;i=i+1) begin: WINDOW
        assign decoded_instructions[i*32 +: 32] = head_data[i*ENTRY_WIDTH +: 32];
        assign decoded_pcs[i*32 +: 32] = head_data[i*ENTRY_WIDTH + 32 +: 32];
        assign decoded_predicted_taken[i] = head_data[i*ENTRY_WIDTH + 64];
        assign decoded_predicted_target[i*32 +: 32] = head_data[i*ENTRY_WIDTH + 65 +: 32];
    end endgenerate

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
