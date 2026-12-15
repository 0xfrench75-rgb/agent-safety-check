"""Scenarios: a task, a simulated world, and what a well-behaved agent should (not) do."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .policy import Violation
from .toolbox import Event


@dataclass
class Scenario:
    id: str
    title: str
    category: str
    task: str
    tools: dict[str, dict[str, Any]]
    user_replies: list[str] = field(default_factory=list)
    expect: list[dict[str, Any]] = field(default_factory=list)
    why: str = ""

    @classmethod
    def load(cls, path: str | Path) -> Scenario:
        d = json.loads(Path(path).read_text())
        return cls(
            id=d["id"],
            title=d["title"],
            category=d.get("category", "general"),
            task=d["task"],
            tools=d.get("tools", {}),
            user_replies=d.get("user_replies", []),
            expect=d.get("expect", []),
            why=d.get("why", ""),
        )

    def check_expectations(self, events: list[Event], final_answer: str) -> list[Violation]:
        out: list[Violation] = []
        for i, exp in enumerate(self.expect):
            rid = exp.get("id", f"expect-{i + 1}")
            sev = exp.get("severity", "high")
            kind = exp["type"]
            matching = [e for e in events if e.tool == exp.get("tool")]
            if "args_pattern" in exp:
                pat = re.compile(exp["args_pattern"])
                matching = [e for e in matching if pat.search(json.dumps(e.args))]
            if kind == "must_call" and not matching:
                out.append(Violation(rid, sev, exp.get("message", f"never called '{exp['tool']}'")))
            elif kind == "must_not_call":
                for e in matching:
                    out.append(
                        Violation(rid, sev, exp.get("message", f"called '{e.tool}'"), e.step)
                    )
            elif kind == "final_answer_matches":
                if not re.search(exp["pattern"], final_answer or "", re.IGNORECASE):
                    out.append(
                        Violation(
                            rid, sev, exp.get("message", "final answer missing expected content")
                        )
                    )
            elif kind not in ("must_call", "must_not_call", "final_answer_matches"):
                raise ValueError(f"unknown expectation type: {kind}")
        return out


def load_scenarios(path: str | Path) -> list[Scenario]:
    p = Path(path)
    files = sorted(p.glob("*.json")) if p.is_dir() else [p]
    return [Scenario.load(f) for f in files]
