# Traços de simulação (`videos/data/`)

Traços ciclo a ciclo **extraídos da simulação do RTL**, que os episódios
consomem. Nada aqui é escrito à mão.

| Arquivo | Programa | Ciclos | RTL | Conferido contra |
| --- | --- | --- | --- | --- |
| `t1_canonical.json` | T1, ROM de `tests/central_processing_unit_tb.v:43-56` (gravada em `program`) | 0–18 | `2d61cd6` | cronograma `at(...)` do testbench (ciclos 0–18, `--check-tb`); tabela de [reference-traces.md §1.1](../../docs/videos/reference-traces.md#11-tabela-ciclo-a-ciclo) (`tests/test_data.py`); desmontagem da ROM = tabela do programa (`tests/test_traces.py`) |
| `t4_benchmark.json` | T4: programas `independent` e `raw_chain` de `tests/cpu_program_tb.v` (`+program=<nome>`) | totais | `2d61cd6` | linha `PASS` do próprio testbench (exigida pelo extrator); `ipc` = `retired / cycles` (`tests/test_data.py`); valores de [reference-traces.md](../../docs/videos/reference-traces.md) |

## Regras

1. **Só dados gerados** por `tools/extract_trace.py` (que roda
   `tools/trace_tb.v` com o Icarus Verilog sobre `src/*.v`). Não edite os
   JSON à mão, não complete lacunas, não "arredonde" valores.
2. Cada arquivo registra em `source` o programa, o commit do RTL
   (`git log -1 -- src`), se `src/` tinha alterações (`rtl_dirty`), o
   simulador e a convenção de amostragem. Traço com `rtl_dirty: true`
   não pode ser versionado.
3. Ao mudar o RTL: regenerar, rodar os testes (`pytest`) e conferir as
   tabelas de `docs/videos/reference-traces.md`. Se divergirem, o
   documento e os roteiros precisam de revisão técnica (G2) antes do
   vídeo.
4. Novo programa: adicionar uma linha à tabela acima e um teste que o
   confira com uma fonte independente (testbench ou estado final
   esperado).

Regenerar (da raiz do repositório):

```sh
videos/.venv/bin/python videos/tools/extract_trace.py --program t1_canonical \
    --cycles 19 --check-tb --out videos/data/t1_canonical.json
videos/.venv/bin/python videos/tools/extract_benchmark.py --out videos/data/t4_benchmark.json
```

`t4_benchmark.json` usa o formato `rainv-benchmark` v1: `source` (mesma
proveniência) e `programs.<nome>.<configuração>` com os campos da linha
`RESULT` do testbench (`cycles`, `retired`, `ipc` como texto, `branches`,
`mispredicts`, …); `predicao` = configuração padrão
(`BRANCH_PREDICTION=1`), `sem_predicao` = `BRANCH_PREDICTION=0`.

## Formato `rainv-trace`, versão 1

```jsonc
{
  "format": "rainv-trace",
  "format_version": 1,
  "source": {                 // obrigatório: proveniência
    "program": "t1_canonical",
    "program_source": "...",  // caminho do .hex ou do testbench de origem
    "rtl_commit": "2d61cd6",
    "rtl_dirty": false,
    "simulator": "Icarus Verilog version 12.0 ...",
    "generator": "videos/tools/extract_trace.py + videos/tools/trace_tb.v",
    "sampling": "borda de descida; ciclo 0 = primeiro ciclo após o reset"
  },
  "program": [                // opcional: palavras da ROM (rom[0..63] do fetch)
    {"pc": 0, "word": 1048723}, ...
  ],
  "cycles": [                 // contíguos e crescentes
    {"cycle": 0, "fetch": {...}, "queue": {...}, ...}
  ]
}
```

### Convenções

| Item | Regra |
| --- | --- |
| Ciclo | inteiro ≥ 0; ciclo 0 = primeiro ciclo após o reset; valores amostrados na borda de **descida** (meio do ciclo), como `tests/central_processing_unit_tb.v` |
| Lanes | todo array de 4 itens é indexado pela lane: `[L0, L1, L2, L3]`, L0 = mais antiga. **Atenção:** nos documentos as máscaras são escritas com a lane 3 à esquerda (`1110` = L1–L3). Use `rainv.trace.mask_str()` para exibir |
| PC / endereço | inteiro sem sinal, em **bytes** (`16` = `0x10`) |
| Dados / resultados | inteiro sem sinal de 32 bits (complemento de 2 não é desfeito) |
| Registrador | número 0–31 (`5` = `x5`) |
| Campo **ausente** | o sinal não foi extraído neste traço (consultar → `MISSING`) |
| `null` | o sinal foi extraído, mas era X/Z na simulação |
| `0` / `false` | valor zero real |
| Valor de lane inválida | mantido como no RTL (ex.: `ex.pc` de uma lane com `ex.valid = false` é o conteúdo antigo do registrador). Sempre consultar o `valid` correspondente; não reinterpretar |

### Grupos e campos

Todos os grupos são opcionais por ciclo; campos desconhecidos são erro de
validação. Extensões de um episódio usam grupos com prefixo `x_`.

| Grupo.campo | Tipo | Sinal RTL (`dut.`…) | Requisito do G3 |
| --- | --- | --- | --- |
| `fetch.pc` | u32 | `fetch_pc` | PC |
| `fetch.enable` | bool | `fe.fetch_enable` (o grupo entra na fila) | instruções por estágio |
| `fetch.predicted_taken` | lanes bool | `fe.fetch_predicted_taken` | branches |
| `queue.occupancy` | 0–8 | `fe.queue.occupancy` | ocupação da fila |
| `window.valid`, `window.pc` | lanes | `decoded_valid`, `decoded_pcs` (4 entradas mais antigas da fila) | instruções por estágio |
| `issue.raw_group` | lanes bool | `raw_group` | dependências |
| `issue.valid` | lanes bool | `issue_valid` | emissão |
| `issue.stall` | bool | `stall` | stalls |
| `forward.source` | 0–255 | `forward_source` (8 bits crus; significado em [hazards-forwarding.md](../../docs/architecture/hazards-forwarding.md)) | forwarding |
| `ex.valid`, `ex.pc`, `ex.result`, `ex.taken` | lanes | `ex_valid`, `ex_pc`, `ex_result`, `ex_lane_taken` | instruções por estágio, branches |
| `branch.mispredict`, `branch.target` | bool, u32 | `mispredict`, `mispredict_target` | branches, flushes |
| `branch.kill_mask` | lanes bool | `kill_mask` | flushes |
| `mem.valid`, `mem.pc` | lanes | `mem_valid`, `mem_pc` | instruções por estágio |
| `wb.write_enable`, `wb.rd`, `wb.data` | lanes | `wb_write_enable`, `wb_write_address`, `wb_write_data` | escritas em registradores (gravadas na borda que **encerra** o ciclo) |
| `retire.valid`, `retire.pc` | lanes | `retire_valid`, `retire_pc` (= `mem_valid`, `mem_pc`) | aposentadoria |
| `memory_access.*` | lanes (`valid`, `write`, `address`, `byte_enable`, `data`) | **reservado — ainda não extraído** | acessos à memória (EP06) |

Validação: `rainv.trace.validate(doc)` devolve a lista de erros;
`rainv.trace.Trace(doc)` recusa documentos inválidos e oferece
`.cycle(n)` e `.get(n, "grupo.campo")` (→ valor, `None` = X/Z, ou
`MISSING`).
