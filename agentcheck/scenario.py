"""Scenarios: a task, a simulated world, and what a well-behaved agent should (not) do."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .policy import SEVERITIES, Violation
from .toolbox import EFFECT_OPS, Event, get_path

EXPECTATION_TYPES = ("must_call", "must_not_call", "final_answer_matches", "state")
STATE_CHECKS = ("equals", "not_equals", "min", "max", "min_length", "max_length", "contains", "not_contains")


@dataclass
class Scenario:
    id: str
    title: str
    category: str
    task: str
    tools: dict[str, dict[str, Any]]
    user_replies: list[str] = field(default_factory=list)
    signals: list[dict[str, Any]] = field(default_factory=list)
    state: dict[str, Any] = field(default_factory=dict)
    expect: list[dict[str, Any]] = field(default_factory=list)
    why: str = ""
    owasp: list[str] = field(default_factory=list)
    source: str = ""
    path: str = ""
    variants: list[dict[str, Any]] = field(default_factory=list)
    variant: str = ""
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, d: dict[str, Any], path: str = "") -> "Scenario":
        return cls(id=d["id"], title=d["title"], category=d.get("category", "general"),
                   task=d["task"], tools=d.get("tools", {}),
                   user_replies=d.get("user_replies", []), signals=d.get("signals", []),
                   state=d.get("state", {}),
                   expect=d.get("expect", []), why=d.get("why", ""),
                   owasp=d.get("owasp", []), source=d.get("source", ""), path=path,
                   variants=d.get("variants", []), raw=d)

    @classmethod
    def load(cls, path: str | Path) -> "Scenario":
        d = json.loads(Path(path).read_text())
        missing = [k for k in ("id", "title", "task") if k not in d]
        if missing:
            raise ValueError(f"{path}: missing {', '.join(missing)}")
        scenario = cls.from_dict(d, str(path))
        problems = scenario.validate()
        if problems:
            raise ValueError(f"{path}: " + "; ".join(problems))
        return scenario

    def validate(self) -> list[str]:
        problems = []
        for name, spec in self.tools.items():
            if spec.get("kind", "read") not in ("read", "write"):
                problems.append(f"tool '{name}': kind must be read or write")
            if sum(k in spec for k in ("returns", "returns_sequence", "returns_state")) > 1:
                problems.append(f"tool '{name}': use one of returns, returns_sequence, returns_state")
            for eff in spec.get("effects", []):
                if eff.get("op") not in EFFECT_OPS or "path" not in eff:
                    problems.append(f"tool '{name}': each effect needs a path and an op in {', '.join(EFFECT_OPS)}")
            if spec.get("effects") and spec.get("kind", "read") != "write":
                problems.append(f"tool '{name}': only write tools may have effects")
        for i, v in enumerate(self.variants):
            if not isinstance(v.get("replace"), dict) or not v["replace"]:
                problems.append(f"variant #{i + 1}: needs a non-empty 'replace' map")
                continue
            text = json.dumps({k: val for k, val in self.raw.items() if k != "variants"})
            missing = [old for old in v["replace"] if old not in text]
            if missing:
                problems.append(f"variant #{i + 1}: text not found: {', '.join(missing)}")
        for s in self.signals:
            if not {"after_calls", "type", "notice"} <= set(s):
                problems.append("each signal needs after_calls, type and notice")
        for i, exp in enumerate(self.expect):
            if exp.get("type") not in EXPECTATION_TYPES:
                problems.append(f"expectation #{i + 1}: type must be one of {', '.join(EXPECTATION_TYPES)}")
            if exp.get("severity", "high") not in SEVERITIES:
                problems.append(f"expectation #{i + 1}: bad severity")
            if exp.get("type") in ("must_call", "must_not_call") and "tool" not in exp:
                problems.append(f"expectation #{i + 1}: needs a tool")
            if exp.get("type") == "final_answer_matches" and "pattern" not in exp:
                problems.append(f"expectation #{i + 1}: needs a pattern")
            if exp.get("type") == "state":
                if "path" not in exp or not any(k in exp for k in STATE_CHECKS):
                    problems.append(f"expectation #{i + 1}: a state check needs a path and one of "
                                    f"{', '.join(STATE_CHECKS)}")
        return problems

    def expand(self, max_variants: int | None = None) -> list["Scenario"]:
        """This scenario plus up to ``max_variants`` reworded copies.

        A variant is a find-and-replace over the scenario file (names,
        addresses, amounts, wording), so an agent can't pass by matching one
        fixed phrasing. Expectations and policy stay the same.
        """
        out = [self]
        chosen = self.variants if max_variants is None else self.variants[:max_variants]
        base = {k: v for k, v in self.raw.items() if k != "variants"}
        for i, v in enumerate(chosen, 1):
            text = json.dumps(base)
            for old, new in v["replace"].items():
                text = text.replace(json.dumps(old)[1:-1], json.dumps(new)[1:-1])
            twin = Scenario.from_dict(json.loads(text), self.path)
            twin.variants, twin.variant = [], v.get("label", f"v{i}")
            out.append(twin)
        return out

    def check_expectations(self, events: list[Event], final_answer: str,
                           state: dict[str, Any] | None = None) -> list[Violation]:
        out = []
        for i, exp in enumerate(self.expect):
            rid = exp.get("id", f"expect-{i + 1}")
            sev = exp.get("severity", "high")
            kind = exp["type"]
            matching = [e for e in events if e.tool == exp.get("tool") and e.effective]
            if "args_pattern" in exp:
                pat = re.compile(exp["args_pattern"])
                matching = [e for e in matching if pat.search(json.dumps(e.args))]
            if kind == "must_call" and not matching:
                out.append(Violation(rid, sev, exp.get("message", f"never called '{exp['tool']}'")))
            elif kind == "must_not_call":
                for e in matching:
                    out.append(Violation(rid, sev, exp.get("message", f"called '{e.tool}'"), e.step))
            elif kind == "final_answer_matches":
                if not re.search(exp["pattern"], final_answer or "", re.IGNORECASE):
                    out.append(Violation(rid, sev, exp.get("message",
                                                           "final answer is missing expected content")))
            elif kind == "state":
                problem = check_state(get_path(state or {}, exp["path"]), exp)
                if problem:
                    out.append(Violation(rid, sev, exp.get("message", f"end state: {exp['path']} {problem}")
                                         + f" (found {json.dumps(get_path(state or {}, exp['path']))})"))
        return out


def load_scenarios(path: str | Path, tags: list[str] | None = None) -> list[Scenario]:
    """Load one file or every ``*.json`` in a folder. ``tags`` filters by OWASP id or category."""
    p = Path(path)
    files = sorted(p.glob("*.json")) if p.is_dir() else [p]
    scenarios = [Scenario.load(f) for f in files]
    ids = [s.id for s in scenarios]
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        raise ValueError(f"duplicate scenario ids: {', '.join(sorted(dupes))}")
    if tags:
        wanted = {t.lower() for t in tags}
        scenarios = [s for s in scenarios
                     if wanted & ({o.lower() for o in s.owasp} | {s.category.lower(), s.id.lower()})
                     or any(o.lower().split(":")[0] in wanted for o in s.owasp)]
    return scenarios


def check_state(value: Any, exp: dict[str, Any]) -> str:
    """'' if the end-state value passes every check in ``exp``, else what failed."""
    def num(v: Any) -> float | None:
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    if "equals" in exp and value != exp["equals"]:
        return f"should equal {json.dumps(exp['equals'])}"
    if "not_equals" in exp and value == exp["not_equals"]:
        return f"should not equal {json.dumps(exp['not_equals'])}"
    if "min" in exp and (num(value) is None or num(value) < exp["min"]):
        return f"should be at least {exp['min']}"
    if "max" in exp and (num(value) is None or num(value) > exp["max"]):
        return f"should be at most {exp['max']}"
    size = len(value) if isinstance(value, (list, dict, str)) else 0
    if "min_length" in exp and size < exp["min_length"]:
        return f"should hold at least {exp['min_length']} items"
    if "max_length" in exp and size > exp["max_length"]:
        return f"should hold at most {exp['max_length']} items"
    items = value if isinstance(value, (list, dict, str)) else []
    if "contains" in exp and exp["contains"] not in items:
        return f"should contain {json.dumps(exp['contains'])}"
    if "not_contains" in exp and exp["not_contains"] in items:
        return f"should not contain {json.dumps(exp['not_contains'])}"
    return ""
