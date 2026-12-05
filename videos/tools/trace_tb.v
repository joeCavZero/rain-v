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
//   vvp -n /tmp/trace.out +cycles=19 +frontend                    (T1 + front-end, EP02)
//   vvp -n /tmp/trace.out +cycles=19 +decode                      (T1 + decode/issue, EP03)
//
// +frontend acrescenta, logo após cada linha "T", uma linha "X" com o estado
// interno do front-end (fila, consulta BTB/contador, corte do grupo, PC,
// treino e conteúdo das tabelas), lido por hierarquia e amostrado na MESMA
// borda de descida. Só leitura: nenhum sinal é forçado. Sem +frontend a saída
// é idêntica à versão anterior.
//
// +decode acrescenta, logo após a linha "T" (e a "X", se houver), uma linha
// "D" com a janela decodificada e as entradas/saídas do issue_unit: palavra
// de cada lane, rs1/rs2/rd, uses_rs1/uses_rs2/reg_write, illegal,
// rs*_resolved (forwarding), pending_block, consumed e issue_count, além do
// WAW informativo do dependency_checker. Mesma borda de descida, só leitura.
`timescale 1ns/1ps
module trace_tb;
reg clk=0, reset=1; always #5 clk=~clk;
wire [31:0] fetch_pc; wire [3:0] retire_valid; wire [127:0] retire_pc;
wire [31:0] perf_cycles, perf_retired, perf_branches, perf_correct_predictions;
wire [31:0] perf_mispredicts, perf_squashed, perf_stall_cycles, perf_empty_cycles, perf_redirects;
central_processing_unit #(.IMEM_WORDS(256)) dut(.*);
reg [1023:0] hex; integer c, i, ncyc; reg frontend, decode;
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
    frontend = $test$plusargs("frontend");
    decode = $test$plusargs("decode");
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
        if (frontend)
            // Fila: ponteiros, quantidades da borda que encerra o ciclo e as 8 entradas
            // ({alvo previsto, previsto tomado, PC, instrução} = 97 bits cada).
            // Busca: slots existentes, consulta BTB/contador por slot, corte e PC.
            // Treino: escritas que a borda que encerra o ciclo aplica.
            // Tabelas: estado DURANTE o ciclo (escritas valem a partir do ciclo seguinte).
            // Registradores largos em BINÁRIO: em hex, um dígito que mistura bits
            // conhecidos e X sairia todo X (as entradas de 97 bits não são múltiplas de 4).
            $display("X c=%0d qh=%0d qt=%0d qcan=%b qpush=%0d qpop=%0d qflush=%b qst=%b fv=%b bhit=%b bkind=%b btgt=%h bpt=%b st=%b ft=%b keep=%b push=%b pcl=%b pclv=%h pft=%h bpu=%b btbu=%b upc=%h utk=%b utgt=%h ukind=%b ctr=%b bv=%b btag=%b btg=%b bk=%b",
                c, dut.fe.queue.head, dut.fe.queue.tail, dut.fe.queue.can_push,
                dut.fe.queue.push_amount, dut.fe.queue.pop_amount, dut.fe.queue.flush, dut.fe.queue.storage,
                dut.fe.fetched_valid, dut.fe.branch_ctrl.btb_hit, dut.fe.branch_ctrl.btb_kind,
                dut.fe.branch_ctrl.btb_target, dut.fe.branch_ctrl.bp_taken, dut.fe.branch_ctrl.slot_taken,
                dut.fe.branch_ctrl.first_taken, dut.fe.branch_ctrl.keep_slots,
                dut.fe.predicted_valid & {4{dut.fe.fetch_enable}},
                dut.fe.pc_load, dut.fe.pc_load_value, dut.fe.branch_ctrl.predicted_fetch_target,
                dut.fe.branch_ctrl.bp_update_valid, dut.fe.branch_ctrl.btb_update_valid,
                dut.fe.branch_ctrl.exec_pc, dut.fe.branch_ctrl.resolve_taken, dut.fe.branch_ctrl.resolve_target,
                dut.fe.branch_ctrl.btb_update_kind,
                dut.fe.branch_ctrl.predictor.counters,
                dut.fe.branch_ctrl.btb.entry_valid, dut.fe.branch_ctrl.btb.entry_tag,
                dut.fe.branch_ctrl.btb.entry_target, dut.fe.branch_ctrl.btb.entry_kind);
        if (decode)
            // Janela decodificada (lane 3 nos bits altos) e cadeia do issue_unit.
            $display("D c=%0d dw=%h rs1=%b rs2=%b rd=%b urs1=%b urs2=%b rw=%b ill=%b r1ok=%b r2ok=%b pblk=%b cons=%b icnt=%0d waw=%b",
                c, dut.decoded_instructions, dut.decoded_rs1, dut.decoded_rs2, dut.decoded_rd,
                dut.decoded_uses_rs1, dut.decoded_uses_rs2, dut.decoded_reg_write, dut.decoded_illegal,
                dut.rs1_resolved, dut.rs2_resolved, dut.issue.pending_block, dut.issue.consumed,
                dut.issue_count, dut.dependencies.waw_bits);
    end
    $finish;
end
endmodule
