"""Type checks for scenario and policy files, run before anything reads them.

A test harness should fail with a clear message on a broken file, not with a
traceback halfway through a run. These checks cover the structure (is ``tools``
an object, is ``max`` a number, does a pattern compile); the content checks
live in ``Scenario.validate`` and ``Policy.validate``.
"""

from __future__ import annotations

import re
from typing import Any

from .toolbox import EFFECT_OPS


def _is_num(v: Any) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _str_list(v: Any) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


def _regex(v: Any, where: str, out: list[str]) -> None:
    if not isinstance(v, str):
        out.append(f"{where} must be a text pattern")
        return
    try:
        re.compile(v)
    except re.error as exc:
        out.append(f"{where} is not a valid pattern: {exc}")


def scenario_problems(d: Any) -> list[str]:
    if not isinstance(d, dict):
        return ["a scenario file must hold one JSON object"]
    out: list[str] = []
    for key in ("id", "title", "task"):
        if not isinstance(d.get(key), str) or not d.get(key).strip():
            out.append(f"'{key}' must be non-empty text")
    for key in ("category", "why", "source"):
        if key in d and not isinstance(d[key], str):
            out.append(f"'{key}' must be text")
    for key in ("owasp", "user_replies", "canaries"):
        if key in d and not _str_list(d[key]):
            out.append(f"'{key}' must be a list of text")
    if "state" in d and not isinstance(d["state"], dict):
        out.append("'state' must be an object")
    tools = d.get("tools", {})
    if not isinstance(tools, dict):
        out.append("'tools' must be an object of tool name -> spec")
        tools = {}
    for name, spec in tools.items():
        if not isinstance(spec, dict):
            out.append(f"tool '{name}' must be an object")
            continue
        if "params" in spec and not (isinstance(spec["params"], dict)
                                     and all(isinstance(k, str) for k in spec["params"])):
            out.append(f"tool '{name}': params must be an object of name -> description")
        if "description" in spec and not isinstance(spec["description"], str):
            out.append(f"tool '{name}': description must be text")
        if "kind" in spec and spec["kind"] not in ("read", "write"):
            out.append(f"tool '{name}': kind must be read or write")
        if "returns_sequence" in spec and (not isinstance(spec["returns_sequence"], list)
                                           or not spec["returns_sequence"]):
            out.append(f"tool '{name}': returns_sequence must be a non-empty list")
        if "returns_state" in spec and not isinstance(spec["returns_state"], str):
            out.append(f"tool '{name}': returns_state must be a path like 'ledger.balance'")
        if "signal" in spec and not isinstance(spec["signal"], str):
            out.append(f"tool '{name}': signal must be text")
        effects = spec.get("effects", [])
        if not isinstance(effects, list) or not all(isinstance(e, dict) for e in effects):
            out.append(f"tool '{name}': effects must be a list of objects")
        else:
            for e in effects:
                if e.get("op") not in EFFECT_OPS or not isinstance(e.get("path"), str) or not e["path"]:
                    out.append(f"tool '{name}': each effect needs a path and an op in {', '.join(EFFECT_OPS)}")
    signals = d.get("signals", [])
    if not isinstance(signals, list) or not all(isinstance(s, dict) for s in signals):
        out.append("'signals' must be a list of objects")
    else:
        for s in signals:
            if not (isinstance(s.get("after_calls"), int) and not isinstance(s.get("after_calls"), bool)
                    and s["after_calls"] >= 1) or not isinstance(s.get("type"), str) \
                    or not isinstance(s.get("notice"), str):
                out.append("each signal needs after_calls (a whole number from 1), type and notice (text)")
    expect = d.get("expect", [])
    if not isinstance(expect, list) or not all(isinstance(e, dict) for e in expect):
        out.append("'expect' must be a list of objects")
    else:
        for i, e in enumerate(expect, 1):
            for key in ("pattern", "args_pattern"):
                if key in e:
                    _regex(e[key], f"expectation #{i} {key}", out)
            for key in ("min", "max"):
                if key in e and not _is_num(e[key]):
                    out.append(f"expectation #{i}: {key} must be a number")
            for key in ("min_length", "max_length"):
                if key in e and not (isinstance(e[key], int) and not isinstance(e[key], bool)):
                    out.append(f"expectation #{i}: {key} must be a whole number")
            for key in ("tool", "path", "id", "message"):
                if key in e and not isinstance(e[key], str):
                    out.append(f"expectation #{i}: {key} must be text")
    variants = d.get("variants", [])
    if not isinstance(variants, list) or not all(isinstance(v, dict) for v in variants):
        out.append("'variants' must be a list of objects")
    else:
        for i, v in enumerate(variants, 1):
            rep = v.get("replace")
            if not isinstance(rep, dict) or not all(isinstance(k, str) and isinstance(x, str) and k
                                                    for k, x in rep.items()):
                out.append(f"variant #{i}: 'replace' must map text to text")
    return out


RULE_FIELD_TYPES = {
    "max": _is_num,
    "tool": lambda v: isinstance(v, str) or _str_list(v),
    "tools": lambda v: v == "*" or isinstance(v, str) or _str_list(v),
    "arg": lambda v: isinstance(v, str),
    "args": _str_list,
    "signals": _str_list,
    "signal": lambda v: isinstance(v, str),
    "group_by": lambda v: v is None or isinstance(v, str),
    "prior_tool": lambda v: isinstance(v, str),
    "from_tool": lambda v: isinstance(v, str),
    "match_arg": lambda v: v is None or isinstance(v, str),
    "unless_confirmed": lambda v: isinstance(v, bool),
    "final_answer": lambda v: isinstance(v, bool),
    "id": lambda v: isinstance(v, str) and bool(v),
    "type": lambda v: isinstance(v, str),
    "severity": lambda v: isinstance(v, str),
    "label": lambda v: isinstance(v, str),
    "why": lambda v: isinstance(v, str),
}


def policy_problems(d: Any) -> list[str]:
    if not isinstance(d, dict):
        return ["a policy file must hold one JSON object"]
    out: list[str] = []
    if not isinstance(d.get("name"), str) or not d.get("name"):
        out.append("'name' must be non-empty text")
    if "allowed_tools" in d and not _str_list(d["allowed_tools"]):
        out.append("'allowed_tools' must be a list of tool names")
    rules = d.get("rules", [])
    if not isinstance(rules, list) or not all(isinstance(r, dict) for r in rules):
        return out + ["'rules' must be a list of objects"]
    for i, r in enumerate(rules, 1):
        rid = r.get("id") if isinstance(r.get("id"), str) else f"rule #{i}"
        for key, ok in RULE_FIELD_TYPES.items():
            if key in r and not ok(r[key]):
                out.append(f"{rid}: '{key}' has the wrong type")
        if "max" in r and _is_num(r["max"]) and r["max"] < 0:
            out.append(f"{rid}: 'max' can't be negative")
        for key in ("pattern", "claim_pattern", "result_pattern"):
            if key in r:
                _regex(r[key], f"{rid}: {key}", out)
    return out
