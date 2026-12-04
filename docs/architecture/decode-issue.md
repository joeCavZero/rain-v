# Decode, registradores e Issue

## 1. Propósito

Transformar a janela de 4 instruções da fila em sinais de controle,
descobrir **quais delas podem ir para a execução neste ciclo** e entregar a
cada uma seus operandos corretos. A regra central é: **emitir o maior
prefixo pronto da janela, em ordem, sem reordenar**.

## 2. Entradas e saídas principais

| Bloco | Entradas | Saídas |
| --- | --- | --- |
| `instruction_decoder` (×4) | instrução de 32 bits | `rs1`, `rs2`, `rd`, `uses_rs1/2`, `reg_write`, `mem_read/write`, `alu_src_imm`, `alu_op`, `wb_sel`, `branch_type`, `immediate`, `illegal` |
| `dependency_checker` | campos decodificados das 4 lanes | `raw_dependency[3:0]` (RAW **dentro** do grupo) |
| `register_bank` | 8 endereços de leitura (rs1 e rs2 de 4 lanes) | 8 valores de 32 bits |
| `hazard_detection_unit` + `forwarding_unit` | campos decodificados, 8 fontes em voo | valores finais `rs1_values`, `rs2_values`, `rs1_resolved`, `rs2_resolved` — ver [hazards-forwarding.md](hazards-forwarding.md) |
| `issue_unit` | `group_valid`, `illegal`, `raw_group`, `rs*_resolved` | `issue_valid[3:0]`, `issue_count`, `stall_request` |

## 3. Comportamento

### 3.1 Decodificação

O decoder é combinacional e cobre RV32I + `MUL/MULH/MULHSU/MULHU`. Códigos
de `alu_op`: ADD=0 SUB=1 SLL=2 SLT=3 SLTU=4 XOR=5 SRL=6 SRA=7 OR=8 AND=9
MUL=10..13. `wb_sel`: 0 ALU, 1 memória, 2 PC+4, 3 imediato U.
`branch_type`: 0 nenhum, 1 BEQ … 6 BGEU, 7 JAL, 8 JALR.

```verilog
// instruction_decoder.v, 29-31 (tipo R)
7'b0110011: begin // OP
    uses_rs1=1; uses_rs2=1; reg_write=1;
```

Particularidades:

- Load/store usam `alu_op = 0` (ADD) e `alu_src_imm = 1`: a ALU calcula o
  endereço `rs1 + imm`.
- AUIPC: `alu_src_imm = 1` e `uses_rs1 = 0`; a `execution_unit` deduz
  `alu_src_pc = alu_src_imm & ~uses_rs1` e usa o PC como operando A.
- Qualquer opcode não reconhecido (FENCE, SYSTEM, DIV/REM…) liga `illegal`
  e zera todos os controles: a instrução vira **no-op**.
- `immediate_generator` produz os imediatos I, S, B, U e J com sinal.

### 3.2 Leitura do banco de registradores

`register_bank` tem **8 portas de leitura combinacionais** (rs1 e rs2 das
4 lanes) e 4 de escrita síncronas. `x0` sempre lê 0. O banco **não faz
forwarding**: um valor escrito na borda só aparece na leitura do ciclo
seguinte; o que está em voo vem da `forwarding_unit`.

### 3.3 Dependências dentro do grupo

```verilog
// dependency_checker.v, 25-30
for (l = 0; l < 4; l = l + 1)
    for (j = 0; j < l; j = j + 1)
        if (valid[l] && valid[j] && reg_write[j] && (rd[j*5 +: 5] != 5'd0)) begin
            if ((uses_rs1[l] && (rs1[l*5 +: 5] == rd[j*5 +: 5])) ||
                (uses_rs2[l] && (rs2[l*5 +: 5] == rd[j*5 +: 5])))
                raw_bits[l] = 1'b1;
```

A lane `l` tem RAW se lê um registrador escrito por uma lane **mais antiga**
`j < l` do mesmo grupo. Como as 4 lanes executam em paralelo, o valor ainda
não existe: a lane `l` precisa esperar o ciclo seguinte (quando o produtor
estará em EX e poderá encaminhar). WAW é apenas informativo (o banco resolve
por ordem de lane).

### 3.4 Emissão em prefixo

```verilog
// issue_unit.v, 21-33
wire [3:0] pending_block = (~rs1_resolved) | (~rs2_resolved);
assign consumed[0] = group_valid[0] & (~pending_block[0]) & (~raw_group[0]);
assign consumed[1] = consumed[0] & group_valid[1] &
                     (~pending_block[1]) & ((~raw_group[1]) | illegal[1]);
// ... idem para 2 e 3
assign issue_valid = consumed & (~illegal);
```

`consumed` só pode ser `0000`, `0001`, `0011`, `0111` ou `1111`: a primeira
lane bloqueada interrompe a cadeia e tudo atrás dela espera, mesmo que
esteja pronto. `issue_count` (0–4) é quanto sai da fila;
`stall_request = group_valid[0] & (issue_count == 0)`.

A lane `i` emitida ocupa a lane `i` do registrador ID/EX e, daí em diante,
a mesma lane em EX e MEM/WB.

## 4. Interação com os demais componentes

- Recebe a janela do [fetch](fetch.md); devolve `issue_count` (pop) e
  `stall`.
- Usa as fontes em voo de EX e MEM/WB para hazards e forwarding
  ([hazards-forwarding.md](hazards-forwarding.md)).
- Escreve o registrador ID/EX, entregando à [execução](execution.md) os
  operandos já resolvidos.
- Em mispredict, o grupo emitido neste ciclo é descartado (`ex_valid <= 0`).

## 5. Exemplo concreto (programa canônico)

**Ciclo 1** — janela `0x00 0x04 0x08 0x0C` (4 × `addi xN, x0, N`):
nenhuma dependência, `raw_group = 0000`, `issue_valid = 1111`,
`issue_count = 4`. Quatro instruções emitidas no mesmo ciclo.

**Ciclo 2** — janela:

| Lane | PC | Instrução | rs1 | rs2 | rd | RAW no grupo? |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0x10 | `add x5, x1, x2` | x1 | x2 | x5 | não |
| 1 | 0x14 | `add x6, x5, x3` | x5 | x3 | x6 | **sim** (x5 da lane 0) |
| 2 | 0x18 | `add x7, x6, x4` | x6 | x4 | x7 | **sim** (x6 da lane 1) |
| 3 | 0x1C | `beq x0, x0, +8` | x0 | x0 | — | não |

`raw_group = 0110` → `consumed = 0001`, `issue_valid = 0001`,
`issue_count = 1`. Só o `add x5` sai; o `beq`, embora independente, fica
atrás da lane bloqueada (prefixo). Os operandos x1 = 1 e x2 = 2 vêm por
forwarding de EX (os `addi` do ciclo 1 estão em EX).

**Ciclo 3** — a janela avançou 1: `0x14 0x18 0x1C 0x20`, `raw_group =
0010` → emite só `add x6` (x5 = 3 encaminhado de EX, x3 = 3 encaminhado de
MEM/WB).

**Ciclo 4** — janela `0x18 0x1C 0x20 0x24`, sem RAW interna →
`issue_valid = 1111`.

## 6. Particularidades e limitações

- A emissão é estritamente em prefixo: uma lane bloqueada impede as
  seguintes (sem out-of-order, sem "pular" instruções).
- Ilegais são consumidas (saem da fila) mas não emitidas
  (`issue_valid = consumed & ~illegal`), podendo deixar "buracos" nas lanes.
- As 8 leituras do banco e as comparações com 8 fontes tornam este estágio
  o mais denso em lógica combinacional.
- MUL está decodificado e testado na ALU (`arithmetic_logic_unit_tb`,
  `execution_lane_tb`: MUL, MULH, MULHSU, MULHU) e `execution_integration_tb`
  passa um `mul` pelo `front_end` real (decoder incluído, linha 149), mas
  **nenhum** programa da CPU completa (`cpu_program_tb`) usa MUL e
  `instruction_decoder_tb` não testa MUL. Na auditoria
  ([AUDIT_G1_G2.md](../AUDIT_G1_G2.md)) um programa ad hoc, fora do
  repositório, executou `mul`, `mulh`, `mulhsu`, `mulhu` e um `mul`
  dependente na CPU completa, com resultados iguais aos calculados em
  Python (ex.: `mul` −3 × 7 = 0xFFFFFFEB; `mulhu` 0x80000000 × 0xFFFFFFFF →
  0x7FFFFFFF). Continua **sem teste de regressão** no repositório.

## Referências

- [`src/instruction_decoder.v`](../../src/instruction_decoder.v) (25–98), [`src/immediate_generator.v`](../../src/immediate_generator.v).
- [`src/dependency_checker.v`](../../src/dependency_checker.v) (22–34).
- [`src/register_bank.v`](../../src/register_bank.v) — leitura (23–31), escrita (34–45).
- [`src/issue_unit.v`](../../src/issue_unit.v) (21–39).
- [`src/central_processing_unit.v`](../../src/central_processing_unit.v) — instâncias (115–118, 178–181, 198–202).
- Testes: `tests/instruction_decoder_tb.v`, `tests/immediate_generator_tb.v`, `tests/dependency_checker_tb.v`, `tests/register_bank_tb.v`, `tests/issue_unit_tb.v`.
