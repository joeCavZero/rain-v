`timescale 1ns/1ps
/* branch_predictor: reset em 01, transicoes dos 4 estados, saturacao
   superior e inferior, PCs diferentes independentes, colisao de indice
   (aliasing), 4 consultas paralelas, atualizacao e consulta simultaneas
   (read-before-write), varias atualizacoes no mesmo ciclo (inclusive no
   mesmo indice, sem perda).
*/
module branch_predictor_tb;
localparam ENTRIES = 8;           // indice = PC[4:2]; PC e PC+32 colidem
reg clk = 0, reset = 1;
reg [127:0] lookup_pc = 0;
wire [3:0] predict_taken;
wire [7:0] predict_state;
reg [3:0] update_valid = 0;
reg [127:0] update_pc = 0;
reg [3:0] update_taken = 0;

branch_predictor #(.ENTRIES(ENTRIES)) dut (.*);

always #5 clk = ~clk;

// Consulta combinacional no slot 0.
task expect_state;
    input [31:0] pc;
    input [1:0]  state;
    input [255:0] msg;
    begin
        lookup_pc[31:0] = pc;
        #1;
        if (predict_state[1:0] !== state || predict_taken[0] !== state[1])
            $fatal(1, "%0s: pc=%h estado=%b taken=%b, esperado %b",
                   msg, pc, predict_state[1:0], predict_taken[0], state);
    end
endtask

// Uma atualizacao na lane 0, aplicada na proxima borda.
task train;
    input [31:0] pc;
    input        taken;
    begin
        @(negedge clk);
        update_valid = 4'b0001; update_pc[31:0] = pc; update_taken = {3'b0, taken};
        @(posedge clk); #1;
        update_valid = 0;
    end
endtask

integer k;
initial begin
    // ---- reset: todas as entradas em 01 (fracamente nao tomado) ----
    @(posedge clk); #1; reset = 0;
    for (k = 0; k < ENTRIES; k = k + 1)
        expect_state(k*4, 2'b01, "reset");

    // ---- transicoes: 01 -> 00 (saturacao inferior) ----
    train(32'h0, 1'b0); expect_state(32'h0, 2'b00, "01 -NT-> 00");
    train(32'h0, 1'b0); expect_state(32'h0, 2'b00, "saturacao inferior 00");
    train(32'h0, 1'b0); expect_state(32'h0, 2'b00, "saturacao inferior 00 (2)");
    // 00 -> 01 -> 10 -> 11 -> 11
    train(32'h0, 1'b1); expect_state(32'h0, 2'b01, "00 -T-> 01");
    train(32'h0, 1'b1); expect_state(32'h0, 2'b10, "01 -T-> 10");
    train(32'h0, 1'b1); expect_state(32'h0, 2'b11, "10 -T-> 11");
    train(32'h0, 1'b1); expect_state(32'h0, 2'b11, "saturacao superior 11");
    train(32'h0, 1'b1); expect_state(32'h0, 2'b11, "saturacao superior 11 (2)");
    // 11 -> 10 -> 01 (histerese: um NT nao inverte fortemente tomado)
    train(32'h0, 1'b0); expect_state(32'h0, 2'b10, "11 -NT-> 10");
    if (predict_taken[0] !== 1'b1) $fatal(1, "10 deve prever tomado");
    train(32'h0, 1'b0); expect_state(32'h0, 2'b01, "10 -NT-> 01");
    if (predict_taken[0] !== 1'b0) $fatal(1, "01 deve prever nao tomado");

    // ---- PCs diferentes sao independentes ----
    train(32'h4, 1'b1);
    expect_state(32'h4, 2'b10, "pc 4 treinado");
    expect_state(32'h8, 2'b01, "pc 8 intocado");
    expect_state(32'h0, 2'b01, "pc 0 intocado");

    // ---- colisao de indice: 0x24 tem o mesmo indice de 0x04 ----
    expect_state(32'h24, 2'b10, "alias 0x24 ve o contador de 0x04");
    train(32'h24, 1'b1);
    expect_state(32'h04, 2'b11, "0x24 treinou o contador compartilhado");

    // ---- 4 consultas paralelas (slots consecutivos) ----
    lookup_pc = {32'h0C, 32'h08, 32'h04, 32'h00};
    #1;
    if (predict_state !== {2'b01, 2'b01, 2'b11, 2'b01} || predict_taken !== 4'b0010)
        $fatal(1, "consulta 4-wide: estados=%b taken=%b", predict_state, predict_taken);

    // ---- consulta e atualizacao simultaneas: consulta ve o valor antigo ----
    @(negedge clk);
    lookup_pc[31:0] = 32'h08;
    update_valid = 4'b0001; update_pc[31:0] = 32'h08; update_taken = 4'b0001;
    #1;
    if (predict_state[1:0] !== 2'b01) $fatal(1, "read-before-write: %b", predict_state[1:0]);
    @(posedge clk); #1;
    update_valid = 0;
    if (predict_state[1:0] !== 2'b10) $fatal(1, "atualizacao visivel apos a borda");

    // ---- 4 atualizacoes no mesmo ciclo em indices distintos ----
    @(negedge clk);
    update_valid = 4'b1111;
    update_pc = {32'h1C, 32'h18, 32'h14, 32'h10};
    update_taken = 4'b1010;
    @(posedge clk); #1;
    update_valid = 0;
    lookup_pc = {32'h1C, 32'h18, 32'h14, 32'h10};
    #1;
    if (predict_state !== {2'b10, 2'b00, 2'b10, 2'b00})
        $fatal(1, "4 atualizacoes paralelas: %b", predict_state);

    // ---- mesmo indice em 3 lanes do mesmo ciclo: nenhuma se perde ----
    // 0x10 (00) recebe T, T, T em ordem -> 11 (saturando).
    @(negedge clk);
    update_valid = 4'b0111;
    update_pc = {32'h0, 32'h30, 32'h10, 32'h10};
    update_taken = 4'b0111;
    @(posedge clk); #1;
    update_valid = 0;
    expect_state(32'h10, 2'b11, "3 atualizacoes no mesmo indice acumulam");
    // ordem importa na saturacao: 11 recebe NT, T, NT -> 10, 11, 10
    @(negedge clk);
    update_valid = 4'b0111;
    update_pc = {32'h0, 32'h10, 32'h30, 32'h10};
    update_taken = 4'b0010;
    @(posedge clk); #1;
    update_valid = 0;
    expect_state(32'h10, 2'b10, "atualizacoes aplicadas em ordem de lane");

    // ---- reset no meio da execucao volta tudo a 01 ----
    @(negedge clk); reset = 1;
    @(posedge clk); #1; reset = 0;
    for (k = 0; k < ENTRIES; k = k + 1)
        expect_state(k*4, 2'b01, "reset 2");

    $display("PASS branch_predictor");
    $finish;
end
endmodule
