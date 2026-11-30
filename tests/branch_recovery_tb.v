`timescale 1ns/1ps
/* branch_recovery: previsao correta (T e NT), erro de direcao nos dois
   sentidos, erro de destino, lane com erro em cada posicao, preservacao
   das lanes mais antigas, descarte das mais jovens, varios erros no grupo
   (vence o mais antigo), lanes nao validas ignoradas, instrucao comum
   prevista tomada.
*/
module branch_recovery_tb;
reg [3:0] resolve_valid = 0;
reg [127:0] resolve_pc = {32'h10C, 32'h108, 32'h104, 32'h100};
reg [3:0] predicted_taken = 0;
reg [127:0] predicted_target = 0;
reg [3:0] actual_taken = 0;
reg [127:0] actual_target = 0;
wire mispredict;
wire [1:0] mispredict_lane;
wire [31:0] correct_pc;
wire direction_error, target_error;
wire [3:0] kill_mask, commit_mask, lane_mispredict;

branch_recovery dut (.*);

task expect_out;
    input        e_mis;
    input [1:0]  e_lane;
    input [31:0] e_pc;
    input        e_dir, e_tgt;
    input [3:0]  e_kill, e_commit;
    input [255:0] msg;
    begin
        #1;
        if (mispredict !== e_mis || (e_mis && (mispredict_lane !== e_lane ||
            correct_pc !== e_pc)) || direction_error !== e_dir ||
            target_error !== e_tgt || kill_mask !== e_kill || commit_mask !== e_commit)
            $fatal(1, "%0s: mis=%b lane=%0d pc=%h dir=%b tgt=%b kill=%b commit=%b",
                   msg, mispredict, mispredict_lane, correct_pc, direction_error,
                   target_error, kill_mask, commit_mask);
    end
endtask

task clear;
    begin
        resolve_valid = 0; predicted_taken = 0; predicted_target = 0;
        actual_taken = 0; actual_target = 0;
    end
endtask

integer lane;
initial begin
    // ---- grupo sem desvios: nada acontece ----
    resolve_valid = 4'b1111;
    expect_out(0, 0, 0, 0, 0, 4'b0000, 4'b1111, "sequencial");

    // ---- previsao correta: NT previsto e NT real ----
    clear; resolve_valid = 4'b1111;
    expect_out(0, 0, 0, 0, 0, 4'b0000, 4'b1111, "NT correto");

    // ---- previsao correta: T previsto com alvo certo (lane 1) ----
    clear; resolve_valid = 4'b0011;
    predicted_taken[1] = 1; predicted_target[63:32] = 32'h40;
    actual_taken[1] = 1;    actual_target[63:32] = 32'h40;
    expect_out(0, 0, 0, 0, 0, 4'b0000, 4'b0011, "T correto");

    // ---- erro de direcao: previsto NT, tomado -> alvo real; em cada lane ----
    for (lane = 0; lane < 4; lane = lane + 1) begin
        clear; resolve_valid = 4'b1111;
        actual_taken[lane] = 1; actual_target[lane*32 +: 32] = 32'h800 + lane;
        expect_out(1, lane, 32'h800 + lane, 1, 0,
                   4'b1110 << lane, 4'b1111 >> (3 - lane), "NT->T por lane");
        if (lane_mispredict !== (4'b0001 << lane)) $fatal(1, "lane_mispredict");
    end

    // ---- erro de direcao: previsto T, nao tomado -> PC sequencial ----
    for (lane = 0; lane < 4; lane = lane + 1) begin
        clear;
        resolve_valid = 4'b1111 >> (3 - lane);     // jovens nem entraram (fetch cortou)
        predicted_taken[lane] = 1; predicted_target[lane*32 +: 32] = 32'h40;
        expect_out(1, lane, 32'h104 + lane*4, 1, 0,
                   4'b1110 << lane, 4'b1111 >> (3 - lane), "T->NT por lane");
    end

    // ---- erro de destino: T previsto, T real, alvo diferente (JALR) ----
    clear; resolve_valid = 4'b0111;
    predicted_taken[2] = 1; predicted_target[95:64] = 32'h200;
    actual_taken[2] = 1;    actual_target[95:64] = 32'h300;
    expect_out(1, 2, 32'h300, 0, 1, 4'b1000, 4'b0111, "erro de destino");

    // ---- varios desvios no grupo: vence o erro mais antigo ----
    clear; resolve_valid = 4'b1111;
    actual_taken = 4'b1010;
    actual_target = {32'h900, 32'h0, 32'h500, 32'h0};
    expect_out(1, 1, 32'h500, 1, 0, 4'b1100, 4'b0011, "erro mais antigo vence");

    // lane 0 NT correto, lane 2 com erro, lane 3 tambem com erro
    clear; resolve_valid = 4'b1111;
    predicted_taken[3] = 1; predicted_target[127:96] = 32'h40;
    actual_taken[2] = 1; actual_target[95:64] = 32'h600;
    expect_out(1, 2, 32'h600, 1, 0, 4'b1000, 4'b0111, "erro na lane 2 mata a 3");

    // erros em todas as lanes (0 e 1 adjacentes): vence a lane 0
    clear; resolve_valid = 4'b1111;
    actual_taken = 4'b1111;
    actual_target = {32'hD00, 32'hC00, 32'hB00, 32'hA00};
    expect_out(1, 0, 32'hA00, 1, 0, 4'b1110, 4'b0001, "erros em todas as lanes");
    if (lane_mispredict !== 4'b1111) $fatal(1, "lane_mispredict deve marcar as 4 lanes");
    // lanes 1 e 2 com erro, lane 0 correta: vence a lane 1
    clear; resolve_valid = 4'b0111;
    predicted_taken[1] = 1; predicted_target[63:32] = 32'h40;
    actual_taken[2] = 1; actual_target[95:64] = 32'hE00;
    expect_out(1, 1, 32'h108, 1, 0, 4'b1100, 4'b0011, "lanes 1 e 2 com erro");

    // ---- lane nao executada nao gera erro ----
    clear; resolve_valid = 4'b0001;
    actual_taken[1] = 1; actual_target[63:32] = 32'h700;
    expect_out(0, 0, 0, 0, 0, 4'b0000, 4'b0001, "lane invalida ignorada");

    // ---- instrucao comum prevista tomada (actual_taken = 0) ----
    clear; resolve_valid = 4'b0001;
    predicted_taken[0] = 1; predicted_target[31:0] = 32'h40;
    expect_out(1, 0, 32'h104, 1, 0, 4'b1110, 4'b0001, "nao-desvio previsto tomado");

    $display("PASS branch_recovery");
    $finish;
end
endmodule
