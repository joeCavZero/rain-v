# EP 03 — Decode e Issue: quem pode ir agora?

> Duração-alvo: 90 s · Formato: 1920×1080, 30 fps · Narração pt-BR complementar ([03-decode-issue-narration.md](03-decode-issue-narration.md))
> Status: **implementado** (G1 e G2 em [AUDIT_G1_G2.md](../../AUDIT_G1_G2.md); G3 em [AUDIT_G3_EP03.md](../../AUDIT_G3_EP03.md), 2026-12-05; G4 pendente em [AUDIT_G4_EP03.md](../../AUDIT_G4_EP03.md)) · RTL: commit `2d61cd6` (src idêntico em `14a5ab7`)
> Especificação visual: [03-decode-issue-visual.md](03-decode-issue-visual.md) · Dados: `videos/data/t1_decode_issue.json`

## A. Objetivo didático

1. A **janela** são as 4 instruções mais antigas da fila, decodificadas em
   paralelo por 4 decoders.
2. O banco de registradores tem **8 portas de leitura** (rs1 e rs2 das 4
   lanes): as lanes não disputam portas.
3. **RAW dentro do grupo**: uma lane não pode usar o resultado de uma lane
   mais antiga do mesmo grupo, porque ele ainda não existe.
4. A emissão é o **maior prefixo pronto**: a primeira lane bloqueada
   segura todas as seguintes, mesmo as que estão prontas; a janela avança
   `issue_count` posições.

Mensagem central: o RAIN-V emite **até** 4 instruções por ciclo, mas só um
prefixo contínuo de instruções prontas avança. Nenhuma instrução mais nova
ultrapassa uma mais antiga bloqueada.

## B. Pré-requisitos

- EP01 (lanes, in-order), EP02 (fila e janela).
- Formato de instrução RISC-V (campos rd, rs1, rs2).

## C. Conceitos técnicos

Decodificação; campos de instrução tipo R; banco de registradores
multiporta; dependência RAW; candidatas prontas × máscara final; emissão
in-order em prefixo; stall. Verilog: laços `for` combinacionais em
`always @(*)`, cadeia de `assign`.

As quatro máscaras do episódio (todas com a lane 3 à esquerda, como no RTL):

| Máscara | O que é | Origem |
| --- | --- | --- |
| `raw_group` | **bruta**: lanes que leem o que uma lane mais antiga do grupo escreve | `dependency_checker.v`, observada |
| "prontas" | candidatas **individualmente** elegíveis: válidas, sem RAW e com operandos disponíveis (`pending_block` = 0) | termos de `issue_unit.v:24-30` sem a cadeia; derivada de sinais observados |
| `consumed` | **restrição de prefixo**: a lane *i* só sai se todas as anteriores saírem | `issue_unit.v:24-30`, observada |
| `issue_valid` | **máscara final de emissão** = `consumed & ~illegal` | `issue_unit.v:33`, observada |

## D. Referências ao RTL

| Arquivo / módulo | Linhas | Sinais | Comportamento usado |
| --- | --- | --- | --- |
| `src/front_end.v` | 133–153 | `decoded_*` | janela = cabeça da fila; 4 decoders |
| `src/instruction_decoder.v` | 18–31 | `opcode`, `rs1`, `rs2`, `rd`, `uses_rs1/2`, `reg_write` | campos e controles |
| `src/register_bank.v` | 23–31 | `read_addresses`, `read_data` | 8 leituras, x0 = 0 |
| `src/dependency_checker.v` | 22–34 | `raw_dependency` | RAW no grupo |
| `src/issue_unit.v` | 21–39 | `consumed`, `issue_valid`, `issue_count`, `stall_request` | prefixo pronto |
| `src/front_end.v` | 123 | `pop_count` | consumo da fila |

## E. Storyboard cronometrado

### Cena 1 — Abertura (00:00–00:04, 4 s)
- **Visual:** `SeriesIntro`; mini-mapa com **Decode/Issue** aceso.
- **Texto na tela (exato):**
  > "RAIN-V"
  > "EP 03 · Decode e Issue: quem pode ir agora?"
- **Verilog / Sinais:** nenhum. **Relação com o RTL:** —
- **Notas Manim:** `SeriesIntro(3, ...)`.

### Cena 2 — A janela e os decoders (00:04–00:16, 12 s)
- **Objetivo:** mostrar de onde vêm as 4 instruções e o que o decoder extrai.
- **Visual:** `QueueBuffer` (do EP02) à direita, no estado do ciclo 2, com a
  janela de 4 com contorno azul. As 4 entradas da janela vão para os 4
  decoders (violeta), à esquerda, na ordem L0 (mais antiga) em cima. A
  palavra de L0, `0x002082b3`, aparece em binário e se separa em campos:
  `funct7 0000000 | rs2 00010 | rs1 00001 | funct3 000 | rd 00101 | opcode 0110011`,
  e vira `add x5, x1, x2`.
- **Movimento/transições:** separação dos campos 1,2 s; rótulos aparecem
  campo a campo.
- **Texto na tela (exato):**
  > "A janela: as 4 instruções mais antigas da fila."
  > "4 decoders extraem registradores, imediato e sinais de controle."
- **Rótulos:** "Janela", "Fila", "Decode/Issue", "decoder", "OP", "add".
- **Verilog:** `instruction_decoder.v:21-23`
  ```verilog
  assign rs1 = instruction[19:15];
  assign rs2 = instruction[24:20];
  assign rd = instruction[11:7];
  ```
- **Sinais/valores:** T1 ciclo 2, L0 = `0x10: add x5, x1, x2` (`002082b3`).
- **Relação com o RTL:** bloco `DECODE` (`front_end.v:141-153`).
- **Notas Manim:** campos com cores neutras (não usar cores de estágio).

### Cena 3 — Oito leituras ao mesmo tempo (00:16–00:28, 12 s)
- **Objetivo:** banco multiporta.
- **Visual:** banco de registradores vertical (x0–x7 visíveis). Os campos
  rs1 e rs2 das 4 lanes (janela do ciclo 2) ligam-se ao banco por 8 setas
  finas; 8 dados voltam juntos, sem valor numérico. Destaque para `x0` com
  o rótulo "sempre 0".
- **Movimento/transições:** as 8 setas são desenhadas juntas (0,8 s);
  dados retornam juntos.
- **Texto na tela (exato):**
  > "8 portas de leitura: rs1 e rs2 das 4 lanes juntas."
  > "x0 sempre vale 0."
- **Rótulos:** "Banco de registradores", "sempre 0".
- **Verilog:** `register_bank.v:26-28`
  ```verilog
  for (r = 0; r < 8; r = r + 1) begin
      selected_read = read_addresses[r*5 +: 5];
      if (selected_read != 5'd0)
  ```
- **Sinais/valores:** endereços de leitura do ciclo 2 (`x_decode.rs1/rs2`); nenhum valor de dado.
- **Relação com o RTL:** `central_processing_unit.v:178-181` (`{decoded_rs2, decoded_rs1}`).
- **Notas Manim:** os valores que de fato chegam à execução podem vir do
  forwarding (EP05) — não mostrar valores numéricos aqui para não induzir erro.

### Cena 4 — Ciclo 1: todas independentes (00:28–00:40, 12 s)
- **Objetivo:** caso feliz — 4 emitidas.
- **Visual:** janela do ciclo 1: L0–L3 = `addi x1,x0,1` … `addi x4,x0,4`,
  com os campos rd, rs1, rs2 ("—" = campo não usado). O
  `dependency_checker` compara cada lane com as anteriores: 6 comparações
  (triângulo "L0 L1 L2") ficam cinza. Máscara `raw_group = 0000` em coluna
  (bit de cada lane na altura da lane). `issue_valid = 1111`; no tique, os 4
  tokens vão para as lanes de Execute, na mesma altura.
- **Movimento/transições:** comparações aparecem em 1 s; máscara; saída 0,8 s.
- **Texto na tela (exato):**
  > "Ciclo 1: nenhuma lê o que outra escreve."
  > "As 4 são emitidas juntas: issue_valid = 1111"
- **Rótulos:** "rd", "rs1", "rs2", "raw_group", "issue_valid", "Execute", "L3…L0", "j < l".
- **Verilog:** nenhum.
- **Sinais/valores:** T1 ciclo 1: `raw_group = 0000`, `issue_valid = 1111`, `issue_count = 4`.
- **Relação com o RTL:** `dependency_checker.v:25-33`.
- **Notas Manim:** rótulo "L3…L0" sob as máscaras (primeira aparição).

### Cena 5 — Ciclo 2: dependência dentro do grupo (00:40–00:58, 18 s)
- **Objetivo:** RAW no grupo.
- **Visual:** janela do ciclo 2: L0 `add x5,x1,x2` · L1 `add x6,x5,x3` ·
  L2 `add x7,x6,x4` · L3 `beq x0,x0,0x24`. Setas vermelhas: `rd` de L0
  (x5) → `rs1` de L1; `rd` de L1 (x6) → `rs1` de L2. As comparações (0,1) e
  (1,2) acendem "="; as demais "≠". `raw_group = 0110` (L1 e L2).
  O `beq` não escreve registrador (rd "—") e só lê x0: nenhuma dependência.
  Painel de código abaixo.
- **Movimento/transições:** cada seta 0,8 s com pulso no campo
  correspondente; máscara atualiza bit a bit.
- **Texto na tela (exato):**
  > "add x6 lê x5, que add x5 ainda vai calcular."
  > "Dependência RAW dentro do grupo: raw_group = 0110"
- **Verilog:** `dependency_checker.v:25-26`
  ```verilog
  for (l = 0; l < 4; l = l + 1)
      for (j = 0; j < l; j = j + 1)
  ```
- **Sinais/valores:** T1 ciclo 2: `raw_group = 0110`.
- **Relação com o RTL:** as 4 lanes executam no mesmo ciclo; o resultado
  de L0 não existe enquanto L1 lê.
- **Notas Manim:** `j < l` destacado: "só olha para lanes mais antigas".

### Cena 6 — Emissão em prefixo (00:58–01:14, 16 s)
- **Objetivo:** in-order: o primeiro bloqueio para tudo.
- **Visual:** coluna "prontas" = `1001` (L0 e o `beq` estão prontas
  sozinhas). Coluna `issue_valid` com a cadeia de 4 elos
  `consumed[0] → [1] → [2] → [3]`: L0 verde (sai); elo 1 vermelho com
  cadeado (RAW); elos 2 e 3 cinza. L3 (`beq`) recebe o rótulo "pronta, mas
  espera". `issue_valid = 0001`, `issue_count = 1`. No tique, só L0 vai para
  Execute; as outras sobem uma lane, na mesma ordem, e `addi x8` entra em L3.
- **Movimento/transições:** a cadeia "acende" de cima para baixo e para no
  elo 1 (1,5 s).
- **Texto na tela (exato):**
  > "A primeira lane bloqueada segura todas as seguintes."
  > "O beq está pronto, mas espera: sem ultrapassagens."
  > "issue_valid = 0001 · issue_count = 1"
- **Rótulos:** "prontas", "pronta, mas espera", "pending_block: operando ainda não disponível (EP 05)".
- **Verilog:** `issue_unit.v:24-25`
  ```verilog
  assign consumed[0] = group_valid[0] & (~pending_block[0]) & (~raw_group[0]);
  assign consumed[1] = consumed[0] & group_valid[1] &
  ```
- **Sinais/valores:** T1 ciclo 2 (`pending_block = 0000`); tique para o ciclo 3.
- **Relação com o RTL:** `issue_valid = consumed & ~illegal` (linha 33).
- **Notas Manim:** `pending_block` aparece no código; legenda auxiliar
  pequena (26 px): "pending_block: operando ainda não disponível (EP 05)".

### Cena 7 — A janela anda (01:14–01:25, 11 s)
- **Objetivo:** consumo parcial e stall.
- **Visual:** fila do ciclo 3 (`head` na célula 5, janela `14 18 1C 20`,
  `raw_group = 0010`, `issue_valid = 0001`); no tique, `head` avança 1
  posição (ciclo 4: janela `18 1C 20 24`, `raw_group = 0000`,
  `issue_valid = 1111`). Quadro "emitidas por ciclo" (ciclos 1–4: 4, 1, 1, 4;
  máximo 4). Painel com a regra do stall.
- **Movimento/transições:** 4 s por ciclo.
- **Texto na tela (exato):**
  > "A janela avança issue_count posições por ciclo."
  > "Se nenhuma lane sai, a janela fica parada: stall."
- **Rótulos:** "emitidas por ciclo", "máximo 4", "0x20 e 0x24 são descartadas no ciclo 5: o beq desvia (EP 04)".
- **Verilog:** `issue_unit.v:39`
  ```verilog
  assign stall_request = group_valid[0] & (issue_count == 3'd0);
  ```
- **Sinais/valores:** T1 ciclos 3–4: `raw_group` 0010 → 0000; `issue_valid` 0001 → 1111.
- **Relação com o RTL:** `pop_count = stall ? 0 : issue_count` (`front_end.v:123`).
- **Notas Manim:** reutiliza `QueueBuffer.tick()` (EP02).

### Cena 8 — Encerramento (01:25–01:30, 5 s)
- **Texto na tela (exato):**
  > "Decodificar · checar dependências · emitir o prefixo pronto"
  > "Próximo: Execute — quatro ALUs e a hora da verdade"
- **Notas Manim:** `SeriesOutro`.

Soma: 4 + 12 + 12 + 12 + 18 + 16 + 11 + 5 = **90 s**.

## F. Exemplo de execução

T1, ciclos 1–4 ([reference-traces.md §1.1](../reference-traces.md#11-tabela-ciclo-a-ciclo)):

| Ciclo | Janela (L0→L3) | `raw_group` | prontas | `issue_valid` | `issue_count` |
| --- | --- | --- | --- | --- | --- |
| 1 | 00 04 08 0C | 0000 | 1111 | 1111 | 4 |
| 2 | 10 14 18 1C | 0110 | 1001 | 0001 | 1 |
| 3 | 14 18 1C 20 | 0010 | 1101 | 0001 | 1 |
| 4 | 18 1C 20 24 | 0000 | 1111 | 1111 | 4 |

Decodificação de `0x002082b3`: funct7 = 0, rs2 = 2, rs1 = 1, funct3 = 0,
rd = 5, opcode = `0110011` (OP) → `add x5, x1, x2`.

## G. Critérios de validação

- [x] Janela = 4 entradas mais antigas da fila (não "o grupo buscado") — `front_end.v:133-139`.
- [x] 8 leituras do banco; x0 lido como 0 — `register_bank.v:26-30`.
- [x] `raw_group` = 0000, 0110, 0010, 0000 nos ciclos 1–4 (traço T1).
- [x] `issue_valid` = 1111, 0001, 0001, 1111 nos ciclos 1–4.
- [x] O `beq` não é emitido no ciclo 2 apesar de independente (prefixo).
- [x] Campos da instrução conferem com a codificação `002082b3`.
- [x] Nenhuma afirmação de reordenação ou emissão fora de ordem.

(Conferidos por `videos/tests/test_ep03.py`.)

## H. Notas de produção

- **Natureza das cenas:** 1 abertura · 2 traço T1 c2 (decodificação de 0x10) · 3 estrutural com os endereços de leitura do c2 (sem valores) · 4 traço T1 c1 → c2 · 5 traço T1 c2 · 6 traço T1 c2 → c3 · 7 traço T1 c3–4 · 8 encerramento.
- **Cria:** `DecodeTable`, `CompareMatrix`, `MaskColumn`, `PrefixChain` (cadeia `consumed`, reutilizável no EP05), `BinaryFields`, `RegisterReadPorts` (`videos/src/rainv/components/decode.py`).
- **Reutiliza:** `QueueBuffer`, `BitMask`, `InstrToken`, `VerilogPanel`, `StageBlock`, `ClockIndicator`, `CaptionBand`, `PipelineMiniMap`.
- **Reutilizado por:** EP05 (cadeia `consumed` com `pending_block`), EP07.
- **Revisão G3** (2026-12-05): textos das cenas 3 e 5 encurtados (limite de 12 palavras), painéis Verilog reduzidos ao que cabe na tela, coluna "prontas" e quadro "emitidas por ciclo" acrescentados, nota sobre 0x20/0x24. Detalhes em [AUDIT_G3_EP03.md](../../AUDIT_G3_EP03.md).
