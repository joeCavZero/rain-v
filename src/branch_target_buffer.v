/* Branch Target Buffer de mapeamento direto.
 * Entrada: valid, tag = PC[31:INDEX_BITS+2], target (32 bits) e kind
 * (tipo da instrucao de controle que preencheu a entrada):
 *   kind 0 = desvio condicional, 1 = JAL, 2 = JALR, 3 = reservado.
 * Indice = PC[INDEX_BITS+1:2]. A tag cobre o resto do PC (PC[1:0] = 0 no
 * RV32I sem C), logo nao ha falso hit: PCs que colidem no indice se
 * distinguem pela tag.
 *
 * Consulta: 4 portas combinacionais (latencia 0). Em miss, target e kind
 * saem 0. A consulta ve o conteudo anterior as escritas do mesmo ciclo.
 *
 * Atualizacao: ate 4 escritas por ciclo, aplicadas em ordem de lane
 * (0 = mais antiga). Escrita = insere/sobrescreve a entrada do indice
 * (valid=1, nova tag, novo alvo, novo kind). Substituicao: mapeamento
 * direto, a escrita mais recente vence (colisao de indice expulsa a
 * entrada anterior). Duas escritas no mesmo indice no mesmo ciclo: vale a
 * da lane mais jovem (ordem do programa), as anteriores sao sobrescritas
 * de forma deterministica.
 *
 * Reset: limpa apenas os bits de validade (tags/alvos sao irrelevantes
 * enquanto valid = 0).
 */
module branch_target_buffer #(
    parameter ENTRIES = 16
) (
    input  wire         clk,
    input  wire         reset,
    // consulta (fetch): 4 slots
    input  wire [127:0] lookup_pc,
    output reg  [3:0]   hit,
    output reg  [127:0] target,        // slot i em [i*32 +: 32]
    output reg  [7:0]   kind,          // slot i em [i*2 +: 2]
    // atualizacao (resolucao real)
    input  wire [3:0]   update_valid,
    /* verilator lint_off UNUSEDSIGNAL */ // so bits de indice/tag do PC sao usados
    input  wire [127:0] update_pc,
    /* verilator lint_on UNUSEDSIGNAL */
    input  wire [127:0] update_target,
    input  wire [7:0]   update_kind
);
    localparam integer INDEX_BITS = (ENTRIES < 2) ? 1 : $clog2(ENTRIES);
    localparam integer TAG_BITS   = 30 - INDEX_BITS;

    // Entrada e: entry_valid[e], entry_tag[e*TAG_BITS +: TAG_BITS],
    // entry_target[e*32 +: 32], entry_kind[e*2 +: 2].
    reg  [ENTRIES-1:0]          entry_valid;
    reg  [ENTRIES*TAG_BITS-1:0] entry_tag;
    reg  [ENTRIES*32-1:0]       entry_target;
    reg  [ENTRIES*2-1:0]        entry_kind;
    wire [ENTRIES-1:0]          valid_next;
    wire [ENTRIES*TAG_BITS-1:0] tag_next;
    wire [ENTRIES*32-1:0]       target_next;
    wire [ENTRIES*2-1:0]        kind_next;

    // ---- consulta ----
    integer i;
    reg [INDEX_BITS-1:0] lookup_index;
    reg [TAG_BITS-1:0]   lookup_tag;
    always @(*) begin
        hit = 4'b0;
        target = 128'b0;
        kind = 8'b0;
        lookup_index = {INDEX_BITS{1'b0}};
        lookup_tag = {TAG_BITS{1'b0}};
        for (i = 0; i < 4; i = i + 1) begin
            lookup_index = lookup_pc[i*32 + 2 +: INDEX_BITS];
            lookup_tag = lookup_pc[i*32 + 2 + INDEX_BITS +: TAG_BITS];
            if (entry_valid[lookup_index] &&
                (entry_tag[lookup_index*TAG_BITS +: TAG_BITS] == lookup_tag)) begin
                hit[i] = 1'b1;
                target[i*32 +: 32] = entry_target[lookup_index*32 +: 32];
                kind[i*2 +: 2] = entry_kind[lookup_index*2 +: 2];
            end
        end
    end

    // ---- atualizacao: por entrada, a lane mais jovem que a escreve vence ----
    genvar e;
    generate for (e = 0; e < ENTRIES; e = e + 1) begin : ENTRY
        wire [3:0] write_hit;
        genvar w;
        for (w = 0; w < 4; w = w + 1) begin : LANE
            assign write_hit[w] = update_valid[w] &&
                (update_pc[w*32 + 2 +: INDEX_BITS] == e[INDEX_BITS-1:0]);
        end
        assign valid_next[e] = entry_valid[e] | (|write_hit);
        assign tag_next[e*TAG_BITS +: TAG_BITS] =
                write_hit[3] ? update_pc[3*32 + 2 + INDEX_BITS +: TAG_BITS] :
                write_hit[2] ? update_pc[2*32 + 2 + INDEX_BITS +: TAG_BITS] :
                write_hit[1] ? update_pc[1*32 + 2 + INDEX_BITS +: TAG_BITS] :
                write_hit[0] ? update_pc[0*32 + 2 + INDEX_BITS +: TAG_BITS] :
                               entry_tag[e*TAG_BITS +: TAG_BITS];
        assign target_next[e*32 +: 32] =
                write_hit[3] ? update_target[127:96] :
                write_hit[2] ? update_target[95:64] :
                write_hit[1] ? update_target[63:32] :
                write_hit[0] ? update_target[31:0] :
                               entry_target[e*32 +: 32];
        assign kind_next[e*2 +: 2] =
                write_hit[3] ? update_kind[7:6] :
                write_hit[2] ? update_kind[5:4] :
                write_hit[1] ? update_kind[3:2] :
                write_hit[0] ? update_kind[1:0] :
                               entry_kind[e*2 +: 2];
    end endgenerate

    // Reset limpa so os validos; tag/alvo/kind nao precisam de reset.
    always @(posedge clk) begin
        if (reset)
            entry_valid <= {ENTRIES{1'b0}};
        else
            entry_valid <= valid_next;
        entry_tag <= tag_next;
        entry_target <= target_next;
        entry_kind <= kind_next;
    end
endmodule
