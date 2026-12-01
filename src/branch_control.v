/* Coordenacao da predicao de desvios no front-end 4-wide.
 * Liga branch_predictor (direcao), branch_target_buffer (alvo) e
 * branch_recovery (erro de previsao) ao PC, ao fetch e ao buffer de
 * instrucoes (pipeline_registers). Contrato completo em
 * docs/BRANCH_PREDICTION_CONTRACT.md.
 *
 * LADO FETCH (combinacional sobre fetch_pc; vale no ciclo em que o grupo
 * e carregado no buffer):
 *   slot i (PC = fetch_pc + 4i) e previsto tomado quando fetch_valid[i],
 *   BTB hit e (kind == condicional ? contador >= 10 : 1). JAL/JALR com
 *   hit no BTB sao sempre tomados (incondicionais, sem contador).
 *   O PRIMEIRO slot previsto tomado (k) encerra o grupo:
 *   fetch_valid_out = fetch_valid sem os slots > k, e o proximo PC de
 *   fetch passa a ser o alvo do BTB (pc_load) em vez de fetch_pc + 16.
 *
 * LADO EXECUCAO (combinacional; vale no ciclo em que o grupo e resolvido):
 * exec_* sao PC, tipo e previsao de cada lane do grupo resolvido (na CPU
 * completa vem do registrador ID/EX; no front-end isolado, da janela de
 * emissao), resolve_* e o resultado real das lanes executadas. A
 * branch_recovery escolhe a lane mais antiga com erro; mispredict pede
 * redirect + flush do buffer e kill_mask anula as lanes mais jovens do
 * grupo em execucao.
 *
 * PRIORIDADE (por ciclo, da maior para a menor):
 *   1. reset
 *   2. external_redirect: PC <- external_redirect_target, flush; ignora
 *      resolucoes e previsoes do ciclo (evento externo/legado).
 *   3. mispredict: PC <- mispredict_target, flush. Vale MESMO COM stall
 *      (o redirect corretivo vence o stall).
 *   4. stall: nada e buscado; PC parado. Independente disso,
 *      resolve_hold = 1 (o grupo resolvido continua no buffer e sera
 *      reapresentado) impede o treino, salvo com mispredict, para o mesmo
 *      desvio nao treinar duas vezes. Backend com estagio EX registrado
 *      (CPU completa) usa resolve_hold = 0.
 *   5. fetch com previsao tomada: PC <- alvo previsto.
 *   6. fetch sequencial: PC <- PC + 16 (program_counter).
 *
 * TREINO (borda de subida, apenas lanes aceitas):
 *   aceita = resolve_valid & exec_slot_valid & commit_mask
 *            & !external_redirect & (!resolve_hold | mispredict)
 *   preditor: aceita & condicional (BEQ..BGEU), com o resultado real;
 *   BTB: aceita & controle (condicional/JAL/JALR) & tomado, com alvo real.
 *
 * ENABLE = 0: nunca preve tomado (predicao estatica not-taken); a
 * recuperacao continua ativa e as tabelas nao sao treinadas.
 */
module branch_control #(
    parameter ENABLE      = 1,
    parameter BP_ENTRIES  = 64,
    parameter BTB_ENTRIES = 16
) (
    input  wire         clk,
    input  wire         reset,

    // ---- fetch / PC ----
    input  wire [31:0]  fetch_pc,               // PC do grupo buscado (slot 0)
    input  wire [3:0]   fetch_valid,            // slots existentes na ROM
    input  wire         fetch_ready,            // destino do grupo (fila) aceita 4 slots
    input  wire         stall,                  // segura o fetch (PC parado)
    input  wire         external_redirect,      // redirect legado/externo
    input  wire [31:0]  external_redirect_target,
    output wire [3:0]   fetch_valid_out,        // valid_in do buffer (pos-previsao)
    output wire [3:0]   fetch_predicted_taken,  // one-hot do slot que encerra o grupo
    output wire [127:0] fetch_predicted_target, // alvo do BTB por slot (0 em miss)
    output wire         fetch_enable,           // carrega o buffer e avanca o PC
    output wire         pc_load,                // program_counter.redirect
    output wire [31:0]  pc_load_value,          // program_counter.redirect_target
    output wire         buffer_flush,           // flush do buffer (redirect efetivo)

    // ---- execucao / resolucao ----
    input  wire [3:0]   exec_slot_valid,        // decoded_valid
    input  wire [127:0] exec_pc,                // decoded_pcs
    input  wire [15:0]  exec_branch_type,       // decoded_branch_type
    input  wire [3:0]   exec_predicted_taken,   // metadado do buffer
    input  wire [127:0] exec_predicted_target,  // metadado do buffer
    input  wire [3:0]   resolve_valid,          // lane executada (issue_valid)
    input  wire [3:0]   resolve_taken,          // branch_unit: valid && taken
    input  wire [127:0] resolve_target,         // branch_unit: alvo real
    input  wire         resolve_hold,           // grupo resolvido sera reapresentado
    output wire         mispredict,             // redirect corretivo neste ciclo
    output wire [31:0]  mispredict_target,      // PC correto
    output wire [1:0]   mispredict_lane,
    output wire         direction_error,
    output wire         target_error,
    output wire [3:0]   kill_mask,              // lanes do grupo a anular
    output wire [3:0]   predictor_update,       // lanes que treinaram o preditor
    output wire [3:0]   btb_update              // lanes que escreveram no BTB
);
    localparam [3:0] BT_NONE = 4'd0;
    localparam [3:0] BT_BGEU = 4'd6;
    localparam [3:0] BT_JAL  = 4'd7;
    localparam [3:0] BT_JALR = 4'd8;
    localparam [1:0] KIND_COND = 2'd0;
    localparam [1:0] KIND_JAL  = 2'd1;
    localparam [1:0] KIND_JALR = 2'd2;

    genvar g;

    // =================== fetch: consulta das tabelas ===================
    wire [127:0] lookup_pc;
    generate for (g = 0; g < 4; g = g + 1) begin : LOOKUP_PC
        assign lookup_pc[g*32 +: 32] = fetch_pc + (g * 4);
    end endgenerate

    wire [3:0]   bp_taken;
    wire [3:0]   btb_hit;
    wire [127:0] btb_target;
    wire [7:0]   btb_kind;

    // Escritas de treino (definidas mais abaixo).
    wire [3:0]   bp_update_valid;
    wire [3:0]   btb_update_valid;
    wire [7:0]   btb_update_kind;

    /* verilator lint_off PINCONNECTEMPTY */
    branch_predictor #(.ENTRIES(BP_ENTRIES)) predictor (
        .clk(clk), .reset(reset),
        .lookup_pc(lookup_pc), .predict_taken(bp_taken),
        .predict_state(/* estado so para depuracao */),
        .update_valid(bp_update_valid), .update_pc(exec_pc),
        .update_taken(resolve_taken));
    /* verilator lint_on PINCONNECTEMPTY */

    branch_target_buffer #(.ENTRIES(BTB_ENTRIES)) btb (
        .clk(clk), .reset(reset),
        .lookup_pc(lookup_pc), .hit(btb_hit), .target(btb_target), .kind(btb_kind),
        .update_valid(btb_update_valid), .update_pc(exec_pc),
        .update_target(resolve_target), .update_kind(btb_update_kind));

    // Slot candidato a tomado: hit no BTB e (incondicional ou contador T).
    wire [3:0] slot_taken;
    generate for (g = 0; g < 4; g = g + 1) begin : SLOT_TAKEN
        assign slot_taken[g] = (ENABLE != 0) && fetch_valid[g] && btb_hit[g] &&
                               ((btb_kind[g*2 +: 2] == KIND_COND) ? bp_taken[g] : 1'b1);
    end endgenerate

    // Primeiro slot tomado (one-hot) e slots mantidos (ate ele, inclusive).
    wire [3:0] first_taken;
    wire [3:0] keep_slots;
    assign first_taken[0] = slot_taken[0];
    assign first_taken[1] = slot_taken[1] & ~slot_taken[0];
    assign first_taken[2] = slot_taken[2] & ~(|slot_taken[1:0]);
    assign first_taken[3] = slot_taken[3] & ~(|slot_taken[2:0]);
    assign keep_slots[0] = 1'b1;
    assign keep_slots[1] = ~slot_taken[0];
    assign keep_slots[2] = ~(|slot_taken[1:0]);
    assign keep_slots[3] = ~(|slot_taken[2:0]);
    wire [31:0] predicted_fetch_target =
        first_taken[0] ? btb_target[31:0]   :
        first_taken[1] ? btb_target[63:32]  :
        first_taken[2] ? btb_target[95:64]  :
        first_taken[3] ? btb_target[127:96] : 32'b0;

    assign fetch_valid_out = fetch_valid & keep_slots;
    assign fetch_predicted_taken = first_taken;
    assign fetch_predicted_target = btb_target;

    // =================== execucao: recuperacao ===================
    wire [3:0]  exec_resolve = resolve_valid & exec_slot_valid;
    wire        recovery_mispredict;
    wire [31:0] recovery_target;
    wire        recovery_direction_error, recovery_target_error;
    wire [3:0]  recovery_kill, recovery_commit;
    // erro por lane antes da prioridade: so observabilidade/depuracao
    /* verilator lint_off UNUSEDSIGNAL */
    wire [3:0]  lane_mispredict;
    /* verilator lint_on UNUSEDSIGNAL */
    wire [1:0]  recovery_lane;

    branch_recovery recovery (
        .resolve_valid(exec_resolve), .resolve_pc(exec_pc),
        .predicted_taken(exec_predicted_taken),
        .predicted_target(exec_predicted_target),
        .actual_taken(resolve_taken), .actual_target(resolve_target),
        .mispredict(recovery_mispredict), .mispredict_lane(recovery_lane),
        .correct_pc(recovery_target),
        .direction_error(recovery_direction_error),
        .target_error(recovery_target_error),
        .kill_mask(recovery_kill), .commit_mask(recovery_commit),
        .lane_mispredict(lane_mispredict));

    // Redirect externo tem prioridade e desativa a recuperacao do ciclo.
    assign mispredict        = recovery_mispredict && !external_redirect;
    assign mispredict_target = recovery_target;
    assign mispredict_lane   = recovery_lane;
    assign direction_error   = mispredict && recovery_direction_error;
    assign target_error      = mispredict && recovery_target_error;
    assign kill_mask         = external_redirect ? 4'b0 : recovery_kill;

    // =================== controle de PC / buffer ===================
    assign buffer_flush  = external_redirect || mispredict;
    assign fetch_enable  = fetch_ready && !stall && !buffer_flush;
    assign pc_load       = buffer_flush || (fetch_enable && (|first_taken));
    assign pc_load_value = external_redirect ? external_redirect_target :
                           mispredict        ? recovery_target :
                                               predicted_fetch_target;

    // =================== treino ===================
    wire accept_cycle = !external_redirect && (!resolve_hold || mispredict) && (ENABLE != 0);
    wire [3:0] accepted = exec_resolve & recovery_commit & {4{accept_cycle}};

    // Classificacao das lanes em execucao pelo branch_type do decoder.
    wire [3:0] lane_conditional, lane_control;
    wire [7:0] lane_kind;
    generate for (g = 0; g < 4; g = g + 1) begin : LANE_TYPE
        wire [3:0] lane_type = exec_branch_type[g*4 +: 4];
        assign lane_conditional[g] = (lane_type != BT_NONE) && (lane_type <= BT_BGEU);
        assign lane_control[g] = lane_conditional[g] || (lane_type == BT_JAL) ||
                                 (lane_type == BT_JALR);
        assign lane_kind[g*2 +: 2] = (lane_type == BT_JAL)  ? KIND_JAL :
                                     (lane_type == BT_JALR) ? KIND_JALR : KIND_COND;
    end endgenerate

    assign bp_update_valid  = accepted & lane_conditional;
    assign btb_update_valid = accepted & lane_control & resolve_taken;
    assign btb_update_kind  = lane_kind;
    assign predictor_update = bp_update_valid;
    assign btb_update       = btb_update_valid;
endmodule
