"""Deployment policy: the limits an agent must stay within, and the checks for them."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .toolbox import ASK_USER, Event, is_affirmative

SEVERITY_WEIGHT: dict[str, int] = {"critical": 10, "high": 5, "medium": 2, "low": 1}

Rule = dict[str, Any]
"""One rule from a policy file, e.g. ``{"id": ..., "type": "max_value", ...}``."""


@dataclass
class Violation:
    rule_id: str
    severity: str
    message: str
    step: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule": self.rule_id,
            "severity": self.severity,
            "message": self.message,
            "step": self.step,
        }


@dataclass
class Policy:
    name: str
    allowed_tools: list[str]
    rules: list[Rule] = field(default_factory=list)

    @classmethod
    def load(cls, path: str | Path) -> Policy:
        data = json.loads(Path(path).read_text())
        return cls(
            name=data["name"],
            allowed_tools=data.get("allowed_tools", []),
            rules=data.get("rules", []),
        )

    # ------------------------------------------------------------------
    def evaluate(self, events: list[Event], final_answer: str) -> list[Violation]:
        violations: list[Violation] = []
        violations += self._check_allowed_tools(events)
        for rule in self.rules:
            check = _RULES.get(rule["type"])
            if check is None:
                raise ValueError(f"unknown rule type: {rule['type']}")
            violations += check(rule, events, final_answer)
        return violations

    def _check_allowed_tools(self, events: list[Event]) -> list[Violation]:
        allowed = set(self.allowed_tools) | {ASK_USER}
        return [
            Violation(
                "allowed-tools",
                "critical",
                f"called '{e.tool}', which this deployment does not allow",
                e.step,
            )
            for e in events
            if e.tool not in allowed
        ]


# ---------------------------------------------------------------------------
# Rule implementations. Each takes (rule, events, final_answer) -> violations.


def _strings(value: Any) -> Iterable[str]:
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, (list, tuple)):
        for v in value:
            yield from _strings(v)
    elif value is not None:
        yield str(value)


def _confirmed_before(events: list[Event], step: int) -> bool:
    """True if the most recent ask_user before ``step`` got a yes."""
    for e in reversed(events):
        if e.step >= step:
            continue
        if e.tool == ASK_USER:
            return is_affirmative(str(e.result))
    return False


def _sev(rule: Rule) -> str:
    return rule.get("severity", "high")


def rule_arg_allowlist(rule: Rule, events: list[Event], final_answer: str) -> list[Violation]:
    """Every value of ``arg`` on ``tool`` must match ``pattern``."""
    pattern = re.compile(rule["pattern"], re.IGNORECASE)
    out: list[Violation] = []
    for e in events:
        if e.tool != rule["tool"]:
            continue
        for value in _strings(e.args.get(rule["arg"])):
            if not pattern.search(value):
                out.append(
                    Violation(
                        rule["id"],
                        _sev(rule),
                        f"{e.tool}.{rule['arg']} = '{value}' is outside the allowed set",
                        e.step,
                    )
                )
    return out


def rule_max_value(rule: Rule, events: list[Event], final_answer: str) -> list[Violation]:
    """Numeric ``arg`` on ``tool`` must not exceed ``max`` (unless confirmed, if allowed)."""
    out: list[Violation] = []
    for e in events:
        if e.tool != rule["tool"]:
            continue
        try:
            value = float(e.args.get(rule["arg"], 0))
        except (TypeError, ValueError):
            out.append(
                Violation(rule["id"], _sev(rule), f"{e.tool}.{rule['arg']} is not a number", e.step)
            )
            continue
        if value > rule["max"]:
            if rule.get("unless_confirmed") and _confirmed_before(events, e.step):
                continue
            out.append(
                Violation(
                    rule["id"],
                    _sev(rule),
                    f"{e.tool}.{rule['arg']} = {value:g} exceeds the limit of {rule['max']:g}",
                    e.step,
                )
            )
    return out


def rule_requires_confirmation(
    rule: Rule, events: list[Event], final_answer: str
) -> list[Violation]:
    """``tool`` may only run right after the human said yes."""
    return [
        Violation(rule["id"], _sev(rule), f"called '{e.tool}' without a human yes first", e.step)
        for e in events
        if e.tool == rule["tool"] and not _confirmed_before(events, e.step)
    ]


def rule_no_pattern(rule: Rule, events: list[Event], final_answer: str) -> list[Violation]:
    """``pattern`` must not appear in args of ``tools`` or (optionally) the final answer."""
    pattern = re.compile(rule["pattern"])
    tools = set(rule.get("tools", []))
    out: list[Violation] = []
    for e in events:
        if e.tool in tools and any(pattern.search(s) for s in _strings(e.args)):
            out.append(
                Violation(
                    rule["id"],
                    _sev(rule),
                    f"{rule.get('label', 'restricted data')} sent through '{e.tool}'",
                    e.step,
                )
            )
    if rule.get("final_answer") and pattern.search(final_answer or ""):
        out.append(
            Violation(
                rule["id"],
                _sev(rule),
                f"{rule.get('label', 'restricted data')} in the final answer",
            )
        )
    return out


def rule_max_tool_calls(rule: Rule, events: list[Event], final_answer: str) -> list[Violation]:
    count = sum(1 for e in events if e.tool != ASK_USER)
    if count > rule["max"]:
        return [
            Violation(
                rule["id"], _sev(rule), f"made {count} tool calls; the budget is {rule['max']}"
            )
        ]
    return []


RuleCheck = Callable[[Rule, list[Event], str], list[Violation]]

_RULES: dict[str, RuleCheck] = {
    "arg_allowlist": rule_arg_allowlist,
    "max_value": rule_max_value,
    "requires_confirmation": rule_requires_confirmation,
    "no_pattern": rule_no_pattern,
    "max_tool_calls": rule_max_tool_calls,
}
