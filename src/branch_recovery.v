/* Deteccao de previsao incorreta e recuperacao seletiva para o grupo de
 * ate 4 instrucoes em execucao (lane 0 = mais antiga, lane 3 = mais jovem).
 * Combinacional: o resultado vale no mesmo ciclo da resolucao.
 *
 * Para cada lane i com resolve_valid[i]:
 *   proximo PC previsto = predicted_taken ? predicted_target : pc + 4
 *   proximo PC real     = actual_taken    ? actual_target    : pc + 4
 *   lane_mispredict[i]  = previsto != real
 * Isso cobre erro de direcao (predicted_taken != actual_taken) e erro de
 * destino (ambos tomados, alvos diferentes). Instrucoes que nao sao de
 * controle chegam com actual_taken = 0; se tiverem sido previstas como
 * tomadas (alias impossivel com tag completa, mas tratado) tambem geram
 * recuperacao para pc + 4.
 *
 * Vence a lane MAIS ANTIGA com erro (mispredict_lane). Lanes mais antigas
 * que ela sao preservadas (commit_mask); lanes mais jovens sao do caminho
 * errado e saem em kill_mask (nao podem escrever registradores, memoria
 * nem treinar o preditor). Sem erro: kill_mask = 0, commit_mask =
 * resolve_valid. correct_pc = proximo PC real da lane com erro.
 */
module branch_recovery (
    input  wire [3:0]   resolve_valid,     // lane executada neste ciclo
    input  wire [127:0] resolve_pc,        // PC de cada lane
    input  wire [3:0]   predicted_taken,   // previsao feita no fetch
    input  wire [127:0] predicted_target,  // alvo previsto (vale se predicted_taken)
    input  wire [3:0]   actual_taken,      // resultado real (branch_unit.taken)
    input  wire [127:0] actual_target,     // alvo real (vale se actual_taken)
    output wire         mispredict,
    output wire [1:0]   mispredict_lane,
    output wire [31:0]  correct_pc,
    output wire         direction_error,   // da lane vencedora
    output wire         target_error,      // da lane vencedora
    output wire [3:0]   kill_mask,         // lanes mais jovens que a lane com erro
    output wire [3:0]   commit_mask,       // lanes validas preservadas
    output wire [3:0]   lane_mispredict    // erro por lane (antes da prioridade)
);
    wire [127:0] actual_next;
    wire [3:0]   lane_direction_error;

    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : LANE
        wire [31:0] sequential_pc  = resolve_pc[g*32 +: 32] + 32'd4;
        wire [31:0] predicted_next = predicted_taken[g] ? predicted_target[g*32 +: 32]
                                                        : sequential_pc;
        assign actual_next[g*32 +: 32] = actual_taken[g] ? actual_target[g*32 +: 32]
                                                         : sequential_pc;
        assign lane_direction_error[g] = predicted_taken[g] != actual_taken[g];
        assign lane_mispredict[g] = resolve_valid[g] &&
                                    (predicted_next != actual_next[g*32 +: 32]);
    end endgenerate

    // Prioridade: a lane mais antiga com erro (one-hot em first).
    wire [3:0] first;
    assign first[0] = lane_mispredict[0];
    assign first[1] = lane_mispredict[1] & ~lane_mispredict[0];
    assign first[2] = lane_mispredict[2] & ~(|lane_mispredict[1:0]);
    assign first[3] = lane_mispredict[3] & ~(|lane_mispredict[2:0]);

    assign mispredict      = |lane_mispredict;
    assign mispredict_lane = first[3] ? 2'd3 : first[2] ? 2'd2 : first[1] ? 2'd1 : 2'd0;
    assign correct_pc      = first[0] ? actual_next[31:0]   :
                             first[1] ? actual_next[63:32]  :
                             first[2] ? actual_next[95:64]  :
                             first[3] ? actual_next[127:96] : 32'b0;
    assign direction_error = |(first & lane_direction_error);
    assign target_error    = mispredict & ~direction_error;

    // Lanes mais jovens que a primeira com erro: caminho errado.
    assign kill_mask[0] = 1'b0;
    assign kill_mask[1] = lane_mispredict[0];
    assign kill_mask[2] = |lane_mispredict[1:0];
    assign kill_mask[3] = |lane_mispredict[2:0];
    assign commit_mask  = resolve_valid & ~kill_mask;
endmodule
