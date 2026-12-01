/* RAM RV32I de dados com QUATRO portas de acesso real por ciclo.
 * Lane 0 = instrucao mais antiga; lane 3 = mais jovem.
 * Entradas agrupadas por lane, lane i na fatia [i*WIDTH +: WIDTH].
 * Enderecos sao de BYTE, mas DEVEM estar alinhados a 4: LSU trata formatos.
 * 4 loads, 4 stores ou qualquer combinacao sao aceitos no mesmo ciclo,
 * inclusive se todos apontam para a mesma palavra.
 *
 * Semantica de conflito em ordem de programa dentro do grupo:
 * - Um load ve todas as stores MAIS ANTIGAS do mesmo ciclo (bypass).
 * - Um load NAO ve as stores mais jovens.
 * - Duas stores para o mesmo byte: vence a lane mais jovem.
 * - Stores de bytes diferentes na mesma palavra sao combinadas.
 * - Endereco invalido: leitura zero, nenhuma escrita, address_valid=0.
 *
 * Memoria assincrona na leitura / sincrona na escrita, SEM reset.
 * Implementacao multiportas comportamental: sintetizavel em flip-flops,
 * mas a area/timing devem ser validados para o fluxo fisico LibreLane.
 * Nao eh uma inferencia garantida de SRAM 4R/4W.
 */
module memory_4wide #(
    parameter WORDS = 256
) (
    input  wire         clk,
    input  wire [3:0]   request_valid,
    input  wire [3:0]   write_enable,
    input  wire [127:0] address,
    input  wire [127:0] write_data,
    input  wire [15:0]  byte_enable,
    output wire [127:0] read_data,
    output wire [3:0]   address_valid
);
    reg [31:0] mem [0:WORDS-1];
    genvar lane;
    generate
        for (lane=0; lane<4; lane=lane+1) begin: ADDRESS_CHECK
            assign address_valid[lane] =
                (address[lane*32 +: 2] == 2'b00) &&
                (address[lane*32+2 +: 30] < WORDS);
        end
    endgenerate

    /* Leitura combinacional, uma cadeia independente por lane.
     * Tudo eh indexado por genvar (constantes de elaboracao): nao ha
     * variavel procedural de laco em bloco combinacional, logo nada a
     * reter entre avaliacoes (sem $dlatch e sem realimentacao).
     *
     * Lane r: estagio 0 = palavra da RAM; para cada lane mais antiga
     * o = 0..r-1, em ordem crescente, os bytes habilitados de uma store
     * valida no mesmo endereco substituem os do estagio anterior. Assim a
     * store mais jovem entre as mais antigas vence por byte, e stores de
     * lanes >= r nunca sao vistas. Lane sem pedido valido le zero. */
    genvar r, older, byte_no;
    generate
        for (r=0; r<4; r=r+1) begin: READ_PORT
            // estagio k da cadeia em stage[k*32 +: 32]
            wire [32*(r+1)-1:0] stage;
            wire        reading = request_valid[r] && address_valid[r];
            assign stage[31:0] = mem[address[r*32+2 +: 30]];
            for (older=0; older<r; older=older+1) begin: FORWARD
                wire hit = request_valid[older] && write_enable[older] &&
                           address_valid[older] &&
                           (address[older*32 +: 32] == address[r*32 +: 32]);
                for (byte_no=0; byte_no<4; byte_no=byte_no+1) begin: BYTE
                    assign stage[(older+1)*32+byte_no*8 +: 8] =
                        (hit && byte_enable[older*4+byte_no])
                            ? write_data[older*32+byte_no*8 +: 8]
                            : stage[older*32+byte_no*8 +: 8];
                end
            end
            assign read_data[r*32 +: 32] = reading ? stage[r*32 +: 32] : 32'b0;
        end
    endgenerate

    integer w,b;
    always @(posedge clk) begin
        for (w=0; w<4; w=w+1) begin
            if (request_valid[w] && write_enable[w] && address_valid[w]) begin
                for (b=0; b<4; b=b+1) begin
                    if (byte_enable[w*4+b])
                        mem[address[w*32+2 +: 30]][b*8 +: 8] <=
                            write_data[w*32+b*8 +: 8];
                end
            end
        end
    end
endmodule
