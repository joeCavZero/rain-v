# G4 — Revisão do vídeo renderizado: EP06

> Portão G4 do fluxo de [agents/README.md](agents/README.md) ("vídeo = roteiro = RTL?", checklist de
> [technical-validation.md §5](videos/technical-validation.md#5-checklist-por-vídeo-renderizado)).
> Este documento registra a implementação, as verificações automáticas e as evidências.
> **A revisão visual e a escuta são humanas e ainda não foram feitas.** O agente que produziu o vídeo
> não ouve áudio. Nada aqui aprova voz, pronúncia ou trilha.
>
> **Estado: G4 — PENDENTE DE REVISÃO HUMANA** (§12).

## 1. Resultado do G3

**G3 APROVADO** (revisão documental, [AUDIT_G3_EP06.md](AUDIT_G3_EP06.md)) antes de qualquer código.
O G3 registrou 10 conflitos (C-01…C-10). As decisões aplicadas no vídeo são:

- a cena de bytes/little-endian saiu (C-01);
- "4 acessos" aparece só como capacidade estrutural, com o máximo observado de 2 (C-02);
- o writeback é mostrado com T2 c25 em vez de T1 c3 (C-03);
- a aposentadoria tem três marcas (●/○/✕) e contador (C-05);
- a nota "zerada pelo banco de testes · o RTL não tem reset" (C-09).

O vídeo implementa o roteiro revisado [06-memory-writeback.md](videos/episodes/06-memory-writeback.md) e a
especificação [06-memory-writeback-visual.md](videos/episodes/06-memory-writeback-visual.md).

## 2. Cenas

| Cena | Tempo | Conteúdo | Traço |
| --- | --- | --- | --- |
| 1 Abertura | 0–4 s | título do episódio | — |
| 2 Entrada | 4–14 s | o endereço 0x100 = 0 + 0x100 vem de Execute (c5); Memory e Writeback são um estágio | T2 c5–6 |
| 3 Load e store | 14–30 s | `lw x5` lê 0x55 e x5: 7 → 0x55 na borda; `sw x6` grava 0xAA em 0x108 na borda; o store não escreve no banco | T2 c6→7, c9→10 |
| 4 Quatro portas | 30–40 s | 4 portas, `grant = request_valid`, sem espera; lane inválida ou sem acesso não pede; rótulo "observado no programa hazards: até 2 acessos por ciclo" | T2 c10 |
| 5 sw/lw 0x110 | 40–60 s | RAM ainda 0; cadeia de bypass da porta da L1: estágio 0 = 0, hit L0 → 0x77; lanes mais jovens nunca entram; na borda M[0x110] = 0x77 e x14 = 0x77 | T2 c23→24 |
| 6 Writeback | 60–73 s | mux `wb_sel`: `add x15` (Execute, 0xEE) e `lw x16` (memória, 0x77); regra de `write_enable`; duas escritas na mesma borda | T2 c25→26 |
| 7 Aposentadoria | 73–85 s | linha do tempo T1 com ● aposenta e escreve / ○ aposenta sem escrever / ✕ anulada em Execute; contagem por ciclo; "17 aposentadas · 12 escritas · 19 ciclos" | T1 c0–18 |
| 8 Encerramento | 85–90 s | "4 portas · ordem de programa · aposentadoria em ordem"; próximo episódio | — |

Os ciclos do T2 só avançam (5/6 → 9/10 → 23/24 → 25/26). A troca para o T1 na cena 7 é anunciada pelo selo
"programa T1". Ciclos de programas diferentes não aparecem juntos.

## 3. O caso central: `sw`/`lw` em 0x110 no mesmo ciclo

**Fonte:** `videos/data/t2_memory_writeback.json`, ciclo 23.

| Lane | Instrução | PC | Pedido | Valor |
| --- | --- | --- | --- | --- |
| L0 | `sw x13, 0x110(x0)` | 0x6C | store, máscara 1111 | dado 0x77 |
| L1 | `lw x14, 0x110(x0)` | 0x70 | load | — |
| L2, L3 | inválidas | — | sem pedido | — |

**Prova pelo RTL** (`src/memory_4wide.v:54-70`). Cada porta de leitura `r` monta o dado em estágios:

1. `stage[0]` é a palavra da RAM.
2. Para cada lane **mais antiga** `o < r`, em ordem, os bytes são substituídos quando
   `hit = request_valid[o] && write_enable[o] && address_valid[o] && endereços iguais`.
3. Lanes mais jovens (`o > r`) não estão no laço.
4. A escrita (linhas 74–85) só acontece na borda (`<=`). Por byte, vence a lane mais jovem.

**Prova pelo traço** (`x_bypass`, c23):

- RAM[0x110] = 0 e `stage[0]` da porta da L1 = 0.
- `hit` L1←L0 = 1, o estágio 1 = 0x77 e `read_word` = 0x77.
- No c24: M[0x110] = 0x77 e x14 = 0x77, na mesma borda.
- No c25, `lw x16, 0x110(x0)` lê 0x77 direto da RAM, sem bypass.

**Prova por simulação independente** (`test_06_priority_between_simultaneous_operations`):

- Um testbench próprio simula só `src/memory_4wide.v` no Icarus.
- Load mais antigo que o store no mesmo endereço: lê o valor antigo (`A = 11111111`).
- O store é gravado na borda: `A2 = aaaaaaaa`.
- Stores parciais de lanes mais antigas são combinados por byte: `B = B2 = 0000ccbb`.
- Uma lane sem pedido não lê nem escreve (`C = 0`, `C2` intacto).

**Detalhe (C-10):** no c23 o traço também mostra `hit` L3←L0 = 1. A L3 está inválida e sem pedido, e a
porta lê 0 (`memory_4wide.v:57, 70`). Isso não é mostrado no vídeo; está registrado e testado (`test_05`).

**A RAM sem reset:** o 0 inicial vem do banco de testes (`tests/cpu_program_tb.v:67`, repetido em
`videos/tools/trace_tb.v`). O RTL não tem reset de RAM (`memory_4wide.v:15`). A tela diz isso.

## 4. Load e store

| Fato | RTL | Traço |
| --- | --- | --- |
| Endereço calculado em Execute | `central_processing_unit.v:256-271, 279` | c5: `operand_a` 0 + `operand_b` 0x100 = 0x100 = `mem_result` no c6 |
| Load lê | `load_store_unit.v:27-85`, `memory_4wide.v:70` | c6: 0x55 e x5 = 0x55 no c7; c10: `lw x8, 0x104` lê 0x66; c25 e c27 |
| Store grava só na borda | `memory_4wide.v:74-85` | c9: `sw x6, 0x108` (0xAA, máscara 1111) e M[0x108] = 0xAA no c10 |
| Store não escreve registrador | `writeback_unit.v:36-38` | c9: `write_enable` = 0010 (só `addi x8`) |
| Sem arbitragem nem espera | `memory_arbiter.v:26-28`: `grant = request_valid`, `stalled_requests = 0`, `issue_allow_mask = 1111` | o máximo observado é 2 pedidos, só no c23 |
| Pedido só de lane válida com acesso | `memory_subsystem_4wide.v:50-51, 63, 79` | c10: `mem_valid` 0111, mas só a L1 pede |

O T2 tem 5 loads (c6, c10, c23, c25, c27) e 5 stores (c4, c5, c9, c13, c23), num total de 10 pedidos.

## 5. Writeback e aposentadoria

**Writeback** (`writeback_unit.v:29-38`):

- O dado é escolhido por `wb_sel`: resultado de Execute, dado da memória, `pc + 4` ou imediato superior.
- `write_enable = valid & reg_write & ~exceção & (rd ≠ 0)`.
- c25 (T2): L0 `add x15` tem `wb_sel` 0 e grava 0xEE; L1 `lw x16` tem `wb_sel` 1 e grava 0x77.
  Os dois são escritos na borda do c26.
- c13 (T2): `addi x0, x0, 5` e `lui x0, 0x12345` (dado 0x12345000) não escrevem.

**Aposentadoria** (`central_processing_unit.v:293-294, 324`):

- `retire_valid = mem_valid` e `retire_pc = mem_pc`.
- `perf_retired += popcount4(retire_valid)`.

Evidência no T1:

| Medida | Valor |
| --- | --- |
| Aposentadas | **17** |
| Escritas | **12** |
| Ciclos | 19 |

| Ciclo | 3 | 4 | 5 | 6 | 9 | 10 | 13 | 14 | 15 | 18 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Aposentadas | 4 | 1 | 1 | 2 | 3 | 1 | 1 | 2 | 1 | 1 |
| Escritas | 4 | 1 | 1 | 1 | 3 | 0 | 1 | 1 | 0 | 0 |

- Os PCs aposentados seguem o cronograma de `tests/central_processing_unit_tb.v`.
- `perf_retired(18)` = 16, porque o contador soma na borda. A 17.ª aposentadoria é a do c18.
- O T2 tem 52 aposentadas e 34 escritas.

**Anuladas:** são 9, todas com `ex_valid & kill_mask` no ciclo anterior: c6 L2–L3, c10 L1–L3, c15 L1 e
c18 L1–L3. Nenhuma chega válida a Memory/Writeback, então não há nada para desfazer.

Por exemplo, c6 L2 (PC 0x20, `addi x8, x0, 99`) tem `wb.data` = 99, mas `write_enable` = 0.

## 6. Componentes

| Componente | Arquivo | Uso |
| --- | --- | --- |
| `RamBlock` | `videos/src/rainv/components/memwb.py` | palavras da RAM (só as não nulas do traço), escrita na borda, marcação |
| `MemWBView` | idem | moldura do estágio: 4 lanes, colunas, portas da RAM, banco |
| `BypassChain` | idem | estágios da porta de leitura: RAM → store da L0 → lido pela L1 |
| `WritebackMux` | idem | escolha por `wb_sel` |
| `RetireTimeline` | idem | ●/○/✕ por lane e ciclo, contagem por ciclo |
| reaproveitados | `RegisterFile`, `MaskColumn`, `VerilogPanel` | banco, `write_enable`, trechos do RTL |

O modelo de dados é `videos/src/rainv/utils/memwb.py` (`MemWBTrace`). No carregamento, ele confere em
cada ciclo:

- a LSU, `address_valid`, `safe_prefix`, os pedidos e stores;
- a cadeia de bypass e os hits;
- `read_word` e `load_result`;
- o mux de writeback e `write_enable`;
- retire = `mem_valid`/`mem_pc`;
- RAM(c+1) = RAM(c) + stores aplicados L0→L3;
- o acúmulo de `perf_retired`.

## 7. Dados e instrumentação

| Arquivo | Programa | Ciclos | SHA-256 |
| --- | --- | --- | --- |
| `videos/data/t1_memory_writeback.json` | T1 (`--check-tb`) | 0–18 | `387977e9e39532c75bb057f9ad4bdd97f722cdc9effba32c819573d7be9dcc57` |
| `videos/data/t2_memory_writeback.json` | T2 `hazards` (`--check-program`) | 0–39 | `40815d211a1f727b026a66f4d855ce3d341c63d94121229e3237bfdb0e3f4f28` |

**Mudanças nas ferramentas:**

- `videos/tools/trace_tb.v` e `videos/tools/extract_trace.py` ganharam a opção `--memory`, com os grupos
  `x_memwb`, `x_bypass` e `x_ram`.
- A instrumentação só faz leitura hierárquica e não força sinais.

**O que foi preservado:**

- O RTL é o commit `2d61cd6`, com `rtl_dirty: false`.
- Os grupos comuns são **idênticos** aos de `t1_forwarding.json` e `t2_forwarding.json` (teste).
- Os traços anteriores continuam iguais a uma simulação nova: `test_12` do EP03, EP04 e EP05 passam.

## 8. Testes

| Verificação | Resultado |
| --- | --- |
| `videos/.venv/bin/python -m pytest` (em `videos/`) | **399 passed, 2 failed** (veja abaixo) |
| `test_ep06.py` | **40 passed**, 0 skipped |
| Os 12 testes pedidos | `test_01_load_identification`, `test_02_store_identification`, `test_03_addresses_come_from_execute`, `test_04_read_and_write_data`, `test_05_sw_lw_0x110_same_cycle`, `test_06_priority_between_simultaneous_operations` (simulação própria de `memory_4wide.v`), `test_07_register_writes`, `test_08_invalidated_instructions_never_write`, `test_09_x0_never_written`, `test_10_in_order_retirement`, `test_11_retired_count`, `test_12_json_equals_fresh_simulation` (T1 e T2) |
| Demais testes do EP06 | legendas e rótulos literais do roteiro; limites de leitura; legendas = traço; voz, trilha e mixagem iguais ao EP05; narração sem nomes de sinais; nenhuma afirmação falsa na tela; RTL sem reset de RAM e sem arbitragem; uma cena por método; durações; sem literais técnicos; geometria na área segura; painéis com as linhas certas; 9 adulterações do JSON recusadas, mais RAM escrita antes da borda; `check_program`; grupos comuns; nota do banco de testes; manifesto |
| Testes atualizados | `test_production.py`, `test_audio.py`, `test_ep03.py`, `test_ep04.py`, `test_ep05.py`: o exemplo de "não implementado / sem áudio" passou de 06 para 07; os renderizáveis passaram a ser 01–06 |
| `sh scripts/test_cpu.sh` | **10 testes da CPU passaram** (RTL intocado) |
| `render-all` | **não executado** (rerenderizaria EP01–05). Pelo manifesto, os renderizáveis são 01–06 e o 07 não |
| WAVs | md5 de todos os WAVs de voz anteriores iguais antes e depois da suíte; nenhum foi regerado |
| Escopo | `git status -- src tests scripts` vazio; nenhum commit |

**As 2 falhas são anteriores ao EP06:**

- `test_audio.py::test_ep02_takes_are_current_fit_and_clean`
- `test_providers.py::test_piper_fingerprints_unchanged_for_approved_takes`

As duas exigem os WAVs do EP02/EP03, que faltam no disco (§11). Os testes não foram alterados para
esconder essa falta.

## 9. MP4

| Item | Valor |
| --- | --- |
| Arquivo | `videos/renders/final/rainv_ep06_final.mp4` (não versionado; regenerável com `produce.py render 06`) |
| SHA-256 | `7352396f5f6e2dbd812ebd88f00106b7d8ddc3b2e6cfdcd32d12cb4781d32f8b` (8,6 MB) |
| Vídeo | 1920×1080 · 30/1 fps · **90,000 s** · **2700 quadros** · H.264 High yuv420p |
| Áudio | AAC LC 48 kHz estéreo, 90,000 s |
| Validação | `produce.py validate 06`: durações OK, decodificação OK |
| Folha de contato, sincronia e narração | `rainv_ep06_final_contact.png`, `_sync.png`, `_narration.png` e `_report.md`/`.json` em `videos/renders/final/` |
| Outros episódios | MP4 finais do EP01–05 intocados: `1cf12de0…03ce`, `7130a12e…d938`, `7f73e873…9358`, `0943910c…08a9fb`, `e1f4a6ff…8f44a` |

## 10. Narração, pronúncia e mixagem

| Item | Valor |
| --- | --- |
| Voz | **voz R**: Piper 1.9.0, `pt_BR-cadu-medium`, `length_scale` 1,08. É o mesmo cabeçalho do EP05 (teste). Nenhuma fala foi acelerada |
| Falas | 23 falas ([narração](videos/episodes/06-memory-writeback-narration.md)); todas cabem na janela. 06d termina até 72,95 s |
| Trilha | "RAIN-V — Estudo" (original, `music.py`), com `[music]` e `[mix]` iguais aos do EP05 |
| Mixagem | −16,2 LUFS · LRA 4,2 LU · pico verdadeiro −2,0 dBTP · fala 18,3 dB acima da trilha (−37,2 LUFS sob a fala) · limitador ≤ 1,3 dB |
| "Nos respiros" | **nan LUFS**. As pausas entre falas são curtas demais para a medida integrada; ⚠ conferir na escuta |
| Transcrição (faster-whisper `small`, local) | `videos/renders/pronuncia/ep06/asr_takes.json` |
| Pronúncia | `videos/renders/pronuncia/ep06/relatorio.md`. A única suspeita é RAIN-V ("Rêin Fáiv", `candidata` na série) |

**Resíduos da transcrição:**

- 01a "RAIN-V" → "em 5" (a marca);
- 04a "lanes" → "lentes", 04c "Lane" → "Lani" e 05c "lane" → "lei" (a mesma leitura dos EP01–05);
- 07b "Anuladas" → "Anoladas";
- 02a "é o endereço" → "é um endereço".

As demais diferenças são algarismos ("X5", "17") e pontuação.

**Reescritas por causa da transcrição:**

- "execução ou memória": a transcrição perdia o "ou", e a fala ganhou vírgula.
- "nada a desfazer": era ouvido como "nada de fazer" e virou "nada para desfazer".

**O agente não ouve áudio.** A transcrição automática só aponta suspeitas; nenhuma pronúncia está aprovada.

## 11. WAVs das falas do EP01–03 (pendência anterior, Parte XI)

**O que falta.** Os WAVs de voz do **EP02 (18)** e do **EP03 (18)** não estão no disco. Os do EP01 (22),
EP04 (22) e EP05 (25) estão e batem byte a byte com os respectivos `takes.json`.

**Por que faltam:**

- `.gitignore` tem `*.wav` colado no fim da linha 22, depois de `/videos/build/`.
- Isso contradiz a linha 11 ("SÃO versionadas").
- O commit `3d22649` ("[feat;del] episode 04 done; some output files deleted") removeu todos os WAVs de voz
  do git. No HEAD só restam os `takes.json`.

**O EP01** foi regerado depois do commit `4865149`. Os blobs históricos do EP01 diferem do `takes.json` atual,
mas os arquivos locais batem com o registro atual. Não há o que restaurar.

**Fonte segura para EP02/EP03:**

- O commit `4865149` (pai de `3d22649`) tem os 18 + 18 WAVs.
- Os SHA-256 de todos eles são **idênticos** aos registrados nos `takes.json` atuais, que são os registros de
  aprovação citados por [AUDIT_G4_EP02.md](AUDIT_G4_EP02.md) e [AUDIT_G4_EP03.md](AUDIT_G4_EP03.md).

**Proposta (NÃO aplicada; requer aprovação):** extrair cada arquivo com
`git show 4865149:videos/audio/ep0N/voice/NNx.wav > videos/audio/ep0N/voice/NNx.wav`.
Isso não mexe no índice nem no HEAD. Depois, conferir o SHA-256 contra o `takes.json`.

**Testes que dependem disso:**

- `test_audio.py::test_ep02_takes_are_current_fit_and_clean`
- `test_providers.py::test_piper_fingerprints_unchanged_for_approved_takes`

Os MP4 do EP01–05 não foram tocados.

## 12. Pendências humanas

| # | Pendência | Bloqueia |
| --- | --- | --- |
| H-1 | Revisão visual completa do MP4: legibilidade da cadeia de bypass, das portas e do mux; ritmo das 8 cenas; contraste ●/○/✕ | **G4** |
| H-2 | Escuta das 23 falas, em especial "Rain Five" (01a), "lanes"/"lane" (04a, 04c, 05c) e "Anuladas" (07b) | **G4** |
| H-3 | Escuta da trilha e da mixagem (medida "nos respiros" = nan) | **G4** |
| H-4 | Confirmar as decisões do G3: saída da cena de bytes (P-1) e "4 acessos" só como estrutura, com máximo observado 2 (P-2) | G4 |
| H-5 | Aceite dos conflitos C-01…C-10 como resolvidos no vídeo | G4 |
| H-6 | Licença da trilha (o repositório não tem LICENSE) | publicação |
| H-7 | Commit das alterações pelo responsável (o render registra o commit `98a13fe` com alterações locais) | proveniência |
| H-8 | Aprovar ou recusar a restauração dos 36 WAVs do EP02/EP03 a partir de `4865149` (§11) e decidir sobre a linha `*.wav` do `.gitignore` | EP02–03 |

### Estado

**G4 — PENDENTE DE REVISÃO HUMANA.**

O G4 só pode ser aprovado por revisão humana. Ao aprovar, o revisor:

1. muda `g4 = "aprovado"` em `videos/episodes.toml`;
2. atualiza o status do roteiro;
3. atualiza esta seção.

G4 — PENDENTE DE REVISÃO HUMANA.
