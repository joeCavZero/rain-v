"""Formato de traço JSON ("rainv-trace", versão 1): validação e leitura.

Especificação completa: ``videos/data/README.md``. Resumo das regras:

* Arrays de lane são indexados pela lane: ``[L0, L1, L2, L3]`` (L0 = mais
  antiga). As máscaras do texto (``1110``) têm a lane 3 à esquerda; use
  ``mask_str()`` para exibir.
* Chave **ausente** = sinal não extraído neste traço.
  ``null`` = sinal extraído, mas com valor desconhecido (X/Z) na simulação.
  ``0``/``false`` = valor zero real. Nunca use 0 para "não sei".
* Valores são os do sinal do RTL, sem reinterpretação: um PC de lane
  inválida continua sendo o valor do registrador (consulte ``valid``).
* PCs, endereços e dados: inteiros sem sinal de 32 bits (bytes, para PCs).
* Grupos desconhecidos são erro, exceto extensões com prefixo ``x_``.

Este módulo não importa o Manim.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

FORMAT_NAME = "rainv-trace"
FORMAT_VERSION = 1
LANES = 4
U32_MAX = 0xFFFF_FFFF


class _Missing:
    """Sentinela: o campo não existe no traço (≠ ``None`` ≠ 0)."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __repr__(self) -> str:
        return "MISSING"

    def __bool__(self) -> bool:
        return False


MISSING = _Missing()

# Tipos de campo: "bool", "u32", "int:a..b", "lanes:<tipo>" (4 itens; cada
# item pode ser null = X/Z). Escalares também aceitam null.
SCHEMA: dict[str, dict[str, str]] = {
    "fetch": {"pc": "u32", "enable": "bool", "predicted_taken": "lanes:bool"},
    "queue": {"occupancy": "int:0..8"},
    "window": {"valid": "lanes:bool", "pc": "lanes:u32"},
    "issue": {"raw_group": "lanes:bool", "valid": "lanes:bool", "stall": "bool"},
    # forward_source: 8 bits crus (significado dos bits:
    # docs/architecture/hazards-forwarding.md); sem reinterpretação.
    "forward": {"source": "int:0..255"},
    "ex": {"valid": "lanes:bool", "pc": "lanes:u32", "result": "lanes:u32", "taken": "lanes:bool"},
    "branch": {"mispredict": "bool", "target": "u32", "kill_mask": "lanes:bool"},
    "mem": {"valid": "lanes:bool", "pc": "lanes:u32"},
    "wb": {"write_enable": "lanes:bool", "rd": "lanes:int:0..31", "data": "lanes:u32"},
    "retire": {"valid": "lanes:bool", "pc": "lanes:u32"},
    # Reservado (ainda não extraído): acessos à memória de dados por lane.
    "memory_access": {
        "valid": "lanes:bool", "write": "lanes:bool", "address": "lanes:u32",
        "byte_enable": "lanes:int:0..15", "data": "lanes:u32",
    },
}
SOURCE_REQUIRED = ("program", "program_source", "rtl_commit", "rtl_dirty", "simulator", "generator", "sampling")


def _check_scalar(kind: str, v: Any) -> bool:
    if v is None:
        return True  # X/Z
    if kind == "bool":
        return isinstance(v, bool)
    if isinstance(v, bool) or not isinstance(v, int):
        return False
    if kind == "u32":
        return 0 <= v <= U32_MAX
    if kind.startswith("int:"):
        lo, hi = (int(x) for x in kind[4:].split(".."))
        return lo <= v <= hi
    raise ValueError(f"tipo de esquema desconhecido: {kind}")


def _check_field(kind: str, v: Any) -> str | None:
    if kind.startswith("lanes:"):
        inner = kind[len("lanes:"):]
        if not isinstance(v, list) or len(v) != LANES:
            return f"esperado array de {LANES} lanes"
        bad = [i for i, x in enumerate(v) if not _check_scalar(inner, x)]
        return f"lanes {bad} fora do tipo {inner}" if bad else None
    return None if _check_scalar(kind, v) else f"fora do tipo {kind}"


def validate(doc: Any) -> list[str]:
    """Valida um documento; devolve a lista de erros (vazia = válido)."""
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["raiz deve ser um objeto"]
    if doc.get("format") != FORMAT_NAME:
        errors.append(f"format deve ser '{FORMAT_NAME}'")
    if doc.get("format_version") != FORMAT_VERSION:
        errors.append(f"format_version deve ser {FORMAT_VERSION}")
    src = doc.get("source")
    if not isinstance(src, dict):
        errors.append("source ausente")
    else:
        for k in SOURCE_REQUIRED:
            if k not in src:
                errors.append(f"source.{k} ausente")
        if "rtl_dirty" in src and not isinstance(src["rtl_dirty"], bool):
            errors.append("source.rtl_dirty deve ser booleano")
    program = doc.get("program")
    if program is not None:
        if not isinstance(program, list):
            errors.append("program deve ser uma lista")
        else:
            for i, w in enumerate(program):
                if (not isinstance(w, dict) or set(w) != {"pc", "word"}
                        or not _check_scalar("u32", w["pc"]) or w["pc"] is None
                        or not _check_scalar("u32", w["word"]) or w["pc"] % 4):
                    errors.append(f"program[{i}] inválido (esperado {{pc, word}}, pc alinhado)")
    cycles = doc.get("cycles")
    if not isinstance(cycles, list) or not cycles:
        errors.append("cycles deve ser uma lista não vazia")
        return errors
    expected = None
    for idx, rec in enumerate(cycles):
        where = f"cycles[{idx}]"
        if not isinstance(rec, dict):
            errors.append(f"{where}: registro deve ser objeto")
            continue
        c = rec.get("cycle")
        if isinstance(c, bool) or not isinstance(c, int) or c < 0:
            errors.append(f"{where}: cycle inválido")
            continue
        if expected is not None and c != expected:
            errors.append(f"{where}: ciclo {c}, esperado {expected} (ciclos contíguos e crescentes)")
        expected = c + 1
        for group, body in rec.items():
            if group == "cycle" or group.startswith("x_"):
                continue
            if group not in SCHEMA:
                errors.append(f"ciclo {c}: grupo desconhecido '{group}' (extensões usam prefixo x_)")
                continue
            if not isinstance(body, dict):
                errors.append(f"ciclo {c}: {group} deve ser objeto")
                continue
            for field, value in body.items():
                kind = SCHEMA[group].get(field)
                if kind is None:
                    errors.append(f"ciclo {c}: campo desconhecido {group}.{field}")
                    continue
                msg = _check_field(kind, value)
                if msg:
                    errors.append(f"ciclo {c}: {group}.{field} {msg}")
    return errors


class TraceError(ValueError):
    pass


class Trace:
    """Acesso somente-leitura a um traço validado (base do futuro TracePlayer)."""

    def __init__(self, doc: dict):
        errors = validate(doc)
        if errors:
            raise TraceError("traço inválido:\n  " + "\n  ".join(errors[:20]))
        self.doc = doc
        self.source: dict = doc["source"]
        self._by_cycle = {rec["cycle"]: rec for rec in doc["cycles"]}
        self.first_cycle = doc["cycles"][0]["cycle"]
        self.last_cycle = doc["cycles"][-1]["cycle"]

    @classmethod
    def load(cls, path: str | Path) -> "Trace":
        with open(path, encoding="utf-8") as fh:
            return cls(json.load(fh))

    def rom(self) -> dict[int, int]:
        """PC -> palavra da ROM (``{}`` se o traço não tem ``program``)."""
        return {w["pc"]: w["word"] for w in self.doc.get("program", []) if w["word"] is not None}

    def cycle(self, n: int) -> dict:
        if n not in self._by_cycle:
            raise KeyError(f"ciclo {n} fora do traço ({self.first_cycle}–{self.last_cycle})")
        return self._by_cycle[n]

    def get(self, n: int, path: str) -> Any:
        """``get(3, "retire.valid")`` -> valor, ``None`` (X/Z) ou ``MISSING``."""
        node: Any = self.cycle(n)
        for part in path.split("."):
            if not isinstance(node, dict) or part not in node:
                return MISSING
            node = node[part]
        return node


def mask_str(lanes: list) -> str:
    """``[L0..L3]`` -> texto com a lane 3 à esquerda (convenção dos docs)."""
    if len(lanes) != LANES:
        raise ValueError("máscara deve ter 4 lanes")
    return "".join("x" if b is None else ("1" if b else "0") for b in reversed(lanes))
