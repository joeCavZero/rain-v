# Revisão G3 do EP06 — Memory e Writeback: o resultado vira estado

> Data: 2026-12-05 · RTL: `src/` idêntico ao commit `2d61cd6` (`git status -- src tests scripts` vazio) ·
> Escopo: roteiro [06-memory-writeback.md](videos/episodes/06-memory-writeback.md) e a nova especificação
> visual [06-memory-writeback-visual.md](videos/episodes/06-memory-writeback-visual.md). Mesmo procedimento
> dos G3 do [EP01](AUDIT_G3_EP01.md) ao [EP05](AUDIT_G3_EP05.md). Nenhum commit.

## A. Resultado

### **G3 APROVADO** — EP06 "Memory e Writeback: o resultado vira estado"

A aprovação é documental e foi feita pelo agente, como a tarefa permite. Ela se baseia em três coisas:

- a leitura do RTL citado (seção D);
- dois traços novos, gerados por instrumentação **só de leitura** (seção E);
- a conferência automática de cada afirmação contra esses traços (`MemWBTrace` e `tests/test_ep06.py`).

O roteiro aprovado no G1/G2 tinha 7 cenas. A Fase 11 pede 8 cenas e 90 s. O roteiro foi revisado para a
estrutura 4 + 10 + 16 + 10 + 20 + 13 + 12 + 5 = 90 s e recebeu narração. Nenhum texto do G1/G2 foi
mantido se contradizia o traço.

### Conflitos registrados

| Id | Roteiro G1/G2 | Encontrado | Decisão |
| --- | --- | --- | --- |
| C-01 | Cena 3: bytes e little-endian (programa `memory`, T3, estado final) | Não há traço ciclo a ciclo do T3. A estrutura de 8 cenas pedida pela Fase 11 não deixa tempo para essa cena | Cena removida. Formatação LB/LH/LBU/LHU fica para outro momento; a LSU é citada só pelo alinhamento (`access_valid`) |
| C-02 | "Até 4 loads e stores por ciclo, em qualquer combinação" | O RTL aceita 4 (`memory_arbiter.v:26-28`, `memory_4wide.v:5-6`). O traço T2 tem no máximo **2** pedidos num ciclo (só no c23); os programas `memory` e `mixed`, nos 60 primeiros ciclos, também no máximo 2 | "4" só como capacidade **estrutural** (cena 4), com o rótulo "observado no programa hazards: até 2 acessos por ciclo" |
| C-03 | Cena 5: writeback com o T1 c3 (4 `addi`) | O T1 c3 mostra 4 escritas, mas nenhuma escolha entre Execute e memória | Writeback com T2 c25 (`add` = Execute, `lw` = memória) e T2 c9 (store e nops não escrevem) |
| C-04 | Cena 4: seta de forwarding do writeback para `add x15` | É assunto do EP05 e disputaria a atenção com o bypass dentro da RAM | Removida |
| C-05 | Cena 6: só ● e um fantasma em 0x20 | A tarefa pede distinguir quem aposenta escrevendo, quem aposenta sem escrever e quem foi anulado | ●/○/✕ + contagem por ciclo + contador "17 aposentadas · 12 escritas · 19 ciclos" |
| C-06 | Encerramento com 17 palavras em 5 s (B-15) | Leitura acima de palavras/3 | Resumo encurtado: "4 portas · ordem de programa · aposentadoria em ordem" (8 + 7 = 15 palavras) |
| C-07 | Sem narração | A Fase 11 pede voz R + trilha | 23 falas (ver [narração](videos/episodes/06-memory-writeback-narration.md)) |
| C-08 | Referências da seção D | `writeback_unit.v:36-38` estava certo; faltavam `memory_arbiter.v:26-28`, `central_processing_unit.v:279, 287-289, 324`, `memory_4wide.v:15` | Tabela D refeita |
| C-09 | "M[0x110] = 0 antes da borda" | O 0 vem do banco de testes (`tests/cpu_program_tb.v:67`, repetido em `videos/tools/trace_tb.v`). O RTL **não** tem reset de RAM (`memory_4wide.v:15`) | A tela diz "zerada pelo banco de testes · o RTL não tem reset" |
| C-10 | — | No c23, o traço mostra `hit` (L3←L0) = 1, mas a L3 está inválida e sem pedido, e a porta lê 0 (`memory_4wide.v:57, 70`) | Não é mostrado; registrado aqui e testado (`test_05`) |

## B. Revisão cena por cena

| Cena | Natureza | Caso no traço | Afirmação conferida |
| --- | --- | --- | --- |
| 1 Abertura | — | — | — |
| 2 Entrada | estrutural + T2 c5–6 | `lw x5, 0x100(x0)` (PC 0x1C), L0 | endereço 0x100 = 0 + 0x100 calculado em EX no c5 (`x_exec`), igual a `mem_result` no c6 |
| 3 Load e store | T2 c6 → 7, c9 → 10 | c6: o load lê 0x55, x5: 7 → 0x55 no c7. c9: `sw x6, 0x108(x0)` (0xAA, máscara 1111), `addi x8, x0, 3`, 2 nops | RAM e banco mudam na mesma borda; o store não tem `write_enable`; os nops têm `reg_write` = 1 com rd = x0 |
| 4 Quatro portas | estrutural + T2 c10 | c10: `mem_valid` 0111; só a L1 (`lw x8, 0x104(x0)`) pede | `grant = request_valid`, `stalled_requests = 0`; uma lane sem load/store ou inválida não pede |
| 5 sw/lw 0x110 | T2 c23 → 24 | L0 `sw x13, 0x110(x0)` (PC 0x6C, dado 0x77); L1 `lw x14, 0x110(x0)` (PC 0x70); L2 e L3 inválidas | RAM antes = 0; estágio 0 da porta da L1 = 0; `hit` L1←L0; `read_word` = 0x77; no c24, M[0x110] = 0x77 e x14 = 0x77 |
| 6 Writeback | T2 c24 → 25 → 26 | L0 `add x15, x14, x14` (`wb_sel` 0, 0xEE); L1 `lw x16, 0x110(x0)` (`wb_sel` 1, 0x77, sem bypass) | `wb.data` = mux por `wb_sel`; `write_enable` = 0011; x15 e x16 escritos na mesma borda |
| 7 Aposentadoria | T1 c0–18 | 17 aposentadas, 12 escritas | `retire_valid = mem_valid`; cronograma igual ao de `tests/central_processing_unit_tb.v`; `perf_retired` acumula `popcount`; anuladas (c6 L2–L3, c10 L1–L3, c15 L1, c18 L1–L3) nunca válidas |
| 8 Encerramento | — | — | — |

## C. Revisão dos textos

- Todas as legendas e rótulos estão entre aspas no roteiro (teste `test_captions_are_verbatim_from_storyboard`,
  `test_labels_are_from_storyboard`), com no máximo 12 palavras e 11 u de largura.
- As legendas que citam números (05a, 05c, 07b) são conferidas contra o traço por `_check_captions`.
- Nenhum texto afirma reset de RAM, arbitragem, espera por porta, cache, store buffer, trap ou "desfazer".
- O termo "aposentar" é definido na tela (07a) antes do contraste "aposentadas ≠ escritas" (07b).

## D. Fidelidade técnica (roteiro × RTL × traço)

| Afirmação | RTL | Traço |
| --- | --- | --- |
| Endereço vem de Execute | `central_processing_unit.v:262, 279` (`mem_result` → `effective_address`) | `test_03`: os 10 pedidos de T2 têm endereço = `alu_result` = rs1 + imediato do ciclo anterior |
| Memory e Writeback são um estágio | não há registrador entre `memory` (277–281) e `writeback` (285–291) | `wb.data` de um load = `load_result` do mesmo ciclo |
| Lane inválida não pede | `memory_subsystem_4wide.v:50-51, 63, 79` | `test_08`: nenhuma lane inválida pede, grava, escreve ou aposenta |
| 4 portas sem arbitragem | `memory_arbiter.v:26-28` | máximo observado: 2 (c23) |
| Load vê store mais antigo, nunca o mais jovem | `memory_4wide.v:54-70` (`older<r`) | c23 (`test_05`); RTL executado isoladamente em `test_06` (L0 load × L1 store: o load lê o valor antigo) |
| Duas stores no mesmo byte: vence a mais jovem | `memory_4wide.v:74-85` (laço 0 → 3, `<=`) | não ocorre no traço; demonstrado em `test_06` (simulação do próprio `memory_4wide.v`) |
| RAM e banco mudam na borda | `memory_4wide.v:75`; `register_bank.v:34-45` | `MemWBTrace` confere RAM(c+1) e banco(c+1) em todos os ciclos |
| Condições de escrita | `writeback_unit.v:36-38`; `exception_mask` em `central_processing_unit.v:287` | `test_07`, `test_09` (x0: `addi x0` e `lui x0` no c13) |
| Aposentadoria | `central_processing_unit.v:293-294, 324` | `test_10`, `test_11` |
| RAM sem reset | `memory_4wide.v:15` | o tracer zera a RAM como o testbench; registrado na fonte do JSON |

## E. Dados e instrumentação

- `videos/tools/trace_tb.v` ganhou a opção `+memory` (linha "M"). Ela **só lê** sinais hierárquicos:
  - `mem_read`, `mem_write`, `mem_funct3`, `mem_store_data`, `mem_wb_sel`;
  - as saídas da LSU, `requests`, `stores`, `safe_prefix`, `address_valid`;
  - o estágio 0 e os 6 `hit` de `memory_4wide`, `raw_words`, `load_result`, `out_of_range`, `exception_mask`;
  - `perf_retired` e as 256 palavras da RAM.

  Nenhum valor é forçado.
- `videos/tools/extract_trace.py --memory` gera os grupos `x_memwb`, `x_bypass` e `x_ram`. Os traços anteriores
  (`t1_canonical`, `t1_execute`, `t1_forwarding`, `t2_forwarding`) regeneram **byte a byte iguais**.
- Novos arquivos:
  - `t1_memory_writeback.json`: T1, 19 ciclos, `--check-tb`;
  - `t2_memory_writeback.json`: programa `hazards`, 40 ciclos, `--check-program` contra `hazards.trace.hex`/`.state.hex`.

  Os dois registram o RTL `2d61cd6` e `rtl_dirty = false`. Os grupos comuns são iguais aos de
  `t*_forwarding.json` (teste).
- Os programas não se misturam. As cenas 2–6 usam só T2 e a cena 7 usa só T1, e a troca é dita na tela pelo selo.

## F. Componentes

`videos/src/rainv/components/memwb.py`:

- `MemWBView`, `RamBlock`, `BypassChain`, `WritebackMux` e `RetireTimeline` são novos.
- Reutilizados: `MaskColumn`, `InstrToken`, `RegisterFile`, `VerilogPanel`, `ClockIndicator`, `CaptionBand` e `PipelineMiniMap`.

A geometria está em [06-memory-writeback-visual.md §0](videos/episodes/06-memory-writeback-visual.md#0-quadro-elementos-e-dados).

## G. Testes previstos (em `videos/tests/test_ep06.py`)

Os 12 pedidos:

1. identificação de load;
2. identificação de store;
3. endereços;
4. dados lidos/escritos;
5. sw/lw 0x110;
6. prioridade entre operações simultâneas (com simulação do próprio `memory_4wide.v`);
7. escritas no banco;
8. bloqueio de escritas inválidas;
9. x0;
10. aposentadoria em ordem (contra o cronograma do testbench);
11. contagem de aposentadas;
12. JSON = simulação nova.

Mais:

- textos e narração;
- estrutura da cena;
- literais proibidos;
- geometria;
- painéis Verilog;
- JSON adulterado recusado (10 casos);
- `check_program`;
- grupos comuns;
- manifesto.

## H. Pendências e ressalvas para a revisão humana

| Id | Pendência | Onde |
| --- | --- | --- |
| P-1 | Confirmar a saída da cena de bytes/little-endian (C-01) | G4 |
| P-2 | Confirmar "4 acessos" só como estrutura, com o máximo observado = 2 (C-02) | G4 |
| P-3 | Escuta humana da narração do EP06 (voz R) | G4 |
| P-4 | Pronúncia de "RAIN-V" ("Rêin Fáiv", `candidata` na série) | G4 |
| P-5 | Licença da trilha (a mesma do EP01–EP05) | publicação |
| P-6 | Commit das alterações (a tarefa proíbe commits) | proveniência |

Nenhuma pendência bloqueia a implementação.

## I. Autorização de implementação

O G3 está aprovado, e a implementação do EP06 está autorizada seguindo
[06-memory-writeback-visual.md](videos/episodes/06-memory-writeback-visual.md). O vídeo resultante vai
para o G4 com o estado **"G4 — PENDENTE DE REVISÃO HUMANA"**.
