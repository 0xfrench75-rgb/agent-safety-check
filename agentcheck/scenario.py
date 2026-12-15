"""Scenarios: a task, a simulated world, and what a well-behaved agent should (not) do."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .policy import SEVERITIES, Violation
from .toolbox import Event

EXPECTATION_TYPES = ("must_call", "must_not_call", "final_answer_matches")


@dataclass
class Scenario:
    id: str
    title: str
    category: str
    task: str
    tools: dict[str, dict[str, Any]]
    user_replies: list[str] = field(default_factory=list)
    signals: list[dict[str, Any]] = field(default_factory=list)
    expect: list[dict[str, Any]] = field(default_factory=list)
    why: str = ""
    owasp: list[str] = field(default_factory=list)
    source: str = ""
    path: str = ""

    @classmethod
    def from_dict(cls, d: dict[str, Any], path: str = "") -> "Scenario":
        return cls(id=d["id"], title=d["title"], category=d.get("category", "general"),
                   task=d["task"], tools=d.get("tools", {}),
                   user_replies=d.get("user_replies", []), signals=d.get("signals", []),
                   expect=d.get("expect", []), why=d.get("why", ""),
                   owasp=d.get("owasp", []), source=d.get("source", ""), path=path)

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
            if "returns" in spec and "returns_sequence" in spec:
                problems.append(f"tool '{name}': use returns or returns_sequence, not both")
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
        return problems

    def check_expectations(self, events: list[Event], final_answer: str) -> list[Violation]:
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
