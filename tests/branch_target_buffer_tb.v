`timescale 1ns/1ps
/* branch_target_buffer: reset, miss inicial, insercao, hit, atualizacao de
   destino, colisao de indice com substituicao, diferenciacao por tag, 4
   consultas paralelas, 4 escritas no mesmo ciclo (e no mesmo indice: lane
   mais jovem vence), consulta durante escrita (read-before-write).
*/
module branch_target_buffer_tb;
localparam ENTRIES = 4;            // indice = PC[3:2]; 0x10 colide com 0x00
reg clk = 0, reset = 1;
reg [127:0] lookup_pc = 0;
wire [3:0] hit;
wire [127:0] target;
wire [7:0] kind;
reg [3:0] update_valid = 0;
reg [127:0] update_pc = 0, update_target = 0;
reg [7:0] update_kind = 0;

branch_target_buffer #(.ENTRIES(ENTRIES)) dut (.*);

always #5 clk = ~clk;

task expect_lookup;
    input [31:0] pc;
    input        e_hit;
    input [31:0] e_target;
    input [1:0]  e_kind;
    input [255:0] msg;
    begin
        lookup_pc[31:0] = pc;
        #1;
        if (hit[0] !== e_hit || (e_hit && (target[31:0] !== e_target || kind[1:0] !== e_kind)))
            $fatal(1, "%0s: pc=%h hit=%b target=%h kind=%0d, esperado hit=%b target=%h kind=%0d",
                   msg, pc, hit[0], target[31:0], kind[1:0], e_hit, e_target, e_kind);
        if (!e_hit && (target[31:0] !== 32'b0 || kind[1:0] !== 2'b0))
            $fatal(1, "%0s: miss deve devolver target/kind 0", msg);
    end
endtask

task write_entry;
    input [31:0] pc, tgt;
    input [1:0]  knd;
    begin
        @(negedge clk);
        update_valid = 4'b0001; update_pc[31:0] = pc;
        update_target[31:0] = tgt; update_kind[1:0] = knd;
        @(posedge clk); #1;
        update_valid = 0;
    end
endtask

integer k;
initial begin
    @(posedge clk); #1; reset = 0;

    // ---- miss inicial em todas as entradas ----
    for (k = 0; k < 16; k = k + 1)
        expect_lookup(k*4, 1'b0, 0, 0, "miss inicial");

    // ---- insercao e hit ----
    write_entry(32'h0000_0008, 32'h0000_0040, 2'd0);
    expect_lookup(32'h0000_0008, 1'b1, 32'h40, 2'd0, "hit apos insercao");
    expect_lookup(32'h0000_000C, 1'b0, 0, 0, "vizinho continua miss");

    // ---- atualizacao de destino (mesma tag) ----
    write_entry(32'h0000_0008, 32'h0000_0080, 2'd2);
    expect_lookup(32'h0000_0008, 1'b1, 32'h80, 2'd2, "destino atualizado");

    // ---- diferenciacao por tag: 0x18 tem o indice de 0x08 ----
    expect_lookup(32'h0000_0018, 1'b0, 0, 0, "tag diferente = miss");
    expect_lookup(32'h1000_0008, 1'b0, 0, 0, "tag alta diferente = miss");

    // ---- colisao e substituicao (mapeamento direto) ----
    write_entry(32'h0000_0018, 32'h0000_0100, 2'd1);
    expect_lookup(32'h0000_0018, 1'b1, 32'h100, 2'd1, "nova entrada apos colisao");
    expect_lookup(32'h0000_0008, 1'b0, 0, 0, "entrada antiga substituida");

    // ---- 4 consultas paralelas ----
    write_entry(32'h0000_0000, 32'h0000_0200, 2'd0);
    lookup_pc = {32'h0C, 32'h18, 32'h04, 32'h00};
    #1;
    if (hit !== 4'b0101 || target[31:0] !== 32'h200 || target[95:64] !== 32'h100 ||
        target[63:32] !== 0 || target[127:96] !== 0 || kind !== 8'b00_01_00_00)
        $fatal(1, "consulta 4-wide: hit=%b target=%h kind=%b", hit, target, kind);

    // ---- 4 escritas no mesmo ciclo em indices distintos ----
    @(negedge clk);
    update_valid = 4'b1111;
    update_pc = {32'h2C, 32'h28, 32'h24, 32'h20};
    update_target = {32'hD0, 32'hC0, 32'hB0, 32'hA0};
    update_kind = {2'd2, 2'd1, 2'd0, 2'd0};
    // consulta no mesmo ciclo ainda ve o conteudo antigo
    lookup_pc = {32'h2C, 32'h28, 32'h24, 32'h20};
    #1;
    if (hit !== 4'b0000) $fatal(1, "read-before-write: hit=%b", hit);
    @(posedge clk); #1;
    update_valid = 0;
    if (hit !== 4'b1111 || target !== {32'hD0, 32'hC0, 32'hB0, 32'hA0} ||
        kind !== {2'd2, 2'd1, 2'd0, 2'd0})
        $fatal(1, "4 escritas paralelas: hit=%b target=%h", hit, target);

    // ---- duas escritas no mesmo indice no mesmo ciclo: lane mais jovem vence ----
    @(negedge clk);
    update_valid = 4'b0101;
    update_pc = {32'h0, 32'h30, 32'h0, 32'h20};
    update_target = {32'h0, 32'h333, 32'h0, 32'h111};
    update_kind = {2'd0, 2'd2, 2'd0, 2'd1};
    @(posedge clk); #1;
    update_valid = 0;
    expect_lookup(32'h30, 1'b1, 32'h333, 2'd2, "lane mais jovem vence");
    expect_lookup(32'h20, 1'b0, 0, 0, "lane antiga sobrescrita");

    // ---- reset limpa os validos ----
    @(negedge clk); reset = 1;
    @(posedge clk); #1; reset = 0;
    for (k = 0; k < 16; k = k + 1)
        expect_lookup(k*4, 1'b0, 0, 0, "miss apos reset");

    $display("PASS branch_target_buffer");
    $finish;
end
endmodule
