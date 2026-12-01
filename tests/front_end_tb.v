`timescale 1ns/1ps
/* front_end (antes central_processing_unit "somente front-end"):
   fetch/decode, consumo parcial, fetch continuo, backpressure da fila,
   stall, redirect/flush e refetch. Com resolve_* = 0 nada e previsto.
   Mudanca de protocolo: o consumo parcial agora e reabastecido pela fila
   (antes a janela ficava com os 2 slots restantes ate esvaziar). */
module front_end_tb;
reg clk=0,reset=1,stall=0,redirect=0;
reg [31:0] redirect_target=0;
reg [2:0] issue_count=0;
wire [31:0] pc;
wire [127:0] decoded_instructions,decoded_pcs,decoded_immediate;
wire [3:0] decoded_valid,decoded_uses_rs1,decoded_uses_rs2,decoded_reg_write,decoded_mem_read,decoded_mem_write,decoded_alu_src_imm,decoded_illegal;
wire [19:0] decoded_rs1,decoded_rs2,decoded_rd,decoded_alu_op;
wire [7:0] decoded_wb_sel;wire [15:0] decoded_branch_type;
// Resolucao de desvios desligada: o front-end busca sempre em sequencia.
reg [3:0] resolve_valid=0, resolve_taken=0, resolve_predicted_taken=0;
reg [127:0] resolve_target=0, resolve_pc=0, resolve_predicted_target=0;
reg [15:0] resolve_branch_type=0; reg resolve_hold=0;
wire [3:0] decoded_predicted_taken, branch_kill_mask; wire [127:0] decoded_predicted_target;
wire branch_mispredict, fetch_predicted_redirect; wire [31:0] branch_mispredict_target;
wire [1:0] branch_mispredict_lane;
front_end #(.IMEM_WORDS(16)) dut(.*);
always #5 clk=~clk;
initial begin
 $dumpfile("target/wave.vcd");$dumpvars(0,front_end_tb);
 dut.fetch_unit.rom[0]=32'h003100b3;
 dut.fetch_unit.rom[1]=32'hfff00093;
 @(negedge clk);reset=0;
 @(posedge clk);#1;
 if(pc!=16 || decoded_valid!=15 || decoded_instructions[31:0]!=32'h003100b3 || decoded_rd[4:0]!=1) $fatal(1,"fetch/decode");
 if(decoded_predicted_taken!==0) $fatal(1,"nada previsto com tabelas vazias");
 @(negedge clk);issue_count=2;
 @(posedge clk);#1;
 // consumo parcial: 2 retirados; a fila ja tem o grupo seguinte (fetch continuo)
 if(decoded_valid!=15 || decoded_pcs!=={32'h14,32'h10,32'hC,32'h8} || pc!=32) $fatal(1,"issue parcial");
 // backpressure: 6 entradas ocupadas (< 4 livres) -> fetch parado em 0x20
 @(negedge clk);issue_count=0;
 repeat(3) @(posedge clk); #1;
 if(pc!=32'h20 || decoded_pcs[31:0]!=8 || decoded_valid!=15) $fatal(1,"backpressure: pc=%h",pc);
 // stall retem a janela mesmo com issue_count
 @(negedge clk);issue_count=4;stall=1;
 @(posedge clk);#1;
 if(decoded_pcs[31:0]!=8) $fatal(1,"stall");
 @(negedge clk);stall=0;
 @(posedge clk);#1;
 // 4 de 6 retirados; nesta borda ainda nao havia 4 livres para o push
 if(decoded_pcs[63:0]!=={32'h1C,32'h18} || decoded_valid!=4'b0011) $fatal(1,"consumo apos stall");
 @(negedge clk);issue_count=0;redirect=1;redirect_target=32'h20;
 @(posedge clk);#1;
 if(pc!=32'h20 || decoded_valid!=0) $fatal(1,"redirect/flush");
 @(negedge clk);redirect=0;
 @(posedge clk);#1;
 if(decoded_pcs[31:0]!=32'h20 || decoded_valid!=15) $fatal(1,"refetch");
 $display("PASS front_end");$finish;
end
endmodule
