# G4 — Revisão do vídeo renderizado: EP05

> Portão G4 do fluxo de [agents/README.md](agents/README.md) ("vídeo = roteiro = RTL?", checklist de
> [technical-validation.md §5](videos/technical-validation.md#5-checklist-por-vídeo-renderizado)).
> Este documento registra a implementação, as verificações automáticas e as evidências.
> **A revisão visual e a escuta são humanas e ainda não foram feitas.** O agente que produziu o vídeo
> não ouve áudio. Nada aqui aprova voz, pronúncia ou trilha.
>
> **Estado: G4 — PENDENTE DE REVISÃO HUMANA** (§11).

## 1. Resultado do G3

O G3 foi aprovado documentalmente antes da implementação: [AUDIT_G3_EP05.md](AUDIT_G3_EP05.md), com
[05-hazards-forwarding-visual.md](videos/episodes/05-hazards-forwarding-visual.md). A revisão registrou 12
conflitos (C-01…C-12) e 16 decisões cena a cena (V-01…V-16). As principais:

- a cena 4 deixou de ser ilustrativa: prioridade com o caso real do T2, ciclo 5;
- a cena de load-use foi dividida em stall (cena 5) e "o 7 contra o 0x55" (cena 6, ciclo 6);
- a cena `raw_chain` ("131 instruções em 132 ciclos") saiu; entrou a cena 7, com o prefixo emitível do ciclo 9;
- o resumo diz "produtor de **ALU** no mesmo grupo";
- os painéis Verilog citam `central_processing_unit.v:162-163` e `forwarding_unit.v:37-38`.

Durante a implementação, a especificação ganhou a geometria final (cabeçalhos alinhados à esquerda, cadeado
colado ao token, células da grade de 0,74 u) e o evento do anel da cena 2 em 7,8 s. Nenhuma decisão do G3 foi
revertida.

| Item | Valor |
| --- | --- |
| Episódio | EP05 — Hazards e Forwarding |
| Roteiro | [episodes/05-hazards-forwarding.md](videos/episodes/05-hazards-forwarding.md) |
| Especificação visual | [episodes/05-hazards-forwarding-visual.md](videos/episodes/05-hazards-forwarding-visual.md) |
| Narração | [episodes/05-hazards-forwarding-narration.md](videos/episodes/05-hazards-forwarding-narration.md) · fonte `videos/audio/ep05/audio.toml` |
| Implementação | `videos/src/rainv/scenes/ep05_hazards_forwarding.py`, classe `Ep05HazardsForwarding`; componentes em `videos/src/rainv/components/forwarding.py`; dados em `videos/src/rainv/utils/forwarding.py` |
| Manifesto | `videos/episodes.toml`, `[episodes.05]`: `status = "implementado"`, `g3 = "aprovado"`, `g4 = "pendente"`, dados `t1_forwarding.json` e `t2_forwarding.json`, áudio `ep05/audio.toml` |
| RTL | `src/` sem alteração; os traços vêm de simulação do RTL atual (`rtl_dirty: false`, `2d61cd6`) |
| Repositório | `3d22649` + alterações locais não commitadas (a tarefa proíbe commits) |

## 2. Cenas

9 cenas nos tempos exatos do roteiro. O relatório de tempos dá 9/9 "ok", sem evento atrasado.

| Cena | Tempo | Conteúdo | Traço / ciclos |
| --- | --- | --- | --- |
| 1 Abertura | 0–4 s | logotipo e subtítulo; o mini-mapa (Decode/Issue e Execute acesos) entra em 3,7 s, com a saída do logotipo | — |
| 2 O valor ainda não chegou | 4–14 s | grade `add x5, x1, x2` / `add x6, x5, x3` × ciclos 2–4; "espera · mesmo grupo" no ciclo 2; estrela "x5 no banco" no fim do ciclo 4; anel "precisa de x5" no ciclo 3 e a lacuna até a estrela | T1, 2–4 |
| 3 Forwarding de dois lugares | 14–28 s | caminho de dados (janela, Execute, Mem/WB, banco, fontes numeradas); muxes rs1 · x5 e rs2 · x3 com banco 0; x5 = 3 da fonte 3 (Execute L0) e x3 = 3 da fonte 5 (Mem/WB L2), "mesmo ciclo"; banco riscado; `forwarding_unit.v:35-37` | T1, 3 |
| 4 Oito fontes, a mais jovem vence | 28–40 s | varredura 0 → 7, "0 = escrita mais jovem → 7 = mais antiga"; troca para "programa hazards (T2)", relógio 3 → 5; fontes 3 (`lw x5`, 0x100) e 4 (`addi x5, x0, 7`, 7); a 4 fica "superada" (✕, 7 riscado); `central_processing_unit.v:158-160`; "q < p: q é mais jovem que p" | T2, 5 |
| 5 Load-use: esperar 1 ciclo | 40–54 s | "endereço" / "dado: ?" no `lw`; muxes sem entrada encaminhada; cadeado ao lado de `add x6`, `issue_valid` 0000, "stall"; `central_processing_unit.v:162-163`; tique 5 → 6: `lw` → Mem/WB (0x55), bolha em Execute, x5 ← 7 no banco, "mesma janela" | T2, 5 → 6 |
| 6 O 7 fica para trás | 54–68 s | banco = 7 nas entradas dos muxes, "valor antigo"; setas da fonte 7 (0x55) até os dois muxes, 7 riscado; cadeado sai, `issue_valid` 0001; `forwarding_unit.v:37-38`; tique 6 → 7: `add x6` em Execute com 0xAA, x5 ← 0x55 no banco | T2, 6 → 7 |
| 7 Só quem depende espera | 68–77 s | relógio 7 → 9; `nop`, `nop` emitidos (0011), `add x9, x8, x8` travada pelo `lw x8` (fonte 2, Execute L1), `sw x9` "espera (em ordem)"; fonte 6 (`addi x8`) superada | T2, 9 |
| 8 Resumo | 77–85 s | tabela Situação / Solução / Custo (3 linhas) | — |
| 9 Encerramento | 85–90 s | "Forwarding sempre que possível · stall só quando o dado não existe" e "Próximo: Memory e Writeback" | — |

### O caso central: 7 antigo × 0x55 novo (T2)

| Ciclo | Banco x5 | Fontes com rd = x5 | Operandos de `add x6, x5, x5` | Emissão |
| --- | --- | --- | --- | --- |
| 5 | 0 | 3: `lw x5` em Execute (sem dado) · 4: `addi x5, x0, 7` em Mem/WB L3 (**superada**) | pendentes, sem hit | `issue_valid` 0000, stall |
| 6 | **7** (escrito na borda do fim do ciclo 5) | 7: `lw x5` em Mem/WB L0, dado **0x55** | rs1 = rs2 = **0x55** (fonte 7); o 7 do banco não é usado | `issue_valid` 0001 |
| 7 | **0x55** (só agora) | — | `add x6` em Execute: 0x55 + 0x55 = **0xAA** | — |

Sem a regra da escrita superada, o `add` receberia 7 no ciclo 5. Esse cenário não aparece no vídeo.

## 3. Dados

| Traço | Comando | Uso |
| --- | --- | --- |
| `videos/data/t1_forwarding.json` (T1, 19 ciclos) | `extract_trace.py --program t1_canonical --cycles 19 --check-tb --frontend --decode --execute --forward` | cenas 2–3. Grupos comuns idênticos a `t1_execute.json` (teste) |
| `videos/data/t2_forwarding.json` (programa `hazards`, 40 ciclos) | `extract_trace.py --program t2_hazards --hex inputs/cpu/hazards.hex --cycles 40 --check-program --frontend --decode --execute --forward` | cenas 4–7. Traço separado e identificado na tela: o load-use não existe no T1 |

- **Instrumentação**: linha `F` nova em `videos/tools/trace_tb.v` (`+forward`), só leitura hierárquica (fontes,
  superação, pendências, hits, banco lido, saída do mux, 32 registradores, 8 palavras da RAM em 0x100). O RTL
  não muda.
- **`--check-program`**: a sequência de PCs aposentados é igual a `hazards.trace.hex`; depois dela só o halt
  aposenta; o banco final e a RAM batem com `hazards.state.hex`.
- **Conferências no carregamento** (`ForwardingTrace._check_forward`, todo ciclo dos dois traços): fontes
  recalculadas dos registradores de estágio; nenhuma fonte para x0; `forward_source = pending & has_data`;
  x0 = 0; banco lido = banco traçado; pendências; mux de prioridade (fonte e valor); `resolved`; banco do ciclo
  seguinte = banco + escritas de Mem/WB; ID/EX do ciclo seguinte = saída do mux.
- **JSON adulterado é recusado**: trocar o operando para 7, tirar a superação, pôr 0x55 no banco no ciclo 6 ou
  escrever x5 antes da borda faz o carregamento falhar (teste). Os JSONs são regenerados da simulação, não
  editados à mão.
- Nenhum ciclo foi inventado: as trocas de ciclo são tiques observados ou saltos M8 visíveis no relógio.

## 4. Componentes

| Componente | Função |
| --- | --- |
| `HazardGrid` | instrução × ciclo da cena 2 |
| `ForwardingDatapath` | janela, Execute, Mem/WB e números das fontes (0–7); tokens, resultados em voo; acender/apagar fontes |
| `OperandMux` | um mux por operando: entrada do banco e entrada encaminhada; escolha, banco rejeitado (riscado), pulso |
| `forward_path` | seta ortogonal da fonte até o mux |
| `strike`, `fmt` | risco horizontal de valor descartado; formato dos valores |
| reutilizados | `MaskColumn`, `InstrToken`, `RegisterFile`, `VerilogPanel`, `ClockIndicator`, `CaptionBand`, `PipelineMiniMap`, `lock_icon`, `cross_icon` (sem mudança de comportamento) |

## 5. Evidências

| Evidência | Caminho |
| --- | --- |
| Vídeo final | `videos/renders/final/rainv_ep05_final.mp4` |
| Folha de contato (46 quadros nos instantes da especificação) | `videos/renders/final/rainv_ep05_final_contact.png` |
| Sincronização narração × trilha × cenas | `videos/renders/final/rainv_ep05_final_sync.png` |
| Um quadro por fala | `videos/renders/final/rainv_ep05_final_narration.png` |
| Relatório de produção | `videos/renders/final/rainv_ep05_final_report.md` / `.json` |
| Prévia | `videos/renders/previews/rainv_ep05_preview.mp4` |
| Pronúncia | `videos/renders/pronuncia/ep05/relatorio.md`, `demonstracao.wav`, `falas_asr.json` |

O agente inspecionou os quadros da folha de contato e quadros extraídos das prévias:

- nenhum objeto sobra de uma cena para outra;
- os textos não se sobrepõem e nada é cortado na borda;
- as legendas ocupam no máximo 2 linhas;
- o banco só muda nos tiques (x5: 0 → 7 em 48,8 s; 7 → 0x55 em 63,4 s);
- o relógio é coerente: 3 (T1), troca de programa e 5, tiques 6 e 7, salto para 9.

Problemas encontrados nas prévias e corrigidos antes do render final:

| # | Problema | Correção |
| --- | --- | --- |
| R-1 | O anel da cena 2 em 7,6 s atrasava o evento seguinte | anel em 7,8 s |
| R-2 | A bolha da cena 5 ficava sobre o `add x6` no ciclo 7 | a bolha é guardada antes do tique e sai no tique 6 → 7 |
| R-3 | O valor riscado parecia "↗" (risco diagonal) | risco horizontal (`strike`) |
| R-4 | "dado: ?" caía dentro da célula vazia da L1 de Execute | lanes vazias não desenham célula de resultado |
| R-5 | Um ✕ extra no token bloqueado e o cadeado solto depois do tique | ✕ retirado; cadeado colado ao token e mantido até a emissão |
| R-6 | O cabeçalho `issue_valid` encostava em "Decode/Issue"; células da grade apertadas | cabeçalhos alinhados à esquerda; células de 0,74 u |

A avaliação de legibilidade e estética é humana (§11).

## 6. Testes

| Verificação | Resultado |
| --- | --- |
| `videos/.venv/bin/python -m pytest` (em `videos/`) | **359 passed, 2 failed**. As 2 falhas são anteriores a esta fase e não vêm do EP05: `test_ep02_takes_are_current_fit_and_clean` e `test_piper_fingerprints_unchanged_for_approved_takes` exigem os WAVs do EP02/EP03, que foram apagados do disco (⚠ ver §11 H-8). Nenhum WAV foi regerado pela suíte (md5 antes = depois) |
| `test_ep05.py` | **32 passed**, 0 skipped |
| Os 12 testes pedidos | `test_01_raw_identification`, `test_02_producer_selection`, `test_03_youngest_writer_priority`, `test_04_value_7_discarded`, `test_05_0x55_forwarded`, `test_06_cycle_6_and_bank_only_at_the_edge`, `test_07_consumer_result`, `test_08_no_forwarding_from_invalid_instructions`, `test_09_x0_never_forwarded`, `test_10_load_use_stall_one_cycle`, `test_11_in_order_issue`, `test_12_json_equals_fresh_simulation` (T1 e T2, simulação nova no Icarus) |
| Demais testes do EP05 | legendas literais, rótulos e tabela do roteiro, limites de leitura, legendas = traço, voz/trilha/mixagem iguais ao EP04, narração sem sinais/hex/"load"/"stall", nada de "CPU para" ou "7 + 7", uma cena por método, durações, sem literais técnicos, geometria e componentes na área segura, painéis com as linhas certas, 4 adulterações recusadas, `check_program`, grupos comuns = `t1_execute.json`, manifesto |
| Testes atualizados | `test_production.py`, `test_audio.py`, `test_ep03.py`, `test_ep04.py`: "não implementado / sem áudio" passou de 05 para 06; renderizáveis = 01–05 |
| `sh scripts/test_cpu.sh` | **10 testes da CPU passaram** (RTL intocado) |
| `render-all` | **não executado** (rerenderizaria EP01–04). Elegibilidade conferida com `produce.py list`: 01–05 renderizáveis; 06–07 "não" |
| Escopo | `git status -- src tests scripts` vazio; nenhum commit |

## 7. MP4

| Item | Valor |
| --- | --- |
| Arquivo | `videos/renders/final/rainv_ep05_final.mp4` (não versionado; regenerável com `produce.py render 05`) |
| SHA-256 | `e1f4a6fffb252619ba50eca4288e20a2104f9155c3804e1834d76e5f5ea8f44a` (8,0 MB) |
| Vídeo | 1920×1080 · 30/1 fps · **90,000 s** · **2700 quadros** (contados com `ffprobe -count_frames`) · H.264 yuv420p |
| Áudio | AAC 48 kHz estéreo, 90,000 s |
| Decodificação | completa, sem erros (`produce.py validate 05`) |
| Outros episódios | MP4 finais do EP01–04 intocados: `1cf12de0…03ce`, `7130a12e…d938`, `7f73e873…9358`, `0943910c…08a9fb` |

## 8. Pronúncia

`produce.py pronunciation 05 --asr-python …` gera `videos/renders/pronuncia/ep05/relatorio.md` e
`demonstracao.wav`. A transcrição das 25 falas finais está em `videos/renders/pronuncia/ep05/falas_asr.json`
(faster-whisper `small`, local, sem prompt inicial).

| Verificação | Resultado |
| --- | --- |
| Marca | RAIN-V → "Rêin Fáiv" (léxico da série), fonemas `xˈeĩn fˈaiv`; transcrita "Reinfive". Status `candidata` |
| forwarding (novo) | sem léxico, o Piper lê fˌoɾwaɾdʒˈĩŋɡ (tônica no fim). 5 grafias testadas: "fórwerdin" → "Fórdim"/"Ford"; "fóruardin" → "foradinho"; "fórwardin" → "fora de"; "fóruôrdin" → "foro ordem"; **"fór uórdin"** (fˈɔɾ wˈɔɾdʒĩŋ) → "forwarding" (03a) e "forward" (06b). Escolhida a última, `candidata` em `[lexicon.forwarding]` do episódio |
| Termos não falados | `forward_source`, `issue_valid`, `pending_rs*`, máscaras, hexadecimais, "load" e "stall" (teste). A narração diz "a leitura", "fica travada", "espera" |
| Transcrição | resíduos: 01a "Reinfive" (a marca); 06b "forward"; 04d "lane" → "linha" (mesma leitura do EP01–04); 05c "espelem"; 06c "set"; 06d "cico"; 09a "O atalho é sempre". Os demais só diferem em algarismos ("X5", "7") e pontuação |
| Reescritas por causa da transcrição | 04b "Outro programa." → "Novo programa." (ouvido "Vota o programa"); 04a "por idade" → "por ordem de idade" ("puridade"); 09a "Atalho…" → "O atalho…, a espera…" ("A tare") |
| Pausas, frases | nenhuma fala passa de 3,8 s; nenhuma pergunta; pausas ≥ 0,35 s entre falas |

**O agente não ouve áudio.** A transcrição automática só aponta suspeitas; nenhuma pronúncia está aprovada.

## 9. Mixagem

| Item | Valor |
| --- | --- |
| Voz | **voz R**: Piper 1.9.0, `pt_BR-cadu-medium`, `length_scale` 1,08 · `noise_scale` 0,5 · `noise_w` 0,333 · `sentence_silence` 0,22 (iguais ao EP04, teste). Nenhuma fala com `pace` próprio; nenhum outro motor (nem Kokoro A/B) |
| Falas | 25 falas, 57,0 s de fala. Todas as cenas têm narração e todas as falas cabem na janela. Para caber sem acelerar a voz, 01a, 02a, 03c, 04a–04c, 07a, 07b, 08a e 08c foram simplificadas; 05a, 02a e 06d começam alguns centésimos mais cedo (ainda depois do evento) |
| Trilha | "RAIN-V — Estudo" (original, `music.py`), `[music]` e `[mix]` idênticos aos do EP04 (teste) |
| Mixagem | −16,1 LUFS · LRA 7,0 LU · pico verdadeiro −2,0 dBTP · fala 18,2 dB acima da trilha (−37,1 LUFS sob a fala, −29,5 nos respiros) · limitador ≤ 0,8 dB |
| Sincronia | as falas entram nos instantes de `audio.toml` (gráfico `_sync.png`); ⚠ a correlação fala a fala com a faixa do MP4 não foi medida nesta fase |
| Licença da trilha | **⚠ pendente** (a mesma do EP01–04): o repositório não tem LICENSE |

## 10. Desvios da especificação

| # | Desvio | Motivo | Onde |
| --- | --- | --- | --- |
| D-1 | Na cena 5, as entradas encaminhadas dos muxes ficam apagadas, sem seta cortada da fonte 4 | a fonte 4 está superada e não chega ao mux; desenhar a seta sugeriria que ela concorre | roteiro cena 5, G3 C-02 |
| D-2 | O rótulo "dado: ?" fica sob o resultado do `lw`, na altura da L1 vazia | é o único espaço livre na moldura de Execute | visual §0.3 |
| D-3 | "programa hazards (T2)" é o único aviso da troca de programa na tela; a narração diz "Novo programa." | o selo fica em R-TOP durante as cenas 4–7 | cena 4 |

## 11. Pendências humanas

| # | Pendência | Bloqueia |
| --- | --- | --- |
| H-1 | Revisão visual completa do MP4 final: legibilidade das fontes numeradas, das setas e dos muxes; ritmo e composição das 9 cenas | **G4** |
| H-2 | Escuta das 25 falas, em especial "Rain Five" (01a), "forwarding" (03a, 06b, grafia nova `candidata`), "lane" (04d) | **G4** |
| H-3 | Escuta da trilha e da mixagem | **G4** |
| H-4 | Confirmar as decisões do G3: troca das cenas (P-1), segundo programa (P-2), "produtor de ALU" no resumo (P-3) | G4 |
| H-5 | Aceite dos desvios D-1…D-3 | G4 |
| H-6 | Licença da trilha | publicação |
| H-7 | Commit das alterações pelo responsável (proveniência do render) | proveniência |
| H-8 | Os WAVs das falas do EP01–03 foram apagados do disco (o EP01 foi regerado do cache TTS numa fase anterior); decidir se restaura os takes aprovados do HEAD | EP01–03 |

### Estado

**G4 — PENDENTE DE REVISÃO HUMANA.**

O G4 só pode ser aprovado por revisão humana. Ao aprovar, o revisor:

1. muda `g4 = "aprovado"` em `videos/episodes.toml`;
2. atualiza o status do roteiro;
3. atualiza esta seção.

G4 — PENDENTE DE REVISÃO HUMANA
