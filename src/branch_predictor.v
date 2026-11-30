/* Preditor de direcao de desvios condicionais (BEQ/BNE/BLT/BGE/BLTU/BGEU)
 * com contadores saturantes de 2 bits, tabela de mapeamento direto
 * indexada por PC[INDEX_BITS+1:2] (sem tag: PCs distintos com o mesmo
 * indice compartilham o contador - aliasing documentado).
 *
 * Estados: 00 fortemente NT, 01 fracamente NT, 10 fracamente T,
 *          11 fortemente T. Predicao = bit 1 do contador.
 * Reset: todas as entradas em 01 (fracamente nao tomado).
 *
 * Consulta: 4 portas combinacionais (latencia 0), slot i em
 * lookup_pc[i*32 +: 32]. A consulta ve o valor ANTERIOR a qualquer
 * atualizacao do mesmo ciclo (read-before-write); a atualizacao vale
 * a partir da borda de subida.
 *
 * Atualizacao: ate 4 por ciclo (update_valid[i]). As lanes sao aplicadas
 * EM ORDEM (0 = mais antiga -> 3) sobre o valor corrente da entrada, por
 * isso duas atualizacoes do mesmo indice no mesmo ciclo se acumulam
 * (nenhuma e perdida). JAL/JALR NAO devem ser enviados aqui: quem chama
 * (branch_control) filtra por tipo.
 *
 * ENTRIES: potencia de 2, >= 4 (4 PCs consecutivos de um grupo de fetch
 * caem sempre em entradas distintas).
 */
module branch_predictor #(
    parameter ENTRIES = 64
) (
    input  wire         clk,
    input  wire         reset,
    // consulta (fetch): 4 slots
    input  wire [127:0] lookup_pc,
    output reg  [3:0]   predict_taken,   // 1 = predito tomado (contador >= 10)
    output reg  [7:0]   predict_state,   // contador do slot i em [i*2 +: 2]
    // atualizacao (resolucao real): 4 lanes, lane 0 = mais antiga
    input  wire [3:0]   update_valid,
    /* verilator lint_off UNUSEDSIGNAL */ // so bits de indice/tag do PC sao usados
    input  wire [127:0] update_pc,
    /* verilator lint_on UNUSEDSIGNAL */
    input  wire [3:0]   update_taken     // resultado real do desvio
);
    localparam integer INDEX_BITS = (ENTRIES < 2) ? 1 : $clog2(ENTRIES);
    localparam [1:0] STRONG_NOT_TAKEN = 2'b00;
    localparam [1:0] WEAK_NOT_TAKEN   = 2'b01;
    localparam [1:0] STRONG_TAKEN     = 2'b11;

    // Contador da entrada e em counters[e*2 +: 2].
    reg [2*ENTRIES-1:0] counters;
    wire [2*ENTRIES-1:0] counters_next;

    // Contador saturante: nunca passa de 11 nem abaixo de 00.
    function [1:0] saturate;
        input [1:0] state;
        input       taken;
        begin
            if (taken)
                saturate = (state == STRONG_TAKEN) ? STRONG_TAKEN : state + 2'b01;
            else
                saturate = (state == STRONG_NOT_TAKEN) ? STRONG_NOT_TAKEN : state - 2'b01;
        end
    endfunction

    // ---- consulta ----
    integer i;
    reg [INDEX_BITS-1:0] lookup_index;
    always @(*) begin
        predict_taken = 4'b0;
        predict_state = 8'b0;
        lookup_index = {INDEX_BITS{1'b0}};
        for (i = 0; i < 4; i = i + 1) begin
            lookup_index = lookup_pc[i*32 + 2 +: INDEX_BITS];
            predict_state[i*2 +: 2] = counters[lookup_index*2 +: 2];
            predict_taken[i] = counters[lookup_index*2 + 1];
        end
    end

    // ---- atualizacao: por entrada, lanes aplicadas em ordem (0 -> 3) ----
    genvar e;
    generate for (e = 0; e < ENTRIES; e = e + 1) begin : ENTRY
        wire [3:0] write_hit;
        genvar w;
        for (w = 0; w < 4; w = w + 1) begin : LANE
            assign write_hit[w] = update_valid[w] &&
                (update_pc[w*32 + 2 +: INDEX_BITS] == e[INDEX_BITS-1:0]);
        end
        wire [1:0] after0 = write_hit[0] ? saturate(counters[e*2 +: 2], update_taken[0])
                                         : counters[e*2 +: 2];
        wire [1:0] after1 = write_hit[1] ? saturate(after0, update_taken[1]) : after0;
        wire [1:0] after2 = write_hit[2] ? saturate(after1, update_taken[2]) : after1;
        wire [1:0] after3 = write_hit[3] ? saturate(after2, update_taken[3]) : after2;
        assign counters_next[e*2 +: 2] = after3;
    end endgenerate

    always @(posedge clk) begin
        if (reset)
            counters <= {ENTRIES{WEAK_NOT_TAKEN}};
        else
            counters <= counters_next;
    end
endmodule
