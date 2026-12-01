`timescale 1ns/1ps
/* branch_control: integracao preditor + BTB + recuperacao + controle de PC.
   Desvio previsto tomado em cada uma das 4 posicoes, varios desvios no
   grupo, JAL (incondicional, sem contador), JALR com erro de destino,
   contador NT com hit no BTB, treino apos resolucao (somente lanes
   preservadas), prioridade external_redirect > mispredict > stall >
   previsao > sequencial, stall sem mispredict nao treina, ENABLE = 0.
   A resolucao e dirigida pelo testbench (papel do backend).
*/
module branch_control_tb;
reg clk = 0, reset = 1;
reg [31:0] fetch_pc = 0;
reg [3:0] fetch_valid = 4'b1111;
reg fetch_ready = 1, stall = 0, resolve_hold = 0;
reg external_redirect = 0;
reg [31:0] external_redirect_target = 0;
wire [3:0] fetch_valid_out, fetch_predicted_taken;
wire [127:0] fetch_predicted_target;
wire fetch_enable, pc_load, buffer_flush;
wire [31:0] pc_load_value;
reg [3:0] exec_slot_valid = 0;
reg [127:0] exec_pc = 0;
reg [15:0] exec_branch_type = 0;
reg [3:0] exec_predicted_taken = 0;
reg [127:0] exec_predicted_target = 0;
reg [3:0] resolve_valid = 0, resolve_taken = 0;
reg [127:0] resolve_target = 0;
wire mispredict, direction_error, target_error;
wire [31:0] mispredict_target;
wire [1:0] mispredict_lane;
wire [3:0] kill_mask, predictor_update, btb_update;

branch_control #(.BP_ENTRIES(16), .BTB_ENTRIES(8)) dut (.*);

// Instancia com ENABLE = 0 (predicao estatica not-taken), mesmas entradas.
wire [3:0] s_valid_out, s_pred_taken, s_kill, s_bp_upd, s_btb_upd;
wire [127:0] s_pred_target;
wire s_fetch_enable, s_pc_load, s_flush, s_mis, s_dir, s_tgt;
wire [31:0] s_pc_value, s_mis_target;
wire [1:0] s_mis_lane;
branch_control #(.ENABLE(0), .BP_ENTRIES(16), .BTB_ENTRIES(8)) static_dut (
    .clk(clk), .reset(reset), .fetch_pc(fetch_pc), .fetch_valid(fetch_valid),
    .fetch_ready(fetch_ready), .stall(stall), .resolve_hold(resolve_hold), .external_redirect(external_redirect),
    .external_redirect_target(external_redirect_target),
    .fetch_valid_out(s_valid_out), .fetch_predicted_taken(s_pred_taken),
    .fetch_predicted_target(s_pred_target), .fetch_enable(s_fetch_enable),
    .pc_load(s_pc_load), .pc_load_value(s_pc_value), .buffer_flush(s_flush),
    .exec_slot_valid(exec_slot_valid), .exec_pc(exec_pc),
    .exec_branch_type(exec_branch_type), .exec_predicted_taken(4'b0),
    .exec_predicted_target(128'b0), .resolve_valid(resolve_valid),
    .resolve_taken(resolve_taken), .resolve_target(resolve_target),
    .mispredict(s_mis), .mispredict_target(s_mis_target), .mispredict_lane(s_mis_lane),
    .direction_error(s_dir), .target_error(s_tgt), .kill_mask(s_kill),
    .predictor_update(s_bp_upd), .btb_update(s_btb_upd));

always #5 clk = ~clk;

localparam [3:0] NONE = 4'd0, BEQ = 4'd1, BNE = 4'd2, BLT = 4'd3, JAL = 4'd7, JALR = 4'd8;

// ---------------- helpers ----------------
// Monta o grupo em execucao: base, tipos e previsoes (sem resolver).
task exec_group;
    input [31:0] base;
    input [15:0] types;
    input [3:0]  valid;
    begin
        exec_slot_valid = valid;
        exec_pc = {base + 32'd12, base + 32'd8, base + 32'd4, base};
        exec_branch_type = types;
        exec_predicted_taken = 0;
        exec_predicted_target = 0;
        resolve_valid = 0; resolve_taken = 0; resolve_target = 0;
    end
endtask

task idle_exec;
    begin
        exec_slot_valid = 0; resolve_valid = 0; resolve_taken = 0;
        exec_predicted_taken = 0;
    end
endtask

// Resolve um unico desvio tomado na lane `lane` (apenas lanes <= lane executam).
task resolve_taken_at;
    input [31:0] base;
    input [3:0]  btype;
    input integer lane;
    input [31:0] tgt;
    begin
        exec_group(base, {4{NONE}}, 4'b1111);
        exec_branch_type[lane*4 +: 4] = btype;
        resolve_valid = 4'b1111;
        resolve_taken[lane] = 1'b1;
        resolve_target[lane*32 +: 32] = tgt;
    end
endtask

task tick;
    begin
        @(posedge clk); #1;
        @(negedge clk);
    end
endtask

task expect_fetch;
    input [31:0] pc;
    input [3:0]  e_valid_out, e_pred;
    input        e_pc_load;
    input [31:0] e_pc_value;
    input [255:0] msg;
    begin
        fetch_pc = pc;
        #1;
        if (fetch_valid_out !== e_valid_out || fetch_predicted_taken !== e_pred ||
            pc_load !== e_pc_load || (e_pc_load && pc_load_value !== e_pc_value))
            $fatal(1, "%0s: pc=%h valid_out=%b pred=%b pc_load=%b value=%h, esperado %b %b %b %h",
                   msg, pc, fetch_valid_out, fetch_predicted_taken, pc_load, pc_load_value,
                   e_valid_out, e_pred, e_pc_load, e_pc_value);
    end
endtask

task expect_exec;
    input        e_mis;
    input [31:0] e_target;
    input        e_dir, e_tgt;
    input [3:0]  e_kill, e_bp, e_btb;
    input [255:0] msg;
    begin
        #1;
        if (mispredict !== e_mis || (e_mis && mispredict_target !== e_target) ||
            direction_error !== e_dir || target_error !== e_tgt ||
            kill_mask !== e_kill || predictor_update !== e_bp || btb_update !== e_btb)
            $fatal(1, "%0s: mis=%b target=%h dir=%b tgt=%b kill=%b bp_upd=%b btb_upd=%b",
                   msg, mispredict, mispredict_target, direction_error, target_error,
                   kill_mask, predictor_update, btb_update);
    end
endtask

integer lane;
initial begin
    @(posedge clk); #1; reset = 0;
    @(negedge clk);

    // ===== 1. apos reset: sem previsao, fetch sequencial =====
    expect_fetch(32'h0, 4'b1111, 4'b0000, 1'b0, 0, "reset sem previsao");
    if (fetch_enable !== 1'b1 || buffer_flush !== 1'b0) $fatal(1, "fetch_enable apos reset");
    fetch_valid = 4'b0111;   // fim da ROM: slot 3 inexistente
    expect_fetch(32'h0, 4'b0111, 4'b0000, 1'b0, 0, "fetch_valid repassado");
    fetch_valid = 4'b1111;

    // ===== 2. desvio previsto tomado em cada uma das 4 posicoes =====
    for (lane = 0; lane < 4; lane = lane + 1) begin
        // 1a execucao: previsto NT, tomado -> erro de direcao, treina.
        resolve_taken_at(32'h100 + lane*32'h10, BEQ, lane, 32'h400 + lane*32'h10);
        expect_exec(1, 32'h400 + lane*32'h10, 1, 0, 4'b1110 << lane,
                    4'b0001 << lane, 4'b0001 << lane, "treino por lane");
        if (mispredict_lane !== lane) $fatal(1, "mispredict_lane=%0d", mispredict_lane);
        tick;
        idle_exec;
        // Agora o fetch do grupo preve o desvio: slots mais jovens cortados.
        expect_fetch(32'h100 + lane*32'h10, 4'b1111 >> (3 - lane), 4'b0001 << lane,
                     1'b1, 32'h400 + lane*32'h10, "previsao por lane");
        if (fetch_predicted_target[lane*32 +: 32] !== 32'h400 + lane*32'h10)
            $fatal(1, "fetch_predicted_target lane %0d", lane);
    end

    // ===== 3. previsao correta nao gera recuperacao e treina =====
    // grupo 0x110 (desvio na lane 1, previsto T); executa com o mesmo alvo.
    exec_group(32'h110, {NONE, NONE, BEQ, NONE}, 4'b0011);
    exec_predicted_taken = 4'b0010; exec_predicted_target[63:32] = 32'h410;
    resolve_valid = 4'b0011; resolve_taken = 4'b0010; resolve_target[63:32] = 32'h410;
    expect_exec(0, 0, 0, 0, 4'b0000, 4'b0010, 4'b0010, "T previsto corretamente");
    tick; idle_exec;

    // ===== 4. previsto T, nao tomado -> recupera PC sequencial =====
    // 0x110: contador 11 apos o acerto; NT leva a 10 (ainda previsto T).
    exec_group(32'h110, {NONE, NONE, BEQ, NONE}, 4'b0011);
    exec_predicted_taken = 4'b0010; exec_predicted_target[63:32] = 32'h410;
    resolve_valid = 4'b0011;
    expect_exec(1, 32'h118, 1, 0, 4'b1100, 4'b0010, 4'b0000, "T->NT recupera pc+4");
    tick; idle_exec;
    expect_fetch(32'h110, 4'b0011, 4'b0010, 1'b1, 32'h410, "10 ainda preve T");
    // mais um NT: 10 -> 01, BTB continua com hit, mas o contador manda NT
    exec_group(32'h110, {NONE, NONE, BEQ, NONE}, 4'b0011);
    exec_predicted_taken = 4'b0010; exec_predicted_target[63:32] = 32'h410;
    resolve_valid = 4'b0011;
    tick; idle_exec;
    expect_fetch(32'h110, 4'b1111, 4'b0000, 1'b0, 0, "BTB hit + contador NT = sequencial");
    // NT previsto e NT real: sem recuperacao, BTB intocado
    exec_group(32'h110, {NONE, NONE, BEQ, NONE}, 4'b1111);
    resolve_valid = 4'b1111;
    expect_exec(0, 0, 0, 0, 4'b0000, 4'b0010, 4'b0000, "NT correto");
    tick; idle_exec;

    // ===== 5. varios desvios no mesmo grupo: o primeiro tomado encerra =====
    // grupo 0x120 ja tem desvio treinado na lane 2; treinar lane 3 (0x12C).
    resolve_taken_at(32'h120, BNE, 3, 32'h900);
    exec_branch_type[11:8] = BEQ;                 // lane 2 e desvio NT neste ciclo
    expect_exec(1, 32'h900, 1, 0, 4'b0000, 4'b1100, 4'b1000, "dois desvios, so a lane 3 tomada");
    tick; idle_exec;
    // lane 2 foi treinada NT: 10 -> 01; lane 3 agora preve T.
    expect_fetch(32'h120, 4'b1111, 4'b1000, 1'b1, 32'h900, "lane 2 NT, lane 3 T");
    // treina lane 2 de volta para T: as duas previstas T, vence a lane 2.
    resolve_taken_at(32'h120, BEQ, 2, 32'h420);
    tick; idle_exec;
    expect_fetch(32'h120, 4'b0111, 4'b0100, 1'b1, 32'h420, "primeiro tomado vence");

    // ===== 6. treino somente das lanes preservadas =====
    // lane 1 erra (NT->T); lane 3 tambem tomada, mas esta no caminho errado.
    exec_group(32'h200, {BEQ, NONE, BEQ, NONE}, 4'b1111);
    resolve_valid = 4'b1111; resolve_taken = 4'b1010;
    resolve_target = {32'h700, 32'h0, 32'h600, 32'h0};
    expect_exec(1, 32'h600, 1, 0, 4'b1100, 4'b0010, 4'b0010, "lane 3 nao treina");
    tick; idle_exec;
    expect_fetch(32'h200, 4'b0011, 4'b0010, 1'b1, 32'h600, "lane 1 aprendida");
    fetch_pc = 32'h20C; #1;
    if (fetch_predicted_taken[0] !== 1'b0) $fatal(1, "lane 3 nao deveria ter entrado no BTB");

    // ===== 7. JAL: incondicional, nao usa nem treina contador =====
    resolve_taken_at(32'h300, JAL, 2, 32'h040);           // JAL em 0x308
    expect_exec(1, 32'h040, 1, 0, 4'b1000, 4'b0000, 4'b0100, "JAL treina so o BTB");
    tick; idle_exec;
    // contador do indice de 0x308 continua 01 (NT) e mesmo assim o JAL e tomado
    expect_fetch(32'h300, 4'b0111, 4'b0100, 1'b1, 32'h040, "JAL previsto pelo BTB");
    if (dut.predictor.counters[((32'h308 >> 2) % 16)*2 +: 2] !== 2'b01)
        $fatal(1, "JAL alterou contador");

    // ===== 8. JALR: erro de destino =====
    resolve_taken_at(32'h340, JALR, 1, 32'h0A0);
    tick; idle_exec;
    expect_fetch(32'h340, 4'b0011, 4'b0010, 1'b1, 32'h0A0, "JALR previsto com alvo antigo");
    exec_group(32'h340, {NONE, NONE, JALR, NONE}, 4'b0011);
    exec_predicted_taken = 4'b0010; exec_predicted_target[63:32] = 32'h0A0;
    resolve_valid = 4'b0011; resolve_taken = 4'b0010; resolve_target[63:32] = 32'h0C0;
    expect_exec(1, 32'h0C0, 0, 1, 4'b1100, 4'b0000, 4'b0010, "JALR erro de destino");
    tick; idle_exec;
    expect_fetch(32'h340, 4'b0011, 4'b0010, 1'b1, 32'h0C0, "BTB com o novo alvo do JALR");

    // ===== 9. prioridades: stall, redirect, previsao =====
    // stall com fetch previsto: nada e buscado, PC parado.
    stall = 1;
    expect_fetch(32'h340, 4'b0011, 4'b0010, 1'b0, 0, "stall bloqueia previsao");
    if (fetch_enable !== 1'b0) $fatal(1, "stall deve bloquear fetch");
    // fila sem espaco tambem nao busca
    stall = 0; fetch_ready = 0;
    expect_fetch(32'h340, 4'b0011, 4'b0010, 1'b0, 0, "fila cheia");
    if (fetch_enable !== 1'b0) $fatal(1, "fila cheia deve bloquear fetch");
    // mispredict durante stall com grupo retido: redirect vence, treina, flush
    stall = 1; resolve_hold = 1;
    resolve_taken_at(32'h500, BLT, 0, 32'h580);
    expect_exec(1, 32'h580, 1, 0, 4'b1110, 4'b0001, 4'b0001, "mispredict com stall");
    if (pc_load !== 1'b1 || pc_load_value !== 32'h580 || buffer_flush !== 1'b1 ||
        fetch_enable !== 1'b0)
        $fatal(1, "redirect deve vencer o stall");
    tick; idle_exec;
    // grupo retido sem mispredict: nao treina (sera treinado depois)
    exec_group(32'h600, {NONE, NONE, NONE, BEQ}, 4'b1111);
    resolve_valid = 4'b1111;
    expect_exec(0, 0, 0, 0, 4'b0000, 4'b0000, 4'b0000, "grupo retido nao treina");
    // stall so do fetch nao bloqueia o treino (resolucao em EX registrado)
    resolve_hold = 0;
    expect_exec(0, 0, 0, 0, 4'b0000, 4'b0001, 4'b0000, "stall de fetch treina");
    stall = 0;
    expect_exec(0, 0, 0, 0, 4'b0000, 4'b0001, 4'b0000, "sem stall treina");
    tick; idle_exec;
    // redirect externo vence o mispredict e cancela o treino do ciclo
    fetch_ready = 1;
    external_redirect = 1; external_redirect_target = 32'hABC0;
    resolve_taken_at(32'h700, BEQ, 0, 32'h780);
    expect_exec(0, 0, 0, 0, 4'b0000, 4'b0000, 4'b0000, "redirect externo cancela");
    if (pc_load !== 1'b1 || pc_load_value !== 32'hABC0 || buffer_flush !== 1'b1)
        $fatal(1, "redirect externo deve carregar o PC");
    external_redirect = 0;
    idle_exec;

    // ===== 10. ENABLE = 0: nunca preve, recupera todo desvio tomado =====
    fetch_pc = 32'h100; #1;
    if (s_pred_taken !== 4'b0 || s_valid_out !== 4'b1111 || s_pc_load !== 1'b0)
        $fatal(1, "ENABLE=0 nao deve prever");
    resolve_taken_at(32'h100, BEQ, 0, 32'h400);
    #1;
    if (s_mis !== 1'b1 || s_mis_target !== 32'h400 || s_bp_upd !== 0 || s_btb_upd !== 0)
        $fatal(1, "ENABLE=0 deve recuperar sem treinar");

    $display("PASS branch_control");
    $finish;
end
endmodule
