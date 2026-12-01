`timescale 1ns/1ps
/* instruction_queue: casos dirigidos (reset, push, consumo parcial,
   backpressure, push+pop simultaneos, flush) e 2000 ciclos aleatorios
   comparados com um modelo FIFO no testbench (wraparound, pop maior que a
   ocupacao, push parcial). Nada pode ser perdido, duplicado ou reordenado. */
module instruction_queue_tb;
localparam W = 16, D = 8;
reg clk = 0, reset = 1, flush = 0;
reg [3:0] push_valid = 0;
reg [4*W-1:0] push_data = 0;
reg [2:0] pop_count = 0;
wire can_push;
wire [3:0] head_valid;
wire [4*W-1:0] head_data;
wire [3:0] count;
instruction_queue #(.WIDTH(W), .DEPTH(D)) dut (.*);
always #5 clk = ~clk;

// modelo
reg [W-1:0] model [0:255];
integer m_head, m_count, i, cycle, n_push, n_pop, next_value;

task check;
    input [255:0] msg;
    begin
        #1;
        if (count !== m_count) $fatal(1, "%0s: count=%0d, modelo %0d", msg, count, m_count);
        if (can_push !== (D - m_count >= 4)) $fatal(1, "%0s: can_push", msg);
        for (i = 0; i < 4; i = i + 1) begin
            if (head_valid[i] !== (i < m_count)) $fatal(1, "%0s: head_valid[%0d]", msg, i);
            if (i < m_count && head_data[i*W +: W] !== model[(m_head + i) % 256])
                $fatal(1, "%0s: slot %0d = %h, modelo %h", msg, i, head_data[i*W +: W],
                       model[(m_head + i) % 256]);
            if (i >= m_count && head_data[i*W +: W] !== 0)
                $fatal(1, "%0s: slot vazio %0d deve sair zerado", msg, i);
        end
    end
endtask

// um ciclo: push de n (prefixo) com valores sequenciais e pop de k
task step;
    input integer n, k;
    input do_flush;
    integer accepted;
    begin
        @(negedge clk);
        push_valid = (4'b1111 >> (4 - n)) & 4'b1111;
        if (n == 0) push_valid = 0;
        for (i = 0; i < 4; i = i + 1) push_data[i*W +: W] = next_value + i;
        pop_count = k;
        flush = do_flush;
        #1;
        accepted = can_push ? n : 0;
        @(posedge clk); #1;
        if (do_flush) begin
            m_count = 0; m_head = 0;
        end else begin
            if (k > 4) k = 4;                   // contrato: no maximo 4 por ciclo
            if (k > m_count) k = m_count;
            m_head = (m_head + k) % 256; m_count = m_count - k;
            for (i = 0; i < accepted; i = i + 1)
                model[(m_head + m_count + i) % 256] = next_value + i;
            m_count = m_count + accepted;
        end
        next_value = next_value + 4;
        push_valid = 0; pop_count = 0; flush = 0;
    end
endtask

initial begin
    m_head = 0; m_count = 0; next_value = 16'h100;
    @(posedge clk); #1 reset = 0;
    check("reset");
    step(4, 0, 0); check("push 4");
    step(2, 0, 0); check("push parcial 2");
    step(4, 0, 0); check("sem espaco: push recusado");     // 6 ocupadas
    step(0, 3, 0); check("pop 3");
    step(4, 4, 0); check("push e pop simultaneos");
    step(0, 7, 0); check("pop maior que 4 limitado");
    step(4, 0, 1); check("flush vence push");
    step(3, 0, 0); check("push depois do flush");
    // aleatorio
    for (cycle = 0; cycle < 2000; cycle = cycle + 1) begin
        n_push = $urandom % 5;
        n_pop = $urandom % 6;
        step(n_push, n_pop, ($urandom % 97) == 0);
        check("aleatorio");
    end
    $display("PASS instruction_queue");
    $finish;
end
endmodule
