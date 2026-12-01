#!/bin/sh
# Compara a CPU com predicao de desvios (BRANCH_PREDICTION=1) e sem
# (predicao estatica not-taken) nos programas de inputs/cpu/.
# Cada execucao verifica o resultado contra o simulador ISA de referencia
# (cpu_program_tb); so entra na tabela o que passou.
# Uso: sh scripts/benchmark_cpu.sh   -> tabela no terminal e em
#      target/cpu/benchmark_report.md

set -eu

OUT=target/cpu
mkdir -p "$OUT"
iverilog -g2012 -Wno-timescale -s cpu_program_tb -o "$OUT/cpu_program.out" \
    src/*.v tests/cpu_program_tb.v > "$OUT/benchmark.compile.log" 2>&1 \
    || { cat "$OUT/benchmark.compile.log"; exit 1; }

REPORT="$OUT/benchmark_report.md"
: > "$OUT/benchmark_results.txt"
for name in independent raw_chain memory loop alternating mixed hazards; do
    log="$OUT/bench_${name}.log"
    vvp -n "$OUT/cpu_program.out" "+program=${name}" > "$log" 2>&1 || { cat "$log"; exit 1; }
    grep -q "^PASS cpu_program ${name}$" "$log" || { cat "$log"; echo "FALHA: ${name}"; exit 1; }
    grep "^RESULT" "$log" >> "$OUT/benchmark_results.txt"
done

awk '
function field(line, key,    n, i, kv) {
    n = split(line, parts, " ")
    for (i = 1; i <= n; i++) { split(parts[i], kv, "="); if (kv[1] == key) return kv[2] }
    return ""
}
/^RESULT/ {
    name = $2; cfg = $3
    cyc[name, cfg] = field($0, "cycles"); ret[name, cfg] = field($0, "retired")
    mis[name, cfg] = field($0, "mispredicts"); stl[name, cfg] = field($0, "stall_cycles")
    sq[name, cfg] = field($0, "squashed"); br[name, cfg] = field($0, "branches")
    ok[name, cfg] = field($0, "correct"); w4[name, cfg] = field($0, "cycles_4wide")
    if (!(name in seen)) { seen[name] = 1; order[++n] = name }
}
END {
    print "| Programa | Instr. | Ciclos sem pred. | Ciclos com pred. | IPC sem | IPC com | Ganho | Mispred. sem/com | Acertos com pred. | Stalls (RAW/load) | Descartadas sem/com | Ciclos 4-wide (com) |"
    print "|---|---|---|---|---|---|---|---|---|---|---|---|"
    for (i = 1; i <= n; i++) {
        p = order[i]; s = "sem_predicao"; c = "predicao"
        gain = (cyc[p, s] - cyc[p, c]) * 100.0 / cyc[p, s]
        printf "| %s | %d | %d | %d | %.2f | %.2f | %.1f%% | %d / %d | %d de %d | %d | %d / %d | %d |\n", \
            p, ret[p, c], cyc[p, s], cyc[p, c], ret[p, s] / cyc[p, s], ret[p, c] / cyc[p, c], gain, \
            mis[p, s], mis[p, c], ok[p, c], br[p, c], stl[p, c], sq[p, s], sq[p, c], w4[p, c]
    }
}' "$OUT/benchmark_results.txt" > "$REPORT"
cat "$REPORT"
echo
echo "Relatorio: $REPORT (todas as execucoes conferidas contra o simulador ISA)"
