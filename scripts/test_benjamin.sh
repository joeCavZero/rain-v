#!/bin/sh
# Testbenches da predicao de desvios (branch predictor, BTB, recuperacao,
# controle e integracao com o processador 4-wide).
# Uso: sh scripts/test_benjamin.sh
# Saidas (binarios e logs) em target/benjamin/. Para no primeiro erro e
# retorna codigo diferente de zero. Nao abre o GTKWave.

set -eu

OUT=target/benjamin
mkdir -p "$OUT"

BRANCH_SRCS="src/branch_predictor.v src/branch_target_buffer.v src/branch_recovery.v src/branch_control.v"
FRONT_SRCS="src/central_processing_unit.v src/program_counter.v src/instruction_fetch.v \
src/pipeline_registers.v src/instruction_decoder.v src/immediate_generator.v"
BACK_SRCS="src/dependency_checker.v src/hazard_detection_unit.v src/forwarding_unit.v \
src/issue_unit.v src/pipeline_control.v src/arithmetic_logic_unit.v src/operand_selection.v \
src/branch_unit.v src/execution_lane.v src/execution_unit.v src/register_bank.v \
src/load_store_unit.v src/memory_arbiter.v src/memory_4wide.v src/memory_subsystem_4wide.v \
src/writeback_unit.v"

passed=""

run() {
    name="$1"
    shift
    tb="tests/${name}_tb.v"
    log="$OUT/${name}.log"
    echo "=== ${name} ==="
    # shellcheck disable=SC2086
    if ! iverilog -g2012 -Wall -Wno-timescale -s "${name}_tb" -o "$OUT/${name}.out" $* "$tb" \
            > "$OUT/${name}.compile.log" 2>&1; then
        cat "$OUT/${name}.compile.log"
        echo "FALHA: ${name} nao compilou"
        exit 1
    fi
    # Avisos de compilacao relevantes (ignora o aviso informativo de @* em arrays).
    grep -v "is sensitive to all" "$OUT/${name}.compile.log" || true
    if ! vvp -n "$OUT/${name}.out" > "$log" 2>&1; then
        cat "$log"
        echo "FALHA: ${name}"
        exit 1
    fi
    if grep -q "FATAL" "$log" || ! grep -qx "PASS ${name}" "$log"; then
        cat "$log"
        echo "FALHA: ${name} nao imprimiu 'PASS ${name}'"
        exit 1
    fi
    grep -v "^PASS\|\$finish called\|VCD info" "$log" || true
    echo "PASS ${name}"
    passed="${passed} ${name}"
}

run branch_predictor src/branch_predictor.v
run branch_target_buffer src/branch_target_buffer.v
run branch_recovery src/branch_recovery.v
run branch_control $BRANCH_SRCS
run branch_prediction_integration $BRANCH_SRCS $FRONT_SRCS $BACK_SRCS

echo
echo "Resumo: todos os testes passaram:${passed}"
