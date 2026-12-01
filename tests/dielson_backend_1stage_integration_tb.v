`timescale 1ns/1ps
/* Integracao do controle superescalar (Dielson) com um backend de 1 estagio:
 * a instrucao emitida no ciclo t calcula o resultado em t e o escreve no
 * register_bank na borda que encerra t+1 (estagio WB). Este testbench
 * estava referenciado em scripts/test_dielson.sh mas nunca foi commitado;
 * foi reconstruido a partir das responsabilidades descritas nos modulos.
 *
 * Modulos reais: dependency_checker, hazard_detection_unit,
 * forwarding_unit, issue_unit, pipeline_control (INFLIGHT_STAGES = 1,
 * rastro das escritas em WB) e register_bank. O testbench faz o papel da
 * fila de instrucoes (janela de 4, consumo do prefixo emitido) e da ALU.
 *
 * Operacoes: ADD rd=rs1+rs2, ADDI rd=rs1+imm, LOAD rd=dmem[imm] (o dado so
 * chega no fim do WB: escrita pendente SEM dado, nao encaminhavel),
 * ILLEGAL (no-op consumido sem executar).
 *
 * Regra de composicao verificada aqui (e usada na CPU completa): o rastro
 * do pipeline_control numera os slots por lane (lane 0 = mais antiga do
 * grupo), mas o forwarding_unit prioriza a fonte de MENOR indice como a
 * mais recente. As fontes sao entregues com as lanes invertidas (fonte 0 =
 * lane 3) e uma escrita superada por outra mais jovem do mesmo rd e
 * descartada; senao um WAW no grupo encaminharia o valor antigo.
 *
 * Verifica: emissao 4-wide de independentes, RAW no grupo (prefixo),
 * forwarding do WB sem stall, load-use com stall_request/stall_out,
 * redirect silenciando o stall, ilegal consumido, WAW no grupo (mais
 * jovem vence no banco e no forwarding), x0, rastro do pipeline_control
 * igual ao estagio WB e estado final igual ao modelo sequencial.
 */
module dielson_backend_1stage_integration_tb;
reg clk = 0, reset = 1;
always #5 clk = ~clk;

localparam OP_ADD = 0, OP_ADDI = 1, OP_LOAD = 2, OP_ILLEGAL = 3;
localparam N = 24;
reg [1:0]  op   [0:N-1];
reg [4:0]  prd  [0:N-1], prs1 [0:N-1], prs2 [0:N-1];
reg [31:0] pimm [0:N-1];
reg [31:0] dmem [0:7];
integer issue_cycle [0:N-1];

task instr;
    input integer k; input [1:0] o; input [4:0] d, s1, s2; input [31:0] imm;
    begin op[k] = o; prd[k] = d; prs1[k] = s1; prs2[k] = s2; pimm[k] = imm; end
endtask

// ---------------- janela ----------------
integer pointer;
reg [3:0] valid, uses_rs1, uses_rs2, reg_write, illegal, is_load;
reg [19:0] rs1, rs2, rd;
reg [127:0] imm;
integer wi, wk;
always @(*) begin
    valid = 0; uses_rs1 = 0; uses_rs2 = 0; reg_write = 0; illegal = 0; is_load = 0;
    rs1 = 0; rs2 = 0; rd = 0; imm = 0;
    for (wi = 0; wi < 4; wi = wi + 1) begin
        wk = pointer + wi;
        if (wk < N) begin
            valid[wi] = 1;
            rd[wi*5 +: 5] = prd[wk]; rs1[wi*5 +: 5] = prs1[wk]; rs2[wi*5 +: 5] = prs2[wk];
            imm[wi*32 +: 32] = pimm[wk];
            illegal[wi] = op[wk] == OP_ILLEGAL;
            is_load[wi] = op[wk] == OP_LOAD;
            reg_write[wi] = !illegal[wi];
            uses_rs1[wi] = op[wk] == OP_ADD || op[wk] == OP_ADDI;
            uses_rs2[wi] = op[wk] == OP_ADD;
        end
    end
end

// ---------------- controle (modulos reais) ----------------
wire [3:0] raw_group, waw_group;
dependency_checker deps (.valid(valid), .uses_rs1(uses_rs1), .uses_rs2(uses_rs2),
    .reg_write(reg_write), .rs1(rs1), .rs2(rs2), .rd(rd),
    .raw_dependency(raw_group), .waw_dependency(waw_group));

reg  redirect = 0;
wire stall_out, redirect_out;
wire [31:0] redirect_target_out;
wire [7:0] inflight_valid;
wire [39:0] inflight_rd;
wire [3:0] issue_valid, consumed;
wire [2:0] issue_count;
wire stall_request;
wire [3:0] push_valid;
pipeline_control #(.INFLIGHT_STAGES(1)) control (
    .clk(clk), .reset(reset), .redirect(redirect), .redirect_target(32'h40),
    .stall_request(stall_request), .push_valid(push_valid), .push_rd(rd),
    .stall_out(stall_out), .redirect_out(redirect_out),
    .redirect_target_out(redirect_target_out),
    .inflight_valid(inflight_valid), .inflight_rd(inflight_rd));

// estagio WB (1 estagio de backend)
reg [3:0] wb_valid, wb_reg_write, wb_is_load;
reg [19:0] wb_rd;
reg [127:0] wb_data;

// fontes: lanes invertidas + escrita superada descartada
reg [7:0] source_pending, source_forward;
reg [39:0] source_rd;
reg [255:0] source_data;
integer p, q, lane;
always @(*) begin
    source_pending = 0; source_forward = 0; source_rd = 0; source_data = 0;
    for (p = 0; p < 4; p = p + 1) begin
        lane = 3 - p;
        source_pending[p] = inflight_valid[lane];
        source_rd[p*5 +: 5] = inflight_rd[lane*5 +: 5];
        source_data[p*32 +: 32] = wb_data[lane*32 +: 32];
    end
    for (p = 1; p < 4; p = p + 1)
        for (q = 0; q < p; q = q + 1)
            if (source_pending[q] && source_rd[q*5 +: 5] == source_rd[p*5 +: 5])
                source_pending[p] = 0;
    for (p = 0; p < 4; p = p + 1)
        source_forward[p] = source_pending[p] && !wb_is_load[3 - p];
end

wire [31:0] rs1_mask, rs2_mask, waw_mask;
wire [3:0] pending_rs1, pending_rs2, pending_waw;
hazard_detection_unit #(.PENDINGS(8)) hazards (
    .uses_rs1(uses_rs1), .uses_rs2(uses_rs2), .reg_write(reg_write),
    .rs1(rs1), .rs2(rs2), .rd(rd), .pending_valid(source_pending), .pending_rd(source_rd),
    .rs1_mask(rs1_mask), .rs2_mask(rs2_mask), .waw_mask(waw_mask),
    .pending_rs1(pending_rs1), .pending_rs2(pending_rs2), .pending_waw(pending_waw));

wire [255:0] bank_read;
wire [3:0] wb_write_enable = wb_valid & wb_reg_write;
register_bank registers (.clk(clk), .reset(reset), .read_addresses({rs2, rs1}),
    .read_data(bank_read), .write_enable(wb_write_enable),
    .write_addresses(wb_rd), .write_data(wb_data));

wire [127:0] rs1_values, rs2_values;
wire [3:0] rs1_forwarded, rs2_forwarded, rs1_resolved, rs2_resolved;
forwarding_unit #(.SOURCES(8)) forwarding (
    .uses_rs1(uses_rs1), .uses_rs2(uses_rs2), .rs1(rs1), .rs2(rs2),
    .rs1_bank(bank_read[127:0]), .rs2_bank(bank_read[255:128]),
    .pending_rs1(pending_rs1), .pending_rs2(pending_rs2),
    .source_valid(source_forward), .source_rd(source_rd), .source_data(source_data),
    .rs1_values(rs1_values), .rs2_values(rs2_values),
    .rs1_forwarded(rs1_forwarded), .rs2_forwarded(rs2_forwarded),
    .rs1_resolved(rs1_resolved), .rs2_resolved(rs2_resolved));

issue_unit issue (.group_valid(valid), .illegal(illegal), .raw_group(raw_group),
    .rs1_resolved(rs1_resolved), .rs2_resolved(rs2_resolved),
    .issue_valid(issue_valid), .consumed(consumed), .issue_count(issue_count),
    .stall_request(stall_request));

// contrato do pipeline_control: push filtrado (valid && reg_write && rd != 0)
assign push_valid = issue_valid & reg_write &
    {rd[19:15] != 0, rd[14:10] != 0, rd[9:5] != 0, rd[4:0] != 0};

// ---------------- "ALU" ----------------
reg [127:0] result;
integer ai, ak;
always @(*) begin
    result = 0;
    for (ai = 0; ai < 4; ai = ai + 1) begin
        ak = pointer + ai;
        if (ak < N)
            case (op[ak])
                OP_ADD:  result[ai*32 +: 32] = rs1_values[ai*32 +: 32] + rs2_values[ai*32 +: 32];
                OP_ADDI: result[ai*32 +: 32] = rs1_values[ai*32 +: 32] + pimm[ak];
                OP_LOAD: result[ai*32 +: 32] = dmem[pimm[ak]];
                default: result[ai*32 +: 32] = 0;
            endcase
    end
end

integer cycle, stalls, pi;
always @(posedge clk) begin
    if (reset) begin
        pointer <= 0; wb_valid <= 0; cycle <= 0; stalls <= 0;
    end else begin
        cycle <= cycle + 1;
        if (stall_request) stalls <= stalls + 1;
        for (pi = 0; pi < 4; pi = pi + 1)
            if (consumed[pi]) issue_cycle[pointer + pi] = cycle;
        pointer <= pointer + issue_count;
        wb_valid <= issue_valid;
        wb_reg_write <= reg_write & issue_valid;
        wb_is_load <= is_load;
        wb_rd <= rd;
        wb_data <= result;
    end
end

// O rastro do pipeline_control deve espelhar o estagio WB.
always @(negedge clk)
    if (!reset && (inflight_valid[3:0] !== (wb_valid & wb_reg_write & {
            wb_rd[19:15] != 0, wb_rd[14:10] != 0, wb_rd[9:5] != 0, wb_rd[4:0] != 0}) ||
        inflight_valid[7:4] !== 4'b0))
        $fatal(1, "rastro inflight %b difere do estagio WB (valid=%b regw=%b rd=%h t=%0t)", inflight_valid, wb_valid, wb_reg_write, wb_rd, $time);

// redirect silencia o stall (verificado no ciclo de load-use)
reg checked_redirect = 0;
always @(negedge clk)
    if (!reset && stall_request && !checked_redirect) begin
        if (stall_out !== 1'b1) $fatal(1, "stall_request sem stall_out");
        redirect = 1; #1;
        if (stall_out !== 1'b0 || redirect_out !== 1'b1 || redirect_target_out !== 32'h40)
            $fatal(1, "redirect deveria silenciar o stall");
        redirect = 0; checked_redirect = 1;
    end

// ---------------- modelo sequencial ----------------
reg [31:0] golden [0:31];
integer r, k;
initial begin
    for (r = 0; r < 8; r = r + 1) dmem[r] = 32'h1000 + r * 16;
    // grupo de 4 independentes
    instr(0,  OP_ADDI, 1, 0, 0, 5);
    instr(1,  OP_ADDI, 2, 0, 0, 7);
    instr(2,  OP_ADDI, 3, 0, 0, 11);
    instr(3,  OP_ADDI, 4, 0, 0, 13);
    // RAW no grupo; o segundo usa x10 encaminhado do WB, sem stall
    instr(4,  OP_ADD,  10, 1, 2, 0);
    instr(5,  OP_ADD,  11, 10, 10, 0);
    // load-use: x12 so existe no fim do WB -> stall
    instr(6,  OP_LOAD, 12, 0, 0, 3);
    instr(7,  OP_ADD,  13, 12, 1, 0);
    // ilegal consumido sem efeito, emissao segue
    instr(8,  OP_ILLEGAL, 20, 0, 0, 0);
    instr(9,  OP_ADDI, 14, 0, 0, 1);
    instr(10, OP_ADDI, 14, 0, 0, 2);     // WAW no grupo: mais jovem vence
    instr(11, OP_ADD,  15, 14, 14, 0);   // RAW: precisa do x14 = 2
    // WAW com load mais jovem NO MESMO GRUPO (12 e 13): o leitor (14) tem
    // as duas escritas em WB e precisa esperar o load, nao usar o ADDI
    instr(12, OP_ADDI, 17, 0, 0, 3);
    instr(13, OP_LOAD, 17, 0, 0, 5);
    instr(14, OP_ADD,  18, 17, 0, 0);
    // x0 nunca muda
    instr(15, OP_ADDI, 0, 0, 0, 9);
    instr(16, OP_ADD,  16, 0, 0, 0);
    // independentes de novo
    instr(17, OP_ADDI, 21, 1, 0, 1);
    instr(18, OP_ADDI, 22, 2, 0, 1);
    instr(19, OP_ADDI, 23, 3, 0, 1);
    instr(20, OP_ADDI, 24, 4, 0, 1);
    instr(21, OP_ADD,  25, 21, 22, 0);
    instr(22, OP_ADD,  26, 25, 23, 0);
    instr(23, OP_ADD,  27, 26, 24, 0);

    for (r = 0; r < 32; r = r + 1) golden[r] = 0;
    for (k = 0; k < N; k = k + 1) begin
        case (op[k])
            OP_ADD:  if (prd[k]) golden[prd[k]] = golden[prs1[k]] + golden[prs2[k]];
            OP_ADDI: if (prd[k]) golden[prd[k]] = golden[prs1[k]] + pimm[k];
            OP_LOAD: if (prd[k]) golden[prd[k]] = dmem[pimm[k]];
            default: ;
        endcase
        issue_cycle[k] = -1;
    end

    repeat (2) @(posedge clk);
    #1 reset = 0;
    while (pointer < N) begin
        @(posedge clk); #1;
        if (cycle > 100) $fatal(1, "emissao travou em %0d", pointer);
    end
    repeat (2) @(posedge clk); #1;

    // ---- emissao ----
    if (!(issue_cycle[0] == issue_cycle[3]))
        $fatal(1, "4 independentes deveriam sair no mesmo ciclo");
    if (issue_cycle[5] != issue_cycle[4] + 1)
        $fatal(1, "RAW no grupo com forwarding: 1 ciclo (%0d -> %0d)",
               issue_cycle[4], issue_cycle[5]);
    if (issue_cycle[7] != issue_cycle[6] + 2)
        $fatal(1, "load-use: 2 ciclos (%0d -> %0d)", issue_cycle[6], issue_cycle[7]);
    if (issue_cycle[8] != issue_cycle[7] || issue_cycle[9] != issue_cycle[7])
        $fatal(1, "ilegal deve ser consumido junto e nao parar o prefixo");
    if (issue_cycle[12] != issue_cycle[13])
        $fatal(1, "cenario invalido: as duas escritas de x17 devem sair juntas");
    if (issue_cycle[14] != issue_cycle[13] + 2)
        $fatal(1, "leitor de x17 deve esperar o load (WAW com load)");
    if (stalls < 2) $fatal(1, "esperava stalls de load-use, houve %0d", stalls);
    if (!checked_redirect) $fatal(1, "redirect x stall nao exercitado");

    // ---- estado final ----
    for (r = 1; r < 32; r = r + 1)
        if (registers.registers[r] !== golden[r])
            $fatal(1, "x%0d = %h, esperado %h", r, registers.registers[r], golden[r]);
    if (registers.registers[20] !== 0) $fatal(1, "ilegal escreveu");

    $display("PASS dielson_backend_1stage_integration");
    $finish;
end
endmodule
