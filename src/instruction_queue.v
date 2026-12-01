/* Fila de instrucoes entre o fetch e a emissao (fetch continuo).
 * FIFO circular de DEPTH entradas (potencia de 2, >= 8) de WIDTH bits.
 * Cada entrada carrega a instrucao e seus metadados (PC, previsao), entao
 * metadados nunca se desalinham da instrucao.
 *
 * Push: ate 4 slots por ciclo. push_valid deve ser um PREFIXO (0000, 0001,
 * 0011, 0111, 1111); o slot i vai para tail + i. So aceita quando
 * can_push (>= 4 entradas livres, calculado sobre a ocupacao atual, sem
 * depender do pop do mesmo ciclo: sem caminho combinacional emissao->fetch).
 * Pop: retira as pop_count entradas mais antigas (limitado a 4 e a count).
 * A janela head_* mostra as 4 entradas mais antigas (slot 0 = mais antiga),
 * que podem pertencer a grupos de fetch diferentes.
 * flush: esvazia a fila (prioridade sobre push/pop).
 * Push e pop no mesmo ciclo sao permitidos.
 */
module instruction_queue #(
    parameter WIDTH = 97,
    parameter DEPTH = 8
) (
    input  wire               clk,
    input  wire               reset,
    input  wire               flush,
    input  wire [3:0]         push_valid,
    input  wire [4*WIDTH-1:0] push_data,     // slot i em [i*WIDTH +: WIDTH]
    output wire               can_push,
    input  wire [2:0]         pop_count,
    output wire [3:0]         head_valid,
    output wire [4*WIDTH-1:0] head_data,
    output wire [$clog2(DEPTH):0] count
);
    localparam integer PTR_BITS = $clog2(DEPTH);

    reg [DEPTH*WIDTH-1:0] storage;
    reg [PTR_BITS-1:0]    head, tail;
    reg [PTR_BITS:0]      occupancy;

    assign count    = occupancy;
    assign can_push = (DEPTH - occupancy) >= 4;

    // push_valid e prefixo: quantidade = soma dos bits.
    wire [2:0] push_amount = can_push ?
        ({2'b0, push_valid[0]} + {2'b0, push_valid[1]} +
         {2'b0, push_valid[2]} + {2'b0, push_valid[3]}) : 3'd0;
    wire [2:0] pop_limited = (pop_count > 3'd4) ? 3'd4 : pop_count;
    wire [PTR_BITS:0] pop_amount = ({{(PTR_BITS-2){1'b0}}, pop_limited} > occupancy) ?
        occupancy : {{(PTR_BITS-2){1'b0}}, pop_limited};

    // ---- janela de saida ----
    genvar g;
    generate for (g = 0; g < 4; g = g + 1) begin : HEAD
        localparam [PTR_BITS-1:0] SLOT = g;
        wire [PTR_BITS-1:0] index = head + SLOT;
        assign head_valid[g] = occupancy > {1'b0, SLOT};
        // slot vazio sai zerado (nao propaga conteudo antigo/indefinido)
        assign head_data[g*WIDTH +: WIDTH] = head_valid[g] ?
            storage[index*WIDTH +: WIDTH] : {WIDTH{1'b0}};
    end endgenerate

    // ---- escrita: por entrada, qual slot de push (se algum) a ocupa ----
    wire [DEPTH*WIDTH-1:0] storage_next;
    generate for (g = 0; g < DEPTH; g = g + 1) begin : ENTRY
        localparam [PTR_BITS-1:0] ENTRY_INDEX = g;
        wire [PTR_BITS-1:0] offset = ENTRY_INDEX - tail;      // distancia ao tail
        wire write = ({1'b0, offset} < {{(PTR_BITS-2){1'b0}}, push_amount});
        assign storage_next[g*WIDTH +: WIDTH] =
            !write                ? storage[g*WIDTH +: WIDTH] :
            (offset == 'd0)       ? push_data[0*WIDTH +: WIDTH] :
            (offset == 'd1)       ? push_data[1*WIDTH +: WIDTH] :
            (offset == 'd2)       ? push_data[2*WIDTH +: WIDTH] :
                                    push_data[3*WIDTH +: WIDTH];
    end endgenerate

    always @(posedge clk) begin
        if (reset || flush) begin
            head <= {PTR_BITS{1'b0}};
            tail <= {PTR_BITS{1'b0}};
            occupancy <= {(PTR_BITS+1){1'b0}};
        end else begin
            storage <= storage_next;
            head <= head + pop_amount[PTR_BITS-1:0];
            tail <= tail + push_amount[PTR_BITS-1:0];
            occupancy <= occupancy - pop_amount + {{(PTR_BITS-2){1'b0}}, push_amount};
        end
    end
endmodule
