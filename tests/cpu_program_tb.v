`timescale 1ns/1ps
/* Teste end-to-end da CPU completa (central_processing_unit) com um
 * programa RV32I real e referencia de um simulador ISA independente
 * (scripts/gen_cpu_programs.py).
 *
 * Uso: vvp <bin> +program=<nome> [+min_ipc_bp=<x100>] [+expect_gain]
 *                [+expect_4wide] [+max_ipc=<x100>]
 *
 * Duas CPUs rodam o mesmo programa: BRANCH_PREDICTION = 1 e = 0
 * (predicao estatica not-taken). Para cada uma, com $fatal em qualquer
 * divergencia:
 *   - cada instrucao aposentada (retire_valid/retire_pc) tem o PC do traco
 *     de referencia, em ordem: nada perdido, duplicado, reordenado ou do
 *     caminho errado; depois do traco, a proxima e o halt;
 *   - estado final: x0..x31 e TODA a memoria de dados iguais a referencia;
 *   - contadores da CPU iguais a contagem independente do testbench
 *     (ciclos e aposentadorias) e coerentes entre si;
 * e entre as duas: mesmo estado arquitetural.
 * Imprime uma linha "RESULT" por configuracao para o script de benchmark.
 */
module cpu_run #(
    parameter BRANCH_PREDICTION = 1,
    parameter MAX_TRACE = 4096
) (
    input  wire        clk,
    input  wire        reset,
    output reg         done,
    output reg  [31:0] cycles,
    output reg  [31:0] retired,
    output reg  [31:0] width_histogram_4,   // ciclos com 4 aposentadorias
    output reg  [31:0] max_width
);
    wire [31:0] fetch_pc;
    wire [3:0] retire_valid;
    wire [127:0] retire_pc;
    wire [31:0] perf_cycles, perf_retired, perf_branches, perf_correct_predictions;
    wire [31:0] perf_mispredicts, perf_squashed, perf_stall_cycles, perf_empty_cycles;
    wire [31:0] perf_redirects;

    central_processing_unit #(
        .IMEM_WORDS(256), .DMEM_WORDS(256), .BRANCH_PREDICTION(BRANCH_PREDICTION)
    ) dut (.*);

    reg [31:0] expected_trace [0:MAX_TRACE-1];
    reg [31:0] expected_state [0:289];   // 32 regs, 256 words, tamanho, halt
    integer trace_length;
    reg [31:0] halt_pc;
    reg [1023:0] program_name, path;
    integer i;

    initial begin
        if (!$value$plusargs("program=%s", program_name))
            $fatal(1, "faltou +program=<nome>");
        $sformat(path, "inputs/cpu/%0s.state.hex", program_name);
        $readmemh(path, expected_state);
        trace_length = expected_state[288];
        halt_pc = expected_state[289];
        if (trace_length < 1 || trace_length > MAX_TRACE)
            $fatal(1, "traco de referencia invalido: %0d", trace_length);
        $sformat(path, "inputs/cpu/%0s.trace.hex", program_name);
        $readmemh(path, expected_trace, 0, trace_length - 1);
        // ROM e RAM carregadas enquanto o reset esta ativo (depois do
        // initial do instruction_fetch, que preenche a ROM com NOP).
        #1;
        $sformat(path, "inputs/cpu/%0s.hex", program_name);
        $readmemh(path, dut.fe.fetch_unit.rom);
        for (i = 0; i < 256; i = i + 1) dut.memory.ram.mem[i] = 32'b0;
    end

    // ---- aposentadoria em ordem ----
    integer position, lane, count;
    always @(posedge clk) begin
        if (reset) begin
            done = 0; position = 0; cycles = 0; retired = 0;
            width_histogram_4 = 0; max_width = 0;
        end else if (!done) begin
            cycles = cycles + 1;
            if (cycles > 20000) $fatal(1, "BP=%0d: nao chegou ao halt", BRANCH_PREDICTION);
            count = 0;
            for (lane = 0; lane < 4; lane = lane + 1)
                if (retire_valid[lane]) begin
                    count = count + 1;
                    if (position < trace_length) begin
                        if (retire_pc[lane*32 +: 32] !== expected_trace[position])
                            $fatal(1, "BP=%0d: aposentadoria #%0d (lane %0d) pc=%h, esperado %h",
                                   BRANCH_PREDICTION, position, lane,
                                   retire_pc[lane*32 +: 32], expected_trace[position]);
                    end else if (retire_pc[lane*32 +: 32] !== halt_pc)
                        $fatal(1, "BP=%0d: apos o traco esperava o halt (%h), veio %h",
                               BRANCH_PREDICTION, halt_pc, retire_pc[lane*32 +: 32]);
                    position = position + 1;
                end
            retired = retired + count;
            if (count == 4) width_histogram_4 = width_histogram_4 + 1;
            if (count > max_width) max_width = count;
            if (position > trace_length) done = 1;   // halt aposentado
        end
    end

    // ---- contadores congelados no ciclo em que o halt aposenta ----
    // (na descida seguinte: ja incluem esse ciclo e ainda nao o proximo)
    reg snapped;
    reg [31:0] s_cycles, s_retired, s_branches, s_correct, s_mispredicts;
    reg [31:0] s_squashed, s_stalls, s_empty, s_redirects;
    always @(negedge clk) begin
        if (reset) snapped = 0;
        else if (done && !snapped) begin
            snapped = 1;
            s_cycles = perf_cycles; s_retired = perf_retired; s_branches = perf_branches;
            s_correct = perf_correct_predictions; s_mispredicts = perf_mispredicts;
            s_squashed = perf_squashed; s_stalls = perf_stall_cycles;
            s_empty = perf_empty_cycles; s_redirects = perf_redirects;
        end
    end

    // ---- verificacoes finais ----
    task check_final;
        integer r, w;
        begin
            for (r = 0; r < 32; r = r + 1)
                if (((r == 0) ? 32'b0 : dut.registers.registers[r]) !== expected_state[r])
                    $fatal(1, "BP=%0d: x%0d = %h, esperado %h", BRANCH_PREDICTION, r,
                           dut.registers.registers[r], expected_state[r]);
            for (w = 0; w < 256; w = w + 1)
                if (dut.memory.ram.mem[w] !== expected_state[32 + w])
                    $fatal(1, "BP=%0d: DMEM[0x%0h] = %h, esperado %h", BRANCH_PREDICTION,
                           w * 4, dut.memory.ram.mem[w], expected_state[32 + w]);
            // contadores da CPU x contagem independente do testbench
            if (!snapped) $fatal(1, "contadores nao congelados");
            if (s_cycles !== cycles || s_retired !== retired)
                $fatal(1, "BP=%0d: contadores ciclos=%0d/%0d aposentadas=%0d/%0d",
                       BRANCH_PREDICTION, s_cycles, cycles, s_retired, retired);
            if (s_correct > s_branches || s_branches - s_correct > s_mispredicts)
                $fatal(1, "BP=%0d: contadores de desvio incoerentes", BRANCH_PREDICTION);
            if (BRANCH_PREDICTION == 0 && s_redirects !== s_mispredicts)
                $fatal(1, "sem predicao nao pode haver redirect previsto");
        end
    endtask
endmodule

module cpu_program_tb;
    reg clk = 0, reset = 1;
    always #5 clk = ~clk;

    wire done_bp, done_static;
    wire [31:0] cycles_bp, cycles_static, retired_bp, retired_static;
    wire [31:0] four_bp, four_static, width_bp, width_static;
    cpu_run #(.BRANCH_PREDICTION(1)) with_bp (
        .clk(clk), .reset(reset), .done(done_bp), .cycles(cycles_bp),
        .retired(retired_bp), .width_histogram_4(four_bp), .max_width(width_bp));
    cpu_run #(.BRANCH_PREDICTION(0)) without_bp (
        .clk(clk), .reset(reset), .done(done_static), .cycles(cycles_static),
        .retired(retired_static), .width_histogram_4(four_static), .max_width(width_static));

    integer min_ipc, max_ipc, r, w;
    reg [1023:0] name;

    task report;
        input [8*16-1:0] config_name;
        input [31:0] c, ret, branches, correct, mis, squashed, stalls, empty, redirects, four;
        begin
            $display("RESULT %0s %0s cycles=%0d retired=%0d ipc=%0d.%02d branches=%0d correct=%0d mispredicts=%0d squashed=%0d stall_cycles=%0d empty_cycles=%0d redirects=%0d cycles_4wide=%0d",
                     name, config_name, c, ret, (ret * 100 / c) / 100, (ret * 100 / c) % 100,
                     branches, correct, mis, squashed, stalls, empty, redirects, four);
        end
    endtask

    initial begin
        if (!$value$plusargs("program=%s", name)) $fatal(1, "faltou +program");
        repeat (3) @(posedge clk);
        #1 reset = 0;
        wait (done_bp && done_static);
        @(negedge clk); #1;
        with_bp.check_final;
        without_bp.check_final;
        for (r = 1; r < 32; r = r + 1)
            if (with_bp.dut.registers.registers[r] !== without_bp.dut.registers.registers[r])
                $fatal(1, "estado diverge entre as configuracoes (x%0d)", r);
        for (w = 0; w < 256; w = w + 1)
            if (with_bp.dut.memory.ram.mem[w] !== without_bp.dut.memory.ram.mem[w])
                $fatal(1, "memoria diverge entre as configuracoes");

        report("predicao", with_bp.s_cycles, with_bp.s_retired, with_bp.s_branches,
               with_bp.s_correct, with_bp.s_mispredicts, with_bp.s_squashed,
               with_bp.s_stalls, with_bp.s_empty, with_bp.s_redirects, four_bp);
        report("sem_predicao", without_bp.s_cycles, without_bp.s_retired,
               without_bp.s_branches, without_bp.s_correct, without_bp.s_mispredicts,
               without_bp.s_squashed, without_bp.s_stalls, without_bp.s_empty,
               without_bp.s_redirects, four_static);

        // Expectativas de desempenho por programa (passadas pelo script).
        if ($value$plusargs("min_ipc_bp=%d", min_ipc) &&
            retired_bp * 100 < min_ipc * cycles_bp)
            $fatal(1, "IPC com predicao abaixo de %0d/100", min_ipc);
        if ($value$plusargs("max_ipc=%d", max_ipc) &&
            retired_bp * 100 > max_ipc * cycles_bp)
            $fatal(1, "IPC com predicao acima de %0d/100", max_ipc);
        if ($test$plusargs("expect_gain") && !(cycles_bp < cycles_static))
            $fatal(1, "predicao nao reduziu ciclos (%0d x %0d)", cycles_bp, cycles_static);
        if ($test$plusargs("expect_4wide") && (four_bp == 0 || width_bp != 4))
            $fatal(1, "nenhum ciclo com 4 aposentadorias");

        $display("PASS cpu_program %0s", name);
        $finish;
    end
endmodule
