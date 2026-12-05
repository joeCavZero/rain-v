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
//   vvp -n /tmp/trace.out +cycles=19 +execute                     (T1 + execute/recuperação, EP04)
//   vvp -n /tmp/trace.out +hex=inputs/cpu/hazards.hex +cycles=40 +forward   (T2 + forwarding, EP05)
//   vvp -n /tmp/trace.out +hex=inputs/cpu/hazards.hex +cycles=40 +memory    (T2 + Memory/Writeback, EP06)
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
//
// +execute acrescenta, por último, uma linha "E" com o registrador ID/EX
// (instrução, alu_op, wb_sel, branch_type, imediato, rs1/rs2, rd, reg_write,
// previsão levada desde o fetch), as entradas e saídas de cada lane
// (operand_a/b, alu_result, alvo), ex_effective, a recuperação
// (branch_recovery: lane_mispredict, commit_mask, lane vencedora, PC correto,
// erro de direção), o registrador EX/MEM (rd, reg_write, result) e o banco
// x0..x15. Só leitura, mesma borda de descida; vetores em BINÁRIO (X bit a bit).
//
// +forward acrescenta, por último, uma linha "F" com as 8 fontes de escrita em
// voo montadas em central_processing_unit.v (source_write, source_has_data,
// source_rd, source_data, superseded, pending_source), as pendências da
// hazard_detection_unit (pending_rs1/rs2), os acertos do forwarding_unit
// (hit_rs1/hit_rs2), as leituras do banco (bank_read), os operandos que saem
// do mux (rs1_values/rs2_values), o banco inteiro x0..x31 e as palavras
// 64..71 da RAM de dados (0x100–0x11C). Só leitura, mesma borda de descida.
//
// +memory acrescenta, por último, uma linha "M" com o estágio Memory/Writeback:
// o registrador EX/MEM que ainda não aparece nas outras linhas (mem_read,
// mem_write, funct3, dado do store, wb_sel), as saídas das 4 load_store_unit
// (endereço alinhado, máscara de bytes, palavra do store, access_valid,
// misaligned, illegal_op), os pedidos que chegam à RAM (requests, stores,
// safe_prefix), a validade de endereço da memory_4wide, a palavra da RAM no
// endereço de cada lane ANTES do bypass (READ_PORT[r].stage[31:0]), os 6
// acertos de bypass store→load (READ_PORT[r].FORWARD[o].hit, o < r), a
// palavra lida DEPOIS do bypass (raw_words), o resultado do load formatado
// (load_result), out_of_range, a máscara de exceção do writeback e a RAM de
// dados inteira (256 palavras), além do contador perf_retired. Só leitura,
// mesma borda de descida.
`timescale 1ns/1ps
module trace_tb;
reg clk=0, reset=1; always #5 clk=~clk;
wire [31:0] fetch_pc; wire [3:0] retire_valid; wire [127:0] retire_pc;
wire [31:0] perf_cycles, perf_retired, perf_branches, perf_correct_predictions;
wire [31:0] perf_mispredicts, perf_squashed, perf_stall_cycles, perf_empty_cycles, perf_redirects;
central_processing_unit #(.IMEM_WORDS(256)) dut(.*);
reg [1023:0] hex; integer c, i, ncyc; reg frontend, decode, execute, forward, memory;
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
    execute = $test$plusargs("execute");
    forward = $test$plusargs("forward");
    memory = $test$plusargs("memory");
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
        if (execute)
            // ID/EX e lanes (lane 3 nos bits altos), recuperação, EX/MEM e banco x15..x0.
            $display("E c=%0d exw=%b aop=%b wbs=%b bty=%b imm=%b r1v=%b r2v=%b exrd=%b exrw=%b ptk=%b ptg=%b opa=%b opb=%b alur=%b ltg=%b eff=%b lmp=%b cmt=%b mpl=%b cpc=%b dir=%b memrd=%b memrw=%b memres=%b regs=%b",
                c, dut.ex_instruction, dut.ex_alu_op, dut.ex_wb_sel, dut.ex_branch_type, dut.ex_immediate,
                dut.ex_rs1_value, dut.ex_rs2_value, dut.ex_rd, dut.ex_reg_write,
                dut.ex_predicted_taken, dut.ex_predicted_target,
                {dut.execution.LANE[3].lane.operand_a, dut.execution.LANE[2].lane.operand_a,
                 dut.execution.LANE[1].lane.operand_a, dut.execution.LANE[0].lane.operand_a},
                {dut.execution.LANE[3].lane.operand_b, dut.execution.LANE[2].lane.operand_b,
                 dut.execution.LANE[1].lane.operand_b, dut.execution.LANE[0].lane.operand_b},
                {dut.execution.LANE[3].lane.alu_result, dut.execution.LANE[2].lane.alu_result,
                 dut.execution.LANE[1].lane.alu_result, dut.execution.LANE[0].lane.alu_result},
                dut.ex_lane_target, dut.ex_effective,
                dut.fe.branch_ctrl.recovery.lane_mispredict, dut.fe.branch_ctrl.recovery.commit_mask,
                dut.fe.branch_ctrl.recovery.mispredict_lane, dut.fe.branch_ctrl.recovery.correct_pc,
                dut.fe.branch_ctrl.recovery.direction_error,
                dut.mem_rd, dut.mem_reg_write, dut.mem_result,
                {dut.registers.registers[15], dut.registers.registers[14], dut.registers.registers[13],
                 dut.registers.registers[12], dut.registers.registers[11], dut.registers.registers[10],
                 dut.registers.registers[9], dut.registers.registers[8], dut.registers.registers[7],
                 dut.registers.registers[6], dut.registers.registers[5], dut.registers.registers[4],
                 dut.registers.registers[3], dut.registers.registers[2], dut.registers.registers[1],
                 dut.registers.registers[0]});
        if (forward)
            // Fontes 0..7 (fonte 0 nos bits baixos), lanes 3..0 nos bits altos; banco x31..x0; RAM 71..64.
            $display("F c=%0d swr=%b shd=%b srd=%b sdat=%b sup=%b psrc=%b prs1=%b prs2=%b hit1=%b hit2=%b bank=%b v1=%b v2=%b regs=%b dm=%b",
                c, dut.source_write, dut.source_has_data, dut.source_rd, dut.source_data,
                dut.superseded, dut.pending_source, dut.pending_rs1, dut.pending_rs2,
                dut.forwarding.hit_rs1, dut.forwarding.hit_rs2, dut.bank_read, dut.rs1_values, dut.rs2_values,
                {dut.registers.registers[31], dut.registers.registers[30], dut.registers.registers[29],
                 dut.registers.registers[28], dut.registers.registers[27], dut.registers.registers[26],
                 dut.registers.registers[25], dut.registers.registers[24], dut.registers.registers[23],
                 dut.registers.registers[22], dut.registers.registers[21], dut.registers.registers[20],
                 dut.registers.registers[19], dut.registers.registers[18], dut.registers.registers[17],
                 dut.registers.registers[16], dut.registers.registers[15], dut.registers.registers[14],
                 dut.registers.registers[13], dut.registers.registers[12], dut.registers.registers[11],
                 dut.registers.registers[10], dut.registers.registers[9], dut.registers.registers[8],
                 dut.registers.registers[7], dut.registers.registers[6], dut.registers.registers[5],
                 dut.registers.registers[4], dut.registers.registers[3], dut.registers.registers[2],
                 dut.registers.registers[1], dut.registers.registers[0]},
                {dut.memory.ram.mem[71], dut.memory.ram.mem[70], dut.memory.ram.mem[69], dut.memory.ram.mem[68],
                 dut.memory.ram.mem[67], dut.memory.ram.mem[66], dut.memory.ram.mem[65], dut.memory.ram.mem[64]});
        if (memory) begin
            // Lanes 3..0 nos bits altos; acertos de bypass {r3o2,r3o1,r3o0,r2o1,r2o0,r1o0}; RAM palavra a palavra.
            $write("M c=%0d mrd=%b mwr=%b f3=%b sd=%b wbs=%b aad=%b msk=%b swd=%b acc=%b mis=%b ill=%b req=%b sto=%b sfp=%b adv=%b ram0=%b hits=%b rdw=%b ldr=%b oor=%b exc=%b pret=%0d ram=",
                c, dut.mem_read, dut.mem_write, dut.mem_funct3, dut.mem_store_data, dut.mem_wb_sel,
                dut.memory.aligned_address, dut.memory.masks, dut.memory.shifted_stores,
                dut.memory.access_valid, dut.misaligned, dut.illegal_op,
                dut.memory.requests, dut.memory.stores, dut.memory.safe_prefix, dut.memory.address_valid,
                {dut.memory.ram.READ_PORT[3].stage[31:0], dut.memory.ram.READ_PORT[2].stage[31:0],
                 dut.memory.ram.READ_PORT[1].stage[31:0], dut.memory.ram.READ_PORT[0].stage[31:0]},
                {dut.memory.ram.READ_PORT[3].FORWARD[2].hit, dut.memory.ram.READ_PORT[3].FORWARD[1].hit,
                 dut.memory.ram.READ_PORT[3].FORWARD[0].hit, dut.memory.ram.READ_PORT[2].FORWARD[1].hit,
                 dut.memory.ram.READ_PORT[2].FORWARD[0].hit, dut.memory.ram.READ_PORT[1].FORWARD[0].hit},
                dut.memory.raw_words, dut.load_result, dut.out_of_range,
                dut.writeback.exception_mask, perf_retired);
            for (i = 0; i < 256; i = i + 1) $write("%h%s", dut.memory.ram.mem[i], i == 255 ? "" : ",");
            $write("\n");
        end
    end
    $finish;
end
endmodule
