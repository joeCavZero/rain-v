#!/bin/sh
# Testes da CPU completa (central_processing_unit) e de seus blocos novos.
# Uso: sh scripts/test_cpu.sh
# Saidas em target/cpu/. Para no primeiro erro com codigo != 0.
# Os programas end-to-end e a referencia ISA estao em inputs/cpu/
# (gerados por scripts/gen_cpu_programs.py; Python nao e necessario aqui).

set -eu

OUT=target/cpu
mkdir -p "$OUT"
passed=0

compile() {   # compile <top> <saida>
    if ! iverilog -g2012 -Wall -Wno-timescale -s "$1" -o "$2" src/*.v "tests/$1.v" \
            > "$2.compile.log" 2>&1; then
        cat "$2.compile.log"; echo "FALHA: $1 nao compilou"; exit 1
    fi
}

check_log() {  # check_log <log> <linha PASS esperada>
    if grep -q "FATAL" "$1" || ! grep -qx "$2" "$1"; then
        cat "$1"; echo "FALHA: $2"; exit 1
    fi
    passed=$((passed + 1))
    echo "$2"
}

unit() {
    name="$1"
    echo "=== ${name} ==="
    compile "${name}_tb" "$OUT/${name}.out"
    vvp -n "$OUT/${name}.out" > "$OUT/${name}.log" 2>&1 || { cat "$OUT/${name}.log"; echo "FALHA: ${name}"; exit 1; }
    check_log "$OUT/${name}.log" "PASS ${name}"
}

unit instruction_queue
unit front_end
unit central_processing_unit

echo "=== cpu_program_tb (com e sem predicao, contra o simulador ISA) ==="
compile cpu_program_tb "$OUT/cpu_program.out"
program() {   # program <nome> [expectativas...]
    name="$1"; shift
    log="$OUT/program_${name}.log"
    vvp -n "$OUT/cpu_program.out" "+program=${name}" "$@" > "$log" 2>&1 || { cat "$log"; echo "FALHA: ${name}"; exit 1; }
    check_log "$log" "PASS cpu_program ${name}"
    grep "^RESULT" "$log"
}
program hazards
program independent +min_ipc_bp=350 +expect_4wide
program raw_chain +min_ipc_bp=95 +max_ipc=105
program memory +expect_gain
program loop +expect_gain +min_ipc_bp=200
program alternating
program mixed +expect_gain

echo
echo "Resumo: ${passed} testes da CPU passaram (logs em ${OUT}/)."
