`timescale 1ns/1ps
/* memory_4wide: 20000 ciclos aleatorios contra um modelo de referencia
 * independente, mais varreduras dirigidas de conflito entre as 4 lanes.
 * WORDS=4 para forcar colisoes de endereco entre lanes quase todo ciclo.
 * Cada ciclo sorteia por lane: request_valid, write_enable, byte_enable e um
 * endereco que pode ser valido, desalinhado ou fora da memoria. Verifica:
 *   - address_valid de cada lane;
 *   - read_data de cada lane antes da borda (leitura assincrona, forwarding
 *     so de stores MAIS ANTIGAS do grupo, por byte, vence a mais jovem
 *     entre elas; lane sem pedido valido le zero);
 *   - o conteudo de TODAS as palavras apos a borda (escrita sincrona,
 *     stores combinadas por byte, mesmo byte: vence a lane mais jovem;
 *     endereco invalido ou request_valid=0 nao escreve). */
module memory_4wide_random_tb;
    localparam WORDS = 4;
    reg clk = 0;
    reg [3:0] request_valid = 0, write_enable = 0;
    reg [127:0] address = 0, write_data = 0;
    reg [15:0] byte_enable = 0;
    wire [127:0] read_data;
    wire [3:0] address_valid;
    memory_4wide #(.WORDS(WORDS)) dut (.*);
    always #5 clk = ~clk;

    reg [31:0] model [0:WORDS-1];
    reg [31:0] expected_word, a;
    reg [3:0] expected_valid;
    reg [7:0] tag;
    integer cycle, lane, older, bn, wd, conflicts;

    function lane_valid;
        input integer l;
        begin
            a = address[l*32 +: 32];
            lane_valid = (a[1:0] == 2'b00) && (a < WORDS * 4);
        end
    endfunction

    task check_cycle;
        input [255:0] msg;
        begin
            #1;
            for (lane = 0; lane < 4; lane = lane + 1)
                expected_valid[lane] = lane_valid(lane);
            if (address_valid !== expected_valid)
                $fatal(1, "%0s: address_valid=%b, esperado %b", msg, address_valid, expected_valid);
            for (lane = 0; lane < 4; lane = lane + 1) begin
                expected_word = 32'b0;
                if (request_valid[lane] && expected_valid[lane]) begin
                    expected_word = model[address[lane*32+2 +: 30]];
                    for (older = 0; older < lane; older = older + 1)
                        if (request_valid[older] && write_enable[older] && expected_valid[older] &&
                            address[older*32 +: 32] == address[lane*32 +: 32]) begin
                            conflicts = conflicts + 1;
                            for (bn = 0; bn < 4; bn = bn + 1)
                                if (byte_enable[older*4+bn])
                                    expected_word[bn*8 +: 8] = write_data[older*32+bn*8 +: 8];
                        end
                end
                if (read_data[lane*32 +: 32] !== expected_word)
                    $fatal(1, "%0s: ciclo %0d lane %0d leu %h, esperado %h", msg, cycle, lane,
                           read_data[lane*32 +: 32], expected_word);
            end
            // escrita: lanes em ordem crescente, a mais jovem sobrescreve
            for (lane = 0; lane < 4; lane = lane + 1)
                if (request_valid[lane] && write_enable[lane] && expected_valid[lane])
                    for (bn = 0; bn < 4; bn = bn + 1)
                        if (byte_enable[lane*4+bn])
                            model[address[lane*32+2 +: 30]][bn*8 +: 8] = write_data[lane*32+bn*8 +: 8];
            @(posedge clk); #1;
            for (wd = 0; wd < WORDS; wd = wd + 1)
                if (dut.mem[wd] !== model[wd])
                    $fatal(1, "%0s: ciclo %0d mem[%0d]=%h, esperado %h", msg, cycle, wd,
                           dut.mem[wd], model[wd]);
            @(negedge clk);
        end
    endtask

    function [31:0] random_address;
        input integer dummy;
        integer kind;
        begin
            kind = $urandom % 16;
            if (kind == 0)      random_address = (WORDS * 4) + (($urandom % 4) * 4);  // fora
            else if (kind == 1) random_address = ($urandom % (WORDS * 4)) | 1;         // desalinhado
            else if (kind == 2) random_address = 32'hFFFF_FFFC;                        // fora (alto)
            else                random_address = ($urandom % WORDS) * 4;
        end
    endfunction

    integer pattern;
    initial begin
        conflicts = 0;
        cycle = 0;
        // estado inicial conhecido: 4 stores de palavra inteira
        @(negedge clk);
        request_valid = 4'hF; write_enable = 4'hF; byte_enable = 16'hFFFF;
        for (lane = 0; lane < 4; lane = lane + 1) begin
            address[lane*32 +: 32] = lane * 4;
            write_data[lane*32 +: 32] = 32'h1000_0000 * (lane + 1) + 32'h0102_0304;
        end
        for (wd = 0; wd < WORDS; wd = wd + 1) model[wd] = 32'hx;
        check_cycle("init");

        // Dirigido: todas as 2^4 combinacoes load/store com as 4 lanes na
        // MESMA palavra e cada lane escrevendo um byte diferente e depois
        // todas o mesmo byte.
        for (pattern = 0; pattern < 32; pattern = pattern + 1) begin
            cycle = cycle + 1;
            request_valid = 4'hF;
            write_enable = pattern[3:0];
            for (lane = 0; lane < 4; lane = lane + 1) begin
                address[lane*32 +: 32] = 32'h8;
                tag = 8'h10 * (lane + 1) + pattern;
                write_data[lane*32 +: 32] = {4{tag}};
                byte_enable[lane*4 +: 4] = pattern[4] ? 4'b0001 : (4'b0001 << lane);
            end
            check_cycle("conflito dirigido");
        end

        // Aleatorio
        for (cycle = 100; cycle < 20100; cycle = cycle + 1) begin
            request_valid = $urandom;
            write_enable = $urandom;
            byte_enable = $urandom;
            write_data = {$urandom, $urandom, $urandom, $urandom};
            for (lane = 0; lane < 4; lane = lane + 1)
                address[lane*32 +: 32] = random_address(0);
            check_cycle("aleatorio");
        end
        if (conflicts < 1000) $fatal(1, "cobertura de forwarding baixa: %0d", conflicts);
        $display("PASS memory_4wide_random_tb (%0d forwards verificados)", conflicts);
        $finish;
    end
endmodule
