# Memória, Writeback e aposentadoria

## 1. Propósito

Executar até 4 loads/stores por ciclo, escrever até 4 resultados no banco
de registradores e **aposentar** as instruções — o momento em que seus
efeitos se tornam estado arquitetural.

## 2. Entradas e saídas principais

| Bloco | Entradas | Saídas |
| --- | --- | --- |
| `memory_subsystem_4wide` | `lane_valid` (= `mem_valid`), `mem_read`, `mem_write`, `effective_address` (= `mem_result`), `store_data`, `funct3` | `load_result`, `misaligned`, `illegal_op`, `out_of_range` |
| `writeback_unit` | `valid_in`, `reg_write_in`, `exception_mask`, `rd_in`, `wb_sel`, resultados | `write_enable[3:0]`, `write_addresses`, `write_data` |
| `register_bank` | 4 portas de escrita | estado x1..x31 (escrito na borda) |
| CPU | `mem_valid`, `mem_pc` | `retire_valid`, `retire_pc` |

## 3. Comportamento

### 3.1 Load/Store Unit (uma por lane)

`load_store_unit` alinha o endereço à palavra e formata dados
(little-endian):

- **Stores**: `SB` / `SH` / `SW` geram `store_word` deslocado e
  `store_mask` de bytes (`4'b0001 << addr[1:0]`, `4'b0011 << ...`, `1111`).
- **Loads**: `LB`/`LH` estendem sinal, `LBU`/`LHU` estendem zero, `LW` passa.
- Acesso desalinhado ou `funct3` inválido → `access_valid = 0`
  (`misaligned`/`illegal_op`), nenhuma escrita.

### 3.2 RAM 4R/4W (`memory_4wide.v`)

Quatro portas reais por ciclo, leitura **combinacional**, escrita na borda.
Dentro de um grupo, a semântica é a da ordem de programa (ordem de lane):

```verilog
// memory_4wide.v, 59-67 (porta de leitura da lane r)
for (older=0; older<r; older=older+1) begin: FORWARD
    wire hit = request_valid[older] && write_enable[older] &&
               address_valid[older] && (address[older*32 +: 32] == address[r*32 +: 32]);
    for (byte_no=0; byte_no<4; byte_no=byte_no+1) begin: BYTE
        assign stage[(older+1)*32+byte_no*8 +: 8] =
            (hit && byte_enable[older*4+byte_no]) ? write_data[older*32+byte_no*8 +: 8]
                                                  : stage[older*32+byte_no*8 +: 8];
```

- Um load **vê** os stores de lanes mais antigas do mesmo ciclo (bypass byte a byte).
- Um load **não vê** stores de lanes mais jovens.
- Dois stores no mesmo byte: vence a lane mais jovem; bytes diferentes se combinam.
- Endereço fora da RAM (`DMEM_WORDS`): leitura 0, sem escrita, `out_of_range`.

`memory_arbiter` é um distribuidor 4→4 trivial (`grant = request_valid`):
não há disputa de porta. `memory_subsystem_4wide` bloqueia acessos de
lanes mais jovens que um acesso com falha (`safe_prefix`).

### 3.3 Writeback (`writeback_unit.v`)

```verilog
// writeback_unit.v, 29-38
case (wb_sel[i*2 +: 2])
    2'b00: write_data[i*32 +: 32]=alu_result[i*32 +: 32];
    2'b01: write_data[i*32 +: 32]=mem_result[i*32 +: 32];
    2'b10: write_data[i*32 +: 32]=pc_plus4[i*32 +: 32];
    2'b11: write_data[i*32 +: 32]=upper_immediate[i*32 +: 32];
endcase
if (valid_in[i] && reg_write_in[i] && !exception_mask[i] && rd_in[i*5 +: 5]!=5'd0)
    write_enable[i]=1;
```

Na CPU, `alu_result`, `pc_plus4` e `upper_immediate` recebem todos
`mem_result`: a `execution_lane` já selecionou PC+4/imediato em EX. Na
prática o writeback escolhe entre "resultado de EX" e "dado do load".
`exception_mask` impede a escrita de loads com acesso inválido (sem trap).

### 3.4 Banco de registradores e aposentadoria

As 4 escritas acontecem na mesma borda, em ordem de lane (a lane mais jovem
vence em WAW). `x0` nunca é escrito.

```verilog
// central_processing_unit.v, 293-294
assign retire_valid = mem_valid;
assign retire_pc = mem_pc;
```

**Aposentar = sair de MEM/WB** (`retire_valid = mem_valid`). Instruções
ilegais nunca aposentam: são consumidas da janela mas não emitidas
(`issue_valid = consumed & ~illegal`), logo não contam em `perf_retired`.
Como a emissão é em ordem e não há stall
depois dela, a aposentadoria é em ordem; e como um desvio só anula
instruções mais jovens (que estão no máximo em EX), **nenhum store ou
escrita do caminho errado chega ao estado arquitetural**.

## 4. Interação com os demais componentes

- Recebe o registrador EX/MEM ([execution.md](execution.md)); lanes
  anuladas por `kill_mask` chegam como `mem_valid = 0` (bolhas).
- `wb_write_*` é também a fonte de forwarding 4–7 para o estágio ID/IS no
  mesmo ciclo ([hazards-forwarding.md](hazards-forwarding.md)).
- `retire_valid` alimenta `perf_retired`.

## 5. Exemplos concretos

### 5.1 Store → load no mesmo grupo (programa `hazards`, ciclo 23)

```asm
0x6C  sw  x13, 0x110(x0)   # x13 = 0x77    (lane 0 em MEM/WB)
0x70  lw  x14, 0x110(x0)   #               (lane 1 em MEM/WB)
0x74  add x15, x14, x14    # na janela, emitido neste mesmo ciclo
```

No ciclo 23 as duas estão em MEM/WB: o store grava `M[0x110] = 0x77` na
borda, mas o load da lane 1 já lê 0x77 **no mesmo ciclo** pelo bypass da
RAM; o writeback escreve `x14 = 0x77` e o mesmo valor é encaminhado para
`add x15` (fonte 6 = MEM/WB lane 1). Resultado final: `x14 = 0x77`,
`x15 = 0xEE`.

### 5.2 Formatação de bytes (programa `memory`, valores do estado final de referência)

Após `sw x8, 0x200(x0)` com `x8 = 0x12345678`:

| Instrução | Bytes lidos | Resultado |
| --- | --- | --- |
| `lb x11, 0x200(x0)` | `0x78` | `x11 = 0x00000078` |
| `lbu x12, 0x203(x0)` | `0x12` | `x12 = 0x00000012` |
| `lh x13, 0x202(x0)` | `0x1234` | `x13 = 0x00001234` |
| `lhu x14, 0x200(x0)` | `0x5678` | `x14 = 0x00005678` |

### 5.3 Quatro aposentadorias no mesmo ciclo (programa canônico, ciclo 3)

MEM/WB contém os 4 `addi`: `write_enable = 1111`, `rd = 1,2,3,4`, dados
1, 2, 3, 4; `retire_valid = 1111`. Na borda do fim do ciclo 3, x1..x4 são
escritos juntos.

## 6. Particularidades e limitações

- A RAM 4R/4W em flip-flops é a maior parte da área da síntese genérica
  (~48% das células, Yosys genérico — não é área ASIC).
- Não há store buffer nem rollback: a correção depende de stores só
  chegarem a MEM/WB depois de todo desvio mais antigo ter sido resolvido
  (garantido pela estrutura do pipeline).
- Acesso inválido não gera trap: o load não escreve o registrador e os
  acessos mais jovens do grupo são bloqueados, mas a execução continua.
  Consequências que **não** são visíveis nos testes existentes:
  - um **load mais jovem bloqueado** pelo `safe_prefix` não tem erro
    próprio (`exception_mask = 0`), recebe `load_result = 0` e **escreve 0
    no seu `rd`**. Verificado em simulação nesta auditoria: grupo
    `lw x1, 0x101(x0)` (desalinhado, L0) + `lw x2, 0x100(x0)` (L1) com
    M[0x100] = 0x55 → `x1` não é escrito e `x2 = 0`;
  - instruções sem acesso à memória no mesmo grupo escrevem normalmente;
  - o acesso com erro (e os bloqueados) **aposentam** mesmo assim:
    `retire_valid = mem_valid` não depende de `misaligned`/`illegal_op`/
    `out_of_range`.
- O dado do load existe só em MEM/WB → 1 ciclo de load-use.
- A RAM de dados **não tem reset** (`memory_4wide.v`, cabeçalho): o
  conteúdo inicial é indefinido em simulação até ser escrito. O
  `cpu_program_tb` zera a RAM antes de rodar (`tests/cpu_program_tb.v:67`),
  o que coincide com o simulador ISA de referência (memória zerada).

## Referências

- [`src/memory_subsystem_4wide.v`](../../src/memory_subsystem_4wide.v) (44–100), [`src/load_store_unit.v`](../../src/load_store_unit.v) (27–85), [`src/memory_arbiter.v`](../../src/memory_arbiter.v), [`src/memory_4wide.v`](../../src/memory_4wide.v) (36–85).
- [`src/writeback_unit.v`](../../src/writeback_unit.v) (25–40), [`src/register_bank.v`](../../src/register_bank.v) (34–45).
- [`src/central_processing_unit.v`](../../src/central_processing_unit.v) — EX/MEM (256–271), memória (277–281), writeback (285–291), aposentadoria (293–294).
- Testes: `tests/load_store_unit_tb.v`, `tests/memory_arbiter_tb.v`, `tests/memory_4wide_tb.v`, `tests/memory_4wide_random_tb.v`, `tests/memory_subsystem_4wide_tb.v`, `tests/writeback_unit_tb.v`, `tests/register_bank_tb.v`, `tests/gabriel_integration_tb.v`, `tests/cpu_program_tb.v` (`+program=memory`, `+program=hazards`).
- Contrato: [`docs/GABRIEL_BACKEND_CONTRACT.md`](../GABRIEL_BACKEND_CONTRACT.md) (semântica de conflitos, ainda válida).
