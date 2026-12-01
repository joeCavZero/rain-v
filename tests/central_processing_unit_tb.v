`timescale 1ns/1ps
/* CPU completa: comportamento ciclo a ciclo (cronograma de aposentadoria)
   para um programa curto que exercita, em ordem:
     0x00-0x0C  4 ADDI independentes  -> aposentam no MESMO ciclo (4-wide)
     0x10-0x18  cadeia RAW x5->x6->x7 -> 1 por ciclo (forwarding de EX)
     0x1C       beq tomado, previsto NT (BTB vazio) -> mispredict em EX;
                0x20 (caminho errado, mesmo grupo) anulado, nunca aposenta
     0x2C-0x30  laco de 3 voltas: 1a volta erra (NT->T), 2a volta e
                PREVISTA tomada (fetch segue o alvo sem bolha), saida erra
                (T->NT)
     0x34       halt (jal x0, 0)
   O cronograma esperado vem da analise do pipeline IF|fila|IS|EX|MEM/WB
   (ver docs/CPU_INTEGRATION.md, "Exemplos ciclo a ciclo"). */
module central_processing_unit_tb;
reg clk=0, reset=1; always #5 clk=~clk;
wire [31:0] fetch_pc; wire [3:0] retire_valid; wire [127:0] retire_pc;
wire [31:0] perf_cycles, perf_retired, perf_branches, perf_correct_predictions;
wire [31:0] perf_mispredicts, perf_squashed, perf_stall_cycles, perf_empty_cycles, perf_redirects;
central_processing_unit #(.IMEM_WORDS(64)) dut(.*);

// cronograma: ciclo (0 = primeiro apos o reset) -> mascara e PCs aposentados
reg [3:0] expected_mask [0:18];
reg [127:0] expected_pcs [0:18];
integer c, lane;
task at; input integer cycle; input [3:0] mask; input [127:0] pcs;
    begin expected_mask[cycle] = mask; expected_pcs[cycle] = pcs; end
endtask

initial begin
    for (c = 0; c < 19; c = c + 1) at(c, 4'b0000, 128'b0);
    at(3,  4'b1111, {32'h0C, 32'h08, 32'h04, 32'h00});
    at(4,  4'b0001, {96'b0, 32'h10});
    at(5,  4'b0001, {96'b0, 32'h14});
    at(6,  4'b0011, {64'b0, 32'h1C, 32'h18});
    at(9,  4'b0111, {32'b0, 32'h2C, 32'h28, 32'h24});
    at(10, 4'b0001, {96'b0, 32'h30});
    at(13, 4'b0001, {96'b0, 32'h2C});
    at(14, 4'b0011, {64'b0, 32'h2C, 32'h30});
    at(15, 4'b0001, {96'b0, 32'h30});
    at(18, 4'b0001, {96'b0, 32'h34});

    #1;
    dut.fe.fetch_unit.rom[0]=32'h00100093;  // addi x1,x0,1
    dut.fe.fetch_unit.rom[1]=32'h00200113;  // addi x2,x0,2
    dut.fe.fetch_unit.rom[2]=32'h00300193;  // addi x3,x0,3
    dut.fe.fetch_unit.rom[3]=32'h00400213;  // addi x4,x0,4
    dut.fe.fetch_unit.rom[4]=32'h002082b3;  // add  x5,x1,x2
    dut.fe.fetch_unit.rom[5]=32'h00328333;  // add  x6,x5,x3
    dut.fe.fetch_unit.rom[6]=32'h004303b3;  // add  x7,x6,x4
    dut.fe.fetch_unit.rom[7]=32'h00000463;  // beq  x0,x0,0x24
    dut.fe.fetch_unit.rom[8]=32'h06300413;  // addi x8,x0,99   (caminho errado)
    dut.fe.fetch_unit.rom[9]=32'h00900493;  // addi x9,x0,9
    dut.fe.fetch_unit.rom[10]=32'h00300593; // addi x11,x0,3
    dut.fe.fetch_unit.rom[11]=32'h00150513; // L: addi x10,x10,1
    dut.fe.fetch_unit.rom[12]=32'hfeb54ee3; // blt  x10,x11,L
    dut.fe.fetch_unit.rom[13]=32'h0000006f; // halt
    repeat (2) @(posedge clk);
    #1 reset = 0;

    for (c = 0; c < 19; c = c + 1) begin
        @(negedge clk);
        if (retire_valid !== expected_mask[c])
            $fatal(1, "ciclo %0d: retire_valid=%b, esperado %b", c, retire_valid, expected_mask[c]);
        for (lane = 0; lane < 4; lane = lane + 1)
            if (expected_mask[c][lane] && retire_pc[lane*32 +: 32] !== expected_pcs[c][lane*32 +: 32])
                $fatal(1, "ciclo %0d lane %0d: pc=%h, esperado %h", c, lane,
                       retire_pc[lane*32 +: 32], expected_pcs[c][lane*32 +: 32]);
        // ciclo 12: fetch ja seguiu o alvo previsto do blt (30 -> 2C -> 30)
        if (c == 12 && (dut.decoded_valid !== 4'b0111 ||
                        dut.decoded_pcs[95:0] !== {32'h30, 32'h2C, 32'h30}))
            $fatal(1, "ciclo 12: janela %b %h nao segue a previsao", dut.decoded_valid,
                   dut.decoded_pcs);
    end
    @(posedge clk); #1;
    if (dut.registers.registers[5] !== 3 || dut.registers.registers[6] !== 6 ||
        dut.registers.registers[7] !== 10 || dut.registers.registers[8] !== 0 ||
        dut.registers.registers[9] !== 9 || dut.registers.registers[10] !== 3)
        $fatal(1, "estado final incorreto");
    // beq, 1a volta, saida do laco e o halt erram; a 2a volta acerta.
    if (perf_mispredicts !== 4 || perf_correct_predictions !== 1)
        $fatal(1, "mispredicts=%0d corretas=%0d", perf_mispredicts, perf_correct_predictions);
    if (perf_retired !== 17 || perf_cycles !== 19)
        $fatal(1, "retired=%0d cycles=%0d", perf_retired, perf_cycles);
    $display("PASS central_processing_unit");
    $finish;
end
endmodule
