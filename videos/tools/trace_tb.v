// Testbench de TRAÇO para a série audiovisual RAIN-V.
// NÃO é teste do RTL e não pertence a tests/: só instancia a CPU, carrega um
// programa e imprime sinais por ciclo. Não altera src/ nem tests/.
//
// Base: esqueleto validado em docs/videos/technical-validation.md §3
// (auditoria G1/G2). Mesmas convenções: clock #5, reset por 2 bordas,
// amostragem na borda de DESCIDA, ciclo 0 = primeiro ciclo após o reset.
// Diferença: saída em "chave=valor" (uma linha "T" por ciclo) com mais
// sinais do glossário de docs/architecture/rtl-reference.md §3, para
// videos/tools/extract_trace.py.
//
// Uso (da raiz do repositório):
//   iverilog -g2012 -s trace_tb -o /tmp/trace.out src/*.v videos/tools/trace_tb.v
//   vvp -n /tmp/trace.out +cycles=19                              (T1)
//   vvp -n /tmp/trace.out +hex=inputs/cpu/hazards.hex +cycles=40  (T2)
`timescale 1ns/1ps
module trace_tb;
reg clk=0, reset=1; always #5 clk=~clk;
wire [31:0] fetch_pc; wire [3:0] retire_valid; wire [127:0] retire_pc;
wire [31:0] perf_cycles, perf_retired, perf_branches, perf_correct_predictions;
wire [31:0] perf_mispredicts, perf_squashed, perf_stall_cycles, perf_empty_cycles, perf_redirects;
central_processing_unit #(.IMEM_WORDS(256)) dut(.*);
reg [1023:0] hex; integer c, i, ncyc;
initial begin
    #1;
    for (i = 0; i < 256; i = i + 1) dut.memory.ram.mem[i] = 32'b0;   // como cpu_program_tb.v:67
    if ($value$plusargs("hex=%s", hex)) $readmemh(hex, dut.fe.fetch_unit.rom);
    else begin  // T1: mesmo programa de tests/central_processing_unit_tb.v:43-56
        dut.fe.fetch_unit.rom[0]=32'h00100093;  dut.fe.fetch_unit.rom[1]=32'h00200113;
        dut.fe.fetch_unit.rom[2]=32'h00300193;  dut.fe.fetch_unit.rom[3]=32'h00400213;
        dut.fe.fetch_unit.rom[4]=32'h002082b3;  dut.fe.fetch_unit.rom[5]=32'h00328333;
        dut.fe.fetch_unit.rom[6]=32'h004303b3;  dut.fe.fetch_unit.rom[7]=32'h00000463;
        dut.fe.fetch_unit.rom[8]=32'h06300413;  dut.fe.fetch_unit.rom[9]=32'h00900493;
        dut.fe.fetch_unit.rom[10]=32'h00300593; dut.fe.fetch_unit.rom[11]=32'h00150513;
        dut.fe.fetch_unit.rom[12]=32'hfeb54ee3; dut.fe.fetch_unit.rom[13]=32'h0000006f;
    end
    // Conteúdo da ROM (palavras 0..63) para o JSON: o texto das instruções
    // é obtido por desmontagem, nunca digitado à mão.
    for (i = 0; i < 64; i = i + 1)
        $display("R pc=%h word=%h", i * 4, dut.fe.fetch_unit.rom[i]);
    if (!$value$plusargs("cycles=%d", ncyc)) ncyc = 20;
    repeat (2) @(posedge clk);
    #1 reset = 0;
    for (c = 0; c < ncyc; c = c + 1) begin
        @(negedge clk);
        // Vetores empacotados: lane 3 à esquerda (bits altos), como nas máscaras.
        $display("T c=%0d fpc=%h fen=%b fpt=%b occ=%0d dv=%b dpc=%h raw=%b iv=%b stall=%b fsrc=%b exv=%b expc=%h exres=%h extk=%b kill=%b mp=%b mpt=%h memv=%b mempc=%h wbe=%b wba=%b wbd=%h rv=%b rpc=%h",
            c, fetch_pc, dut.fe.fetch_enable, dut.fe.fetch_predicted_taken, dut.fe.queue.occupancy,
            dut.decoded_valid, dut.decoded_pcs, dut.raw_group, dut.issue_valid, dut.stall,
            dut.forward_source,
            dut.ex_valid, dut.ex_pc, dut.ex_result, dut.ex_lane_taken, dut.kill_mask,
            dut.mispredict, dut.mispredict_target,
            dut.mem_valid, dut.mem_pc,
            dut.wb_write_enable, dut.wb_write_address, dut.wb_write_data,
            retire_valid, retire_pc);
    end
    $finish;
end
endmodule
