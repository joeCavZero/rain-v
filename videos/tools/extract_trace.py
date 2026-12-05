#!/usr/bin/env python3
"""Gera um traço JSON (formato rainv-trace v1) simulando o RTL com Icarus.

Roda ``videos/tools/trace_tb.v`` sobre ``src/*.v`` (sem alterar nada),
converte as linhas "T" em JSON, valida com ``rainv.trace.validate`` e grava.

Exemplos (de qualquer pasta):
  python videos/tools/extract_trace.py --program t1_canonical --cycles 19 \
      --check-tb --out videos/data/t1_canonical.json
  python videos/tools/extract_trace.py --program t2_hazards \
      --hex inputs/cpu/hazards.hex --cycles 40 --out videos/data/t2_hazards.json

``--frontend``: acrescenta a cada ciclo os grupos de extensão do front-end
(``x_fetch``, ``x_queue``, ``x_train``, ``x_predictor``, ``x_btb``; ver
``videos/data/README.md``), lidos da linha "X" do tracer (``+frontend``).
Os grupos padrão saem idênticos aos do traço sem a opção.

``--decode``: acrescenta ``x_decode`` (janela decodificada) e ``x_issue``
(entradas e saídas do ``issue_unit``), lidos da linha "D" do tracer
(``+decode``, EP03). Também não altera os grupos padrão.

``--execute``: acrescenta ``x_exec`` (registrador ID/EX e as 4 lanes),
``x_recovery`` (``branch_recovery``), ``x_mem`` (registrador EX/MEM) e
``x_regs`` (banco x0..x15), lidos da linha "E" do tracer (``+execute``,
EP04). Também não altera os grupos padrão.

``--forward``: acrescenta ``x_forward`` (as 8 fontes de escrita em voo,
escrita superada, pendências, acertos do forwarding, leitura do banco e
operandos escolhidos), ``x_regfile`` (banco x0..x31) e ``x_dmem`` (RAM de
dados 0x100–0x11C), lidos da linha "F" do tracer (``+forward``, EP05).
Também não altera os grupos padrão.

``--memory``: acrescenta ``x_memwb`` (estágio Memory/Writeback por lane: o
registrador EX/MEM, as saídas das 4 load_store_unit, os pedidos à RAM, a
palavra da RAM antes e depois do bypass store→load, o resultado do load e a
máscara de exceção do writeback), ``x_bypass`` (os 6 acertos store→load de
``memory_4wide``, só de lanes mais antigas) e ``x_ram`` (as palavras não
nulas da RAM de dados inteira), lidos da linha "M" do tracer (``+memory``,
EP06). Também não altera os grupos padrão.

``--check-program`` (só com ``--hex``, exige ``--forward``): confere o traço
contra os arquivos de referência do próprio programa, gerados por um
simulador independente (``scripts/gen_cpu_programs.py``) e usados por
``tests/cpu_program_tb.v``: a sequência de PCs aposentados (lane 0 → 3, ciclo
a ciclo) começa por ``<nome>.trace.hex`` e depois só aposenta o PC do halt;
no último ciclo, o banco x0..x31 e as palavras 64..71 da RAM são os de
``<nome>.state.hex``.

``--check-tb`` (só T1): compara ``retire.valid``/``retire.pc`` de cada ciclo
com o cronograma de ``tests/central_processing_unit_tb.v`` — conferência
obrigatória do tracer (technical-validation.md §3). Falha = tracer errado.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "videos" / "src"))

from rainv.trace import FORMAT_NAME, FORMAT_VERSION, LANES, validate  # noqa: E402

TB = ROOT / "videos" / "tools" / "trace_tb.v"
CPU_TB = ROOT / "tests" / "central_processing_unit_tb.v"
T1_SOURCE = "tests/central_processing_unit_tb.v:43-56 (ROM carregada por videos/tools/trace_tb.v)"


def _unknown(s: str) -> bool:
    return any(ch in "xXzZ" for ch in s)


def scalar_bin(s: str):
    return None if _unknown(s) else int(s, 2)


def scalar_hex(s: str):
    return None if _unknown(s) else int(s, 16)


def lanes_bits(s: str) -> list:
    """'1110' (lane 3 à esquerda) -> [L0, L1, L2, L3] booleanos/None."""
    assert len(s) == LANES, s
    return [None if _unknown(ch) else ch == "1" for ch in reversed(s)]


def lanes_words(s: str, digits: int, base: int) -> list:
    """Vetor empacotado (lane 3 nos bits altos) -> [L0..L3]."""
    assert len(s) == digits * LANES, (s, digits)
    out = []
    for lane in range(LANES):
        chunk = s[len(s) - digits * (lane + 1): len(s) - digits * lane]
        out.append(None if _unknown(chunk) else int(chunk, base))
    return out


def parse_line(line: str) -> dict:
    kv = dict(item.split("=", 1) for item in line.split()[1:])
    return {
        "cycle": int(kv["c"]),
        "fetch": {"pc": scalar_hex(kv["fpc"]), "enable": _bool(kv["fen"]),
                  "predicted_taken": lanes_bits(kv["fpt"])},
        "queue": {"occupancy": None if _unknown(kv["occ"]) else int(kv["occ"])},
        "window": {"valid": lanes_bits(kv["dv"]), "pc": lanes_words(kv["dpc"], 8, 16)},
        "issue": {"raw_group": lanes_bits(kv["raw"]), "valid": lanes_bits(kv["iv"]),
                  "stall": _bool(kv["stall"])},
        "forward": {"source": scalar_bin(kv["fsrc"])},
        "ex": {"valid": lanes_bits(kv["exv"]), "pc": lanes_words(kv["expc"], 8, 16),
               "result": lanes_words(kv["exres"], 8, 16), "taken": lanes_bits(kv["extk"])},
        "branch": {"mispredict": _bool(kv["mp"]), "target": scalar_hex(kv["mpt"]),
                   "kill_mask": lanes_bits(kv["kill"])},
        "mem": {"valid": lanes_bits(kv["memv"]), "pc": lanes_words(kv["mempc"], 8, 16)},
        "wb": {"write_enable": lanes_bits(kv["wbe"]), "rd": lanes_words(kv["wba"], 5, 2),
               "data": lanes_words(kv["wbd"], 8, 16)},
        "retire": {"valid": lanes_bits(kv["rv"]), "pc": lanes_words(kv["rpc"], 8, 16)},
    }


def bin_bits(s: str, width: int) -> str:
    """%b do $display → string de bits MSB primeiro, X/Z como 'x' (bit a bit, sem perda)."""
    bits = "".join("x" if ch in "xXzZ" else ch for ch in s)
    assert len(bits) == width, (len(bits), width)
    return bits


def bits_field(bits: str, lo: int, width: int):
    """Campo [lo +: width] de uma string de bits MSB primeiro; None se tiver X/Z."""
    n = len(bits)
    chunk = bits[n - lo - width: n - lo]
    return None if _unknown(chunk) else int(chunk, 2)


QUEUE_DEPTH, ENTRY_WIDTH, BP_ENTRIES, BTB_ENTRIES, TAG_BITS = 8, 97, 64, 16, 26


def parse_frontend(line: str) -> tuple[int, dict]:
    """Linha "X" do tracer → grupos x_* (layouts de front_end.v, branch_predictor.v e branch_target_buffer.v)."""
    kv = dict(item.split("=", 1) for item in line.split()[1:])
    q = bin_bits(kv["qst"], QUEUE_DEPTH * ENTRY_WIDTH)
    entries = []
    for e in range(QUEUE_DEPTH):  # {predicted_target[32], predicted_taken, pc[32], instr[32]}
        base = e * ENTRY_WIDTH
        entries.append({"word": bits_field(q, base, 32), "pc": bits_field(q, base + 32, 32),
                        "predicted_taken": None if bits_field(q, base + 64, 1) is None else bool(bits_field(q, base + 64, 1)),
                        "predicted_target": bits_field(q, base + 65, 32)})
    kinds = lambda s: [bits_field(s, 2 * g, 2) for g in range(LANES)]  # noqa: E731
    ctr = bin_bits(kv["ctr"], 2 * BP_ENTRIES)
    tags = bin_bits(kv["btag"], BTB_ENTRIES * TAG_BITS)
    tgts = bin_bits(kv["btg"], BTB_ENTRIES * 32)
    return int(kv["c"]), {
        "x_fetch": {"slot_valid": lanes_bits(kv["fv"]), "btb_hit": lanes_bits(kv["bhit"]),
                    "btb_kind": kinds(kv["bkind"]), "btb_target": lanes_words(kv["btgt"], 8, 16),
                    "counter_taken": lanes_bits(kv["bpt"]), "slot_taken": lanes_bits(kv["st"]),
                    "first_taken": lanes_bits(kv["ft"]), "keep": lanes_bits(kv["keep"]),
                    "push": lanes_bits(kv["push"]), "pc_load": _bool(kv["pcl"]),
                    "pc_load_value": scalar_hex(kv["pclv"]), "predicted_target": scalar_hex(kv["pft"])},
        "x_queue": {"head": int(kv["qh"]), "tail": int(kv["qt"]), "can_push": _bool(kv["qcan"]),
                    "push_amount": int(kv["qpush"]), "pop_amount": int(kv["qpop"]), "flush": _bool(kv["qflush"]),
                    "entries": entries},
        "x_train": {"predictor_update": lanes_bits(kv["bpu"]), "btb_update": lanes_bits(kv["btbu"]),
                    "pc": lanes_words(kv["upc"], 8, 16), "taken": lanes_bits(kv["utk"]),
                    "target": lanes_words(kv["utgt"], 8, 16), "kind": kinds(kv["ukind"])},
        "x_predictor": {"counters": [bits_field(ctr, 2 * e, 2) for e in range(BP_ENTRIES)]},
        "x_btb": {"valid": [kv["bv"][BTB_ENTRIES - 1 - e] == "1" if not _unknown(kv["bv"][BTB_ENTRIES - 1 - e]) else None
                            for e in range(BTB_ENTRIES)],
                  "tag": [bits_field(tags, e * TAG_BITS, TAG_BITS) for e in range(BTB_ENTRIES)],
                  "target": [bits_field(tgts, e * 32, 32) for e in range(BTB_ENTRIES)],
                  "kind": [bits_field(kv["bk"], 2 * e, 2) for e in range(BTB_ENTRIES)]},
    }


def parse_decode(line: str) -> tuple[int, dict]:
    """Linha "D" do tracer → grupos x_decode / x_issue (layouts de central_processing_unit.v e issue_unit.v)."""
    kv = dict(item.split("=", 1) for item in line.split()[1:])
    regs = lambda key: lanes_words(bin_bits(kv[key], 20), 5, 2)  # noqa: E731
    icnt = kv["icnt"]
    return int(kv["c"]), {
        "x_decode": {"word": lanes_words(kv["dw"], 8, 16), "rs1": regs("rs1"), "rs2": regs("rs2"),
                     "rd": regs("rd"), "uses_rs1": lanes_bits(kv["urs1"]), "uses_rs2": lanes_bits(kv["urs2"]),
                     "reg_write": lanes_bits(kv["rw"]), "illegal": lanes_bits(kv["ill"])},
        "x_issue": {"rs1_resolved": lanes_bits(kv["r1ok"]), "rs2_resolved": lanes_bits(kv["r2ok"]),
                    "pending_block": lanes_bits(kv["pblk"]), "consumed": lanes_bits(kv["cons"]),
                    "count": None if _unknown(icnt) else int(icnt), "waw": lanes_bits(kv["waw"])},
    }


REGS_TRACED = 16


def parse_execute(line: str) -> tuple[int, dict]:
    """Linha "E" do tracer → x_exec / x_recovery / x_mem / x_regs (central_processing_unit.v, execution_lane.v,
    branch_recovery.v, register_bank.v). Listas por lane [L0..L3]; vetores lidos bit a bit (X → None)."""
    kv = dict(item.split("=", 1) for item in line.split()[1:])

    def words(key, width):
        b = bin_bits(kv[key], width * LANES)
        return [bits_field(b, lane * width, width) for lane in range(LANES)]

    regs = bin_bits(kv["regs"], 32 * REGS_TRACED)
    mpl = kv["mpl"]
    return int(kv["c"]), {
        "x_exec": {"instruction": words("exw", 32), "alu_op": words("aop", 5), "wb_sel": words("wbs", 2),
                   "branch_type": words("bty", 4), "immediate": words("imm", 32),
                   "rs1_value": words("r1v", 32), "rs2_value": words("r2v", 32), "rd": words("exrd", 5),
                   "reg_write": lanes_bits(kv["exrw"]), "predicted_taken": lanes_bits(kv["ptk"]),
                   "predicted_target": words("ptg", 32), "operand_a": words("opa", 32),
                   "operand_b": words("opb", 32), "alu_result": words("alur", 32), "target": words("ltg", 32),
                   "effective": lanes_bits(kv["eff"])},
        "x_recovery": {"lane_mispredict": lanes_bits(kv["lmp"]), "commit_mask": lanes_bits(kv["cmt"]),
                       "mispredict_lane": scalar_bin(mpl), "correct_pc": scalar_bin(kv["cpc"]),
                       "direction_error": _bool(kv["dir"])},
        "x_mem": {"rd": words("memrd", 5), "reg_write": lanes_bits(kv["memrw"]), "result": words("memres", 32)},
        "x_regs": [bits_field(regs, 32 * r, 32) for r in range(REGS_TRACED)],
    }


SOURCES, DMEM_BASE, DMEM_WORDS_TRACED = 8, 0x100, 8


def parse_forward(line: str) -> tuple[int, dict]:
    """Linha "F" do tracer → x_forward / x_regfile / x_dmem (central_processing_unit.v:139-163,
    hazard_detection_unit.v, forwarding_unit.v, register_bank.v). Listas de fontes indexadas pela FONTE
    [0..7] (0 = escrita mais jovem); listas de operandos indexadas pela lane [L0..L3]."""
    kv = dict(item.split("=", 1) for item in line.split()[1:])

    def src_bits(key):
        b = bin_bits(kv[key], SOURCES)
        return [None if _unknown(b[SOURCES - 1 - p]) else b[SOURCES - 1 - p] == "1" for p in range(SOURCES)]

    def src_words(key, width):
        b = bin_bits(kv[key], width * SOURCES)
        return [bits_field(b, p * width, width) for p in range(SOURCES)]

    def words(key, width, n=LANES, offset=0):
        b = bin_bits(kv[key], kv_len[key])
        return [bits_field(b, (offset + k) * width, width) for k in range(n)]

    kv_len = {"bank": 256, "v1": 128, "v2": 128, "regs": 1024, "dm": 32 * DMEM_WORDS_TRACED}
    return int(kv["c"]), {
        "x_forward": {"write": src_bits("swr"), "has_data": src_bits("shd"), "rd": src_words("srd", 5),
                      "data": src_words("sdat", 32), "superseded": src_bits("sup"), "pending": src_bits("psrc"),
                      "pending_rs1": lanes_bits(kv["prs1"]), "pending_rs2": lanes_bits(kv["prs2"]),
                      "hit_rs1": lanes_bits(kv["hit1"]), "hit_rs2": lanes_bits(kv["hit2"]),
                      "bank_rs1": words("bank", 32), "bank_rs2": words("bank", 32, offset=LANES),
                      "rs1_value": words("v1", 32), "rs2_value": words("v2", 32)},
        "x_regfile": words("regs", 32, n=32),
        "x_dmem": {"base": DMEM_BASE, "words": words("dm", 32, n=DMEM_WORDS_TRACED)},
    }


RAM_WORDS = 256
BYPASS_PAIRS = [(1, 0), (2, 0), (2, 1), (3, 0), (3, 1), (3, 2)]   # (lane que lê, lane mais antiga), bits baixos primeiro


def parse_memory(line: str) -> tuple[int, dict]:
    """Linha "M" do tracer → x_memwb / x_bypass / x_ram (central_processing_unit.v:256-291,
    memory_subsystem_4wide.v, load_store_unit.v, memory_4wide.v, writeback_unit.v). Listas por lane [L0..L3]."""
    head, ram = line.split(" ram=")
    kv = dict(item.split("=", 1) for item in head.split()[1:])

    def words(key, width):
        b = bin_bits(kv[key], width * LANES)
        return [bits_field(b, lane * width, width) for lane in range(LANES)]

    hits = bin_bits(kv["hits"], len(BYPASS_PAIRS))
    words_ram = ram.strip().split(",")
    if len(words_ram) != RAM_WORDS:
        raise ValueError(f"linha M: RAM com {len(words_ram)} palavras")
    return int(kv["c"]), {
        "x_memwb": {"mem_read": lanes_bits(kv["mrd"]), "mem_write": lanes_bits(kv["mwr"]),
                    "funct3": words("f3", 3), "store_data": words("sd", 32), "wb_sel": words("wbs", 2),
                    "address": words("aad", 32), "byte_mask": words("msk", 4), "store_word": words("swd", 32),
                    "access_valid": lanes_bits(kv["acc"]), "misaligned": lanes_bits(kv["mis"]),
                    "illegal_op": lanes_bits(kv["ill"]), "request": lanes_bits(kv["req"]),
                    "store": lanes_bits(kv["sto"]), "safe_prefix": lanes_bits(kv["sfp"]),
                    "address_valid": lanes_bits(kv["adv"]), "ram_word": words("ram0", 32),
                    "read_word": words("rdw", 32), "load_result": words("ldr", 32),
                    "out_of_range": lanes_bits(kv["oor"]), "exception": lanes_bits(kv["exc"]),
                    "perf_retired": None if _unknown(kv["pret"]) else int(kv["pret"])},
        "x_bypass": [{"lane": r, "older": o,
                      "hit": None if _unknown(hits[len(hits) - 1 - k]) else hits[len(hits) - 1 - k] == "1"}
                     for k, (r, o) in enumerate(BYPASS_PAIRS)],
        "x_ram": [[4 * w, scalar_hex(v)] for w, v in enumerate(words_ram) if _unknown(v) or int(v, 16) != 0],
    }


def _bool(s: str):
    return None if _unknown(s) else s == "1"


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def simulate(hex_path: str | None, cycles: int, frontend: bool = False,
             decode: bool = False, execute: bool = False, forward: bool = False,
             memory: bool = False) -> tuple[list[str], str]:
    sources = sorted(str(p) for p in (ROOT / "src").glob("*.v"))
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "trace.out"
        subprocess.run(["iverilog", "-g2012", "-s", "trace_tb", "-o", str(out), *sources, str(TB)],
                       check=True, cwd=ROOT)
        cmd = ["vvp", "-n", str(out), f"+cycles={cycles}"]
        if hex_path:
            cmd.append(f"+hex={hex_path}")
        if frontend:
            cmd.append("+frontend")
        if decode:
            cmd.append("+decode")
        if execute:
            cmd.append("+execute")
        if forward:
            cmd.append("+forward")
        if memory:
            cmd.append("+memory")
        res = subprocess.run(cmd, check=True, cwd=ROOT, capture_output=True, text=True)
    version = subprocess.run(["iverilog", "-V"], capture_output=True, text=True).stdout.splitlines()[0]
    return res.stdout.splitlines(), version


def tb_schedule() -> dict[int, tuple[list, list]]:
    """Lê os at(ciclo, máscara, {PCs}) de tests/central_processing_unit_tb.v."""
    sched = {}
    pat = re.compile(r"at\((\d+),\s*4'b([01]{4}),\s*(\{[^}]*\}|128'b0)\)")
    for m in pat.finditer(CPU_TB.read_text()):
        cyc, mask, pcs = int(m.group(1)), m.group(2), m.group(3)
        lanes_pc: list[int] = []
        if pcs != "128'b0":
            for item in reversed([x.strip() for x in pcs.strip("{}").split(",")]):
                width, val = item.split("'")
                n = int(width) // 32
                lanes_pc += [int(val[1:], 16 if val[0] == "h" else 2)] * n
        else:
            lanes_pc = [0] * LANES
        sched[cyc] = (lanes_bits(mask), lanes_pc)
    return sched


def check_tb(doc: dict) -> list[str]:
    """Ciclos sem at(...) explícito valem 0000 (laço inicial do testbench)."""
    problems = []
    sched = tb_schedule()
    last = max(r["cycle"] for r in doc["cycles"])
    if last < max(sched):
        problems.append(f"traço termina no ciclo {last}; o testbench vai até {max(sched)}")
    zero = ([False] * LANES, [0] * LANES)
    for cyc in range(0, max(sched) + 1):
        mask, pcs = sched.get(cyc, zero)
        rec = next((r for r in doc["cycles"] if r["cycle"] == cyc), None)
        if rec is None:
            problems.append(f"ciclo {cyc} ausente do traço")
            continue
        if rec["retire"]["valid"] != mask:
            problems.append(f"ciclo {cyc}: retire.valid {rec['retire']['valid']} != TB {mask}")
            continue
        for lane in range(LANES):
            if mask[lane] and rec["retire"]["pc"][lane] != pcs[lane]:
                problems.append(f"ciclo {cyc} lane {lane}: pc {rec['retire']['pc'][lane]:#x} != TB {pcs[lane]:#x}")
    return problems


def _hex_words(path: Path) -> list[int]:
    out = []
    for line in path.read_text().splitlines():
        line = line.split("//")[0].strip()
        if line:
            out.append(int(line, 16))
    return out


def check_program(doc: dict, hex_path: str) -> list[str]:
    """Aposentadoria em ordem e estado final contra ``<nome>.trace.hex`` / ``<nome>.state.hex``."""
    base = ROOT / hex_path
    trace = _hex_words(base.with_suffix(".trace.hex"))
    state = _hex_words(base.with_suffix(".state.hex"))
    regs, mem, length, halt = state[:32], state[32:288], state[288], state[289]
    problems = []
    if length != len(trace):
        problems.append(f"{base.name}: tamanho do traço {len(trace)} ≠ {length}")
    retired = [pc for r in doc["cycles"] for v, pc in zip(r["retire"]["valid"], r["retire"]["pc"]) if v]
    if retired[:len(trace)] != trace:
        problems.append("PCs aposentados divergem de " + base.with_suffix(".trace.hex").name)
    if len(retired) <= len(trace):
        problems.append(f"traço curto: {len(retired)} aposentadas, o programa tem {len(trace)} antes do halt")
    elif any(pc != halt for pc in retired[len(trace):]):
        problems.append(f"depois das {len(trace)} instruções só o halt ({halt:#x}) pode aposentar")
    last = doc["cycles"][-1]
    if last["x_regfile"][1:] != regs[1:] or regs[0] != 0:
        problems.append("banco final ≠ " + base.with_suffix(".state.hex").name)
    if last["x_dmem"]["words"] != mem[64:64 + DMEM_WORDS_TRACED]:
        problems.append("RAM 0x100–0x11C final ≠ " + base.with_suffix(".state.hex").name)
    return problems


def dump(doc: dict) -> str:
    """JSON legível em diff: cabeçalho indentado, um ciclo por linha."""
    head = {k: v for k, v in doc.items() if k not in ("cycles", "program")}
    body = json.dumps(head, ensure_ascii=False, indent=1)[:-2]
    rows = ",\n".join("  " + json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in doc["cycles"])
    prog = ""
    if "program" in doc:
        words = ",\n".join("  " + json.dumps(w, separators=(",", ":")) for w in doc["program"])
        prog = f',\n "program": [\n{words}\n ]'
    return f'{body}{prog},\n "cycles": [\n{rows}\n ]\n}}\n'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--program", required=True, help="nome do programa (ex.: t1_canonical)")
    ap.add_argument("--hex", help="ROM em $readmemh, relativa à raiz (sem: T1 embutido)")
    ap.add_argument("--cycles", type=int, required=True)
    ap.add_argument("--out", help="arquivo JSON de saída (sem: imprime)")
    ap.add_argument("--check-tb", action="store_true", help="conferir T1 contra o testbench da CPU")
    ap.add_argument("--frontend", action="store_true", help="acrescentar os grupos x_* do front-end (EP02)")
    ap.add_argument("--decode", action="store_true", help="acrescentar x_decode/x_issue (decode/issue, EP03)")
    ap.add_argument("--execute", action="store_true",
                    help="acrescentar x_exec/x_recovery/x_mem/x_regs (execute e recuperação, EP04)")
    ap.add_argument("--check-program", action="store_true",
                    help="conferir contra <programa>.trace.hex/.state.hex (com --hex e --forward)")
    ap.add_argument("--forward", action="store_true",
                    help="acrescentar x_forward/x_regfile/x_dmem (fontes de forwarding, EP05)")
    ap.add_argument("--memory", action="store_true",
                    help="acrescentar x_memwb/x_bypass/x_ram (Memory/Writeback e RAM de dados, EP06)")
    args = ap.parse_args()

    lines, sim_version = simulate(args.hex, args.cycles, args.frontend, args.decode, args.execute, args.forward,
                                  args.memory)
    cycles = [parse_line(l) for l in lines if l.startswith("T ")]
    if args.frontend:
        extra = dict(parse_frontend(l) for l in lines if l.startswith("X "))
        for rec in cycles:
            rec.update(extra[rec["cycle"]])
    if args.decode:
        dec = dict(parse_decode(l) for l in lines if l.startswith("D "))
        for rec in cycles:
            rec.update(dec[rec["cycle"]])
    if args.execute:
        exe = dict(parse_execute(l) for l in lines if l.startswith("E "))
        for rec in cycles:
            rec.update(exe[rec["cycle"]])
    if args.forward:
        fwd = dict(parse_forward(l) for l in lines if l.startswith("F "))
        for rec in cycles:
            rec.update(fwd[rec["cycle"]])
    if args.memory:
        mem = dict(parse_memory(l) for l in lines if l.startswith("M "))
        for rec in cycles:
            rec.update(mem[rec["cycle"]])
    program = []
    for l in lines:
        if l.startswith("R "):
            kv = dict(item.split("=", 1) for item in l.split()[1:])
            program.append({"pc": int(kv["pc"], 16), "word": scalar_hex(kv["word"])})
    doc = {
        "format": FORMAT_NAME,
        "format_version": FORMAT_VERSION,
        "source": {
            "program": args.program,
            "program_source": args.hex or T1_SOURCE,
            "rtl_commit": _git("log", "-1", "--format=%h", "--", "src"),
            "rtl_dirty": bool(_git("status", "--porcelain", "--", "src")),
            "simulator": sim_version,
            "generator": "videos/tools/extract_trace.py + videos/tools/trace_tb.v",
            "sampling": "borda de descida; ciclo 0 = primeiro ciclo após o reset",
            "parameters": "padrão do RTL (central_processing_unit #(.IMEM_WORDS(256)))",
            **({"extensions": "x_fetch, x_queue, x_train, x_predictor, x_btb (tracer +frontend; leitura "
                              "hierárquica, sem forçar sinais)"} if args.frontend else {}),
            **({"decode_extensions": "x_decode, x_issue (tracer +decode; leitura hierárquica de "
                                     "decoded_*, rs*_resolved, issue.pending_block, issue.consumed, "
                                     "issue_count, dependencies.waw_bits)"} if args.decode else {}),
            **({"execute_extensions": "x_exec, x_recovery, x_mem, x_regs (tracer +execute; leitura hierárquica "
                                      "de ex_*, execution.LANE[i].lane.operand_a/operand_b/alu_result, "
                                      "ex_lane_target, ex_effective, fe.branch_ctrl.recovery.*, mem_rd/"
                                      "mem_reg_write/mem_result e registers.registers[0..15])"} if args.execute else {}),
            **({"forward_extensions": "x_forward, x_regfile, x_dmem (tracer +forward; leitura hierárquica de "
                                      "source_write/source_has_data/source_rd/source_data, superseded, "
                                      "pending_source, pending_rs1/rs2, forwarding.hit_rs1/hit_rs2, bank_read, "
                                      "rs1_values/rs2_values, registers.registers[0..31] e "
                                      "memory.ram.mem[64..71])"} if args.forward else {}),
            **({"memory_extensions": "x_memwb, x_bypass, x_ram (tracer +memory; leitura hierárquica de "
                                     "mem_read/mem_write/mem_funct3/mem_store_data/mem_wb_sel, "
                                     "memory.aligned_address/masks/shifted_stores/access_valid/requests/stores/"
                                     "safe_prefix/address_valid/raw_words, misaligned, illegal_op, out_of_range, "
                                     "load_result, writeback.exception_mask, perf_retired, memory.ram.READ_PORT[r].stage[31:0], "
                                     "memory.ram.READ_PORT[r].FORWARD[o].hit e memory.ram.mem[0..255]; x_ram só "
                                     "lista palavras não nulas; a RAM é zerada pelo tracer antes do programa, "
                                     "como tests/cpu_program_tb.v:67 — o RTL não tem reset de RAM)"}
               if args.memory else {}),
        },
        "program": program,
        "cycles": cycles,
    }

    errors = validate(doc)
    if errors:
        print("traço inválido:\n  " + "\n  ".join(errors), file=sys.stderr)
        return 1
    if doc["source"]["rtl_dirty"]:
        print("AVISO: src/ tem alterações não commitadas; o traço não corresponde ao commit.", file=sys.stderr)
    if args.check_program:
        if not (args.hex and args.forward):
            print("--check-program exige --hex e --forward", file=sys.stderr)
            return 2
        problems = check_program(doc, args.hex)
        if problems:
            print("traço DIVERGE da referência do programa:\n  " + "\n  ".join(problems), file=sys.stderr)
            return 1
        print(f"check-program: aposentadoria em ordem e estado final idênticos a {Path(args.hex).stem}.trace/.state")
    if args.check_tb:
        if args.hex:
            print("--check-tb só vale para T1 (sem --hex)", file=sys.stderr)
            return 2
        problems = check_tb(doc)
        if problems:
            print("tracer DIVERGE do testbench:\n  " + "\n  ".join(problems), file=sys.stderr)
            return 1
        print(f"check-tb: retire.valid/retire.pc idênticos ao testbench nos ciclos 0–{max(tb_schedule())}")

    text = dump(doc)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"gravado {args.out}: {len(cycles)} ciclos, RTL {doc['source']['rtl_commit']}")
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
