# Validação técnica

Como garantir que roteiros e animações representam o RAIN-V **como o RTL
o implementa**. Usado pelo [Technical Reviewer](../agents/technical-reviewer.md)
e por qualquer agente antes de entregar.

## 1. Fontes de verdade (em ordem de prioridade)

1. **RTL** em `src/` (commit registrado no roteiro).
2. **Simulação** do RTL (testes existentes e traços de
   [reference-traces.md](reference-traces.md)).
3. **Testbenches** em `tests/` (o que eles verificam com `$fatal` é fato).
4. Documentação em `docs/architecture/` (derivada de 1–3).
5. Documentos de integração antigos (`docs/*.md` em maiúsculas) — conferir
   a lista de [divergências](../architecture/rtl-reference.md#4-divergências-entre-documentação-comentários-e-rtl).

Comentários de cabeçalho no RTL **não** são fonte de verdade quando
contradizem o código (ver D3–D8).

## 2. Afirmações proibidas (erros comuns a evitar)

| Não dizer / mostrar | Porque | Correto |
| --- | --- | --- |
| "pipeline clássico de 5 estágios" | MEM e WB são um estágio; há uma fila no lugar de IF/ID | 4 estágios: Fetch · Decode/Issue · Execute · Memory/Writeback, com fila entre Fetch e Decode |
| "execução fora de ordem", "reordena instruções" | `issue_unit` emite só prefixo | in-order, prefixo pronto |
| "o forwarding acontece em EX" | o mux de forwarding está no estágio ID/IS, antes do ID/EX | os valores são escolhidos na emissão; EX recebe operandos prontos |
| "cache", "memória principal", "barramento externo" | não existem | ROM e RAM internas, leitura combinacional |
| "stall em EX/MEM" | depois da emissão não há stall | stall só na janela (Decode/Issue) |
| "a ALU do load entrega o dado" | em EX o load só tem o endereço | dado do load existe só em MEM/WB |
| "o desvio é resolvido no Decode" | resolvido em EX (`ex_lane_taken`) | resolução em EX, 1 ciclo após a emissão |
| "preditor de 2 níveis", "gshare", "RAS" | bimodal simples, sem histórico, sem RAS | 64 contadores de 2 bits + BTB de 16 entradas |
| "exceções precisas", "trap" | não existem | ilegal = no-op; acesso inválido não escreve |
| frequência, área, potência | não medidas de forma válida | omitir |
| IPC sem origem | | sempre com programa e "simulação RTL" |
| `pipeline_registers`, `memory`, `memory_byte_enabled` como parte da CPU | não instanciados | omitir |
| Lane 3 como mais antiga | | **lane 0 = mais antiga**, sempre em cima |

## 3. Extração de traços

O traço é produzido por um **testbench auxiliar fora de `tests/`** (futuro
`videos/tools/trace_tb.v`), que instancia a CPU, carrega o programa,
libera o reset e imprime sinais na borda de descida de cada ciclo. Não
altera RTL nem testes existentes. Esqueleto validado nesta análise:

```verilog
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
    // senão: escrever dut.fe.fetch_unit.rom[i] como em tests/central_processing_unit_tb.v
    if (!$value$plusargs("cycles=%d", ncyc)) ncyc = 20;
    repeat (2) @(posedge clk);
    #1 reset = 0;
    for (c = 0; c < ncyc; c = c + 1) begin
        @(negedge clk);
        $display("C %0d IF %h %b %b %0d WIN %b %h ISS %b %b %b %b EX %b %h %b %b %b MEM %b %h %b",
            c, fetch_pc, dut.fe.fetch_enable, dut.fe.fetch_predicted_taken, dut.fe.queue.occupancy,
            dut.decoded_valid, dut.decoded_pcs, dut.raw_group, dut.forward_source,
            dut.rs1_resolved & dut.rs2_resolved, dut.issue_valid,
            dut.ex_valid, dut.ex_pc, dut.ex_lane_taken, dut.kill_mask, dut.mispredict,
            dut.mem_valid, dut.mem_pc, dut.wb_write_enable);
    end
    $finish;
end
endmodule
```

Comandos (da raiz do repositório):

```sh
iverilog -g2012 -s trace_tb -o /tmp/trace.out src/*.v videos/tools/trace_tb.v
vvp -n /tmp/trace.out +cycles=19                               # T1 (programa canônico)
vvp -n /tmp/trace.out +hex=inputs/cpu/hazards.hex +cycles=40   # T2
```

Sinais internos adicionais usados em [reference-traces.md](reference-traces.md):
`dut.forwarding.hit_rs1/hit_rs2`, `dut.pending_rs1/pending_rs2`,
`dut.ex_result`, `dut.wb_write_address/wb_write_data`,
`dut.fe.branch_ctrl.predictor.counters`, `dut.fe.branch_ctrl.btb.entry_valid/entry_target`,
`dut.registers.registers[]`.

Vetores empacotados (`decoded_pcs`, `ex_pc`, `mem_pc`) são impressos com a
**lane 3 à esquerda**, como as máscaras.

**Conferência obrigatória do tracer:** para T1, a coluna `mem_valid` deve
reproduzir exatamente o cronograma de `tests/central_processing_unit_tb.v`
(ciclos 3, 4, 5, 6, 9, 10, 13, 14, 15, 18). Se não reproduzir, o tracer
está errado (amostragem ou reset), não o RTL.

## 4. Checklist por roteiro (antes de aprovar)

- [ ] Toda instrução RISC-V mostrada está no programa citado (T1/T2/T3) ou
      foi simulada e registrada.
- [ ] Todo PC, valor, máscara e número de ciclo confere com
      `reference-traces.md`.
- [ ] Máscaras exibidas com a lane 3 à esquerda e legenda L3…L0.
- [ ] Todo trecho de Verilog é cópia literal de `src/` com intervalo de
      linhas correto no commit indicado.
- [ ] Nenhuma afirmação da tabela da §2.
- [ ] Toda afirmação técnica tem evidência na seção D ou G do roteiro.
- [ ] Números de desempenho trazem programa, configuração e "simulação RTL".
- [ ] Soma das cenas = 90 s ± 3 s; nenhuma cena com texto lido em menos
      de 2 s.
- [ ] Terminologia e cores conforme [visual-style.md](visual-style.md).
- [ ] Itens ⚠ não aparecem como texto na tela.

## 5. Checklist por vídeo renderizado

- [ ] Duração 87–93 s (`ffprobe`).
- [ ] Tempos de cena dentro de ± 1 s do roteiro (`media/<ep>_timing.json`).
- [ ] `CAPTIONS` idêntico ao texto do roteiro (`diff`).
- [ ] `VerilogPanel` passou na verificação de âncora.
- [ ] Contact sheet a 854×480: todo texto legível; ≤ 3 destaques e ≤ 2
      linhas de legenda por quadro.
- [ ] Ordem dos eventos animados = ordem dos ciclos do traço (nenhum
      resultado aparece antes do ciclo em que existe).
- [ ] Cores de estágio corretas em todos os quadros.
- [ ] Os testes do RTL continuam passando (`sh scripts/test_cpu.sh`) no
      commit citado.

## 6. Verificações realizadas nesta etapa de documentação

| Verificação | Resultado |
| --- | --- |
| `sh scripts/test_cpu.sh` | 10 testes PASS (fila, front-end, CPU ciclo a ciclo, 7 programas × 2 configurações contra o simulador ISA) |
| `sh scripts/test_joao.sh`, `test_execution.sh`, `test_dielson.sh`, `test_gabriel.sh`, `test_benjamin.sh` | todos terminam com código 0 |
| Tracer T1 vs. `central_processing_unit_tb` | cronograma de aposentadoria idêntico; estado final idêntico |
| Tracer T2 (`hazards`) vs. `inputs/cpu/hazards.state.hex` | registradores finais idênticos |
| Estado do preditor/BTB para o `blt` | conferido ciclo a ciclo (reference-traces §1.3) |
