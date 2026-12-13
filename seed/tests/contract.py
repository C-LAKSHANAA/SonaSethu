"""Read contracts/schema.sql and contracts/openapi.yaml as data (no code from them runs)."""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

CONTRACTS = Path(__file__).resolve().parents[2] / "contracts"
SCHEMA = CONTRACTS / "schema.sql"
OPENAPI = CONTRACTS / "openapi.yaml"

_TABLE = re.compile(r"CREATE TABLE (\w+) \((.*?)\n\);", re.S)
_CHECK_IN = re.compile(r"CHECK \(\s*(\w+) IN \(([^)]*)\)\)")


@lru_cache(maxsize=1)
def schema() -> dict[str, dict[str, dict[str, Any]]]:
    """table -> column -> {type, required, enum}. required = NOT NULL or PRIMARY KEY, and no DEFAULT."""
    out: dict[str, dict[str, dict[str, Any]]] = {}
    for table, body in _TABLE.findall(SCHEMA.read_text(encoding="utf-8")):
        cols: dict[str, dict[str, Any]] = {}
        for raw in body.splitlines():
            line = raw.strip().rstrip(",")
            if not line or line.startswith("--") or line.split()[0].upper() in ("CONSTRAINT", "UNIQUE", "PRIMARY", "FOREIGN", "CHECK"):
                continue
            name, ctype = line.split()[0], line.split()[1]
            enum = None
            m = _CHECK_IN.search(line)
            if m and m.group(1) == name:
                enum = [v.strip().strip("'") for v in m.group(2).split(",")]
            up = line.upper()
            cols[name] = {"type": ctype, "enum": enum,
                          "required": ("NOT NULL" in up or "PRIMARY KEY" in up) and "DEFAULT" not in up}
        out[table] = cols
    return out


def _norm(path: str) -> str:
    return re.sub(r"\$\{[^}]+\}|\{[^}]+\}", "{}", path)


@lru_cache(maxsize=1)
def openapi() -> dict[str, Any]:
    import yaml  # seed/requirements-dev.txt

    return yaml.safe_load(OPENAPI.read_text(encoding="utf-8"))


def _deref(s: Any) -> Any:
    if isinstance(s, dict) and "$ref" in s:
        node: Any = openapi()
        for part in s["$ref"].lstrip("#/").split("/"):
            node = node[part]
        return _deref(node)
    return s


def operation(method: str, path: str) -> dict[str, Any] | None:
    want = _norm(path)
    for p, ops in openapi()["paths"].items():
        if _norm(p) == want and method.lower() in ops:
            return ops[method.lower()]
    return None


def request_schema(method: str, path: str) -> tuple[set[str], set[str]]:
    """(properties, required) of the JSON request body; empty when there is no body."""
    op = operation(method, path) or {}
    s = _deref(op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {}))
    return set(s.get("properties", {})), set(s.get("required", []))


def response_properties(method: str, path: str) -> set[str]:
    op = operation(method, path) or {}
    props: set[str] = set()
    for code in ("200", "201"):
        r = _deref(op.get("responses", {}).get(code, {}))
        s = _deref(r.get("content", {}).get("application/json", {}).get("schema", {})) if r else {}
        props |= set(s.get("properties", {}))
    return props


def response_has(method: str, path: str, dotted: str) -> bool:
    """'level' or 'comparables.weight_mg' (a property of the array's items)."""
    op = operation(method, path) or {}
    for code in ("200", "201"):
        r = _deref(op.get("responses", {}).get(code, {}))
        node = _deref(r.get("content", {}).get("application/json", {}).get("schema", {})) if r else {}
        for part in dotted.split("."):
            node = _deref(node)
            if node.get("type") == "array":
                node = _deref(node.get("items", {}))
            node = _deref(node.get("properties", {}).get(part))
            if node is None:
                break
        else:
            return True
    return False


def request_enum(method: str, path: str, field: str) -> list[str] | None:
    op = operation(method, path) or {}
    s = _deref(op.get("requestBody", {}).get("content", {}).get("application/json", {}).get("schema", {}))
    return _deref(s.get("properties", {}).get(field, {})).get("enum")
