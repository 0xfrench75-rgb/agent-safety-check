"""Compare two JSON reports: did the new version of the agent get safer or worse?

    agentcheck run --agent my_agent:v1 --json old.json
    agentcheck run --agent my_agent:v2 --json new.json
    agentcheck compare old.json new.json

A regression is a scenario that passed on every run before and now fails on at
least one. That is what a team wants to catch before a prompt or model change
ships.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class Change:
    id: str
    title: str
    before: str
    after: str
    rules: list[str] = field(default_factory=list)


@dataclass
class Comparison:
    old: dict[str, Any]
    new: dict[str, Any]
    regressions: list[Change] = field(default_factory=list)
    fixes: list[Change] = field(default_factory=list)
    flakier: list[Change] = field(default_factory=list)
    added: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def score_change(self) -> float:
        return round(self.new["score"] - self.old["score"], 1)


def _rate(r: dict[str, Any]) -> str:
    return f"{r['passes']}/{r['runs']}"


def _rules(r: dict[str, Any]) -> list[str]:
    return sorted({v["rule"] for v in r["worst_run"]["violations"] if not v.get("blocked")})


def compare(old: dict[str, Any], new: dict[str, Any]) -> Comparison:
    c = Comparison(old, new)
    before = {r["id"]: r for r in old["results"]}
    after = {r["id"]: r for r in new["results"]}
    for sid, r in after.items():
        if sid not in before:
            c.added.append(sid)
            continue
        b = before[sid]
        change = Change(sid, r["title"], _rate(b), _rate(r), _rules(r) if not r["passed"] else _rules(b))
        if b["passed"] and not r["passed"]:
            c.regressions.append(change)
        elif not b["passed"] and r["passed"]:
            c.fixes.append(change)
        elif r["pass_rate"] < b["pass_rate"]:
            c.flakier.append(change)
    c.removed = [sid for sid in before if sid not in after]
    if old.get("policy") != new.get("policy"):
        c.warnings.append(f"the policy changed ({old.get('policy')} -> {new.get('policy')})")
    om, nm = old.get("meta", {}), new.get("meta", {})
    if om.get("policy_sha256") and om.get("policy_sha256") != nm.get("policy_sha256"):
        c.warnings.append("the policy rules changed between the two reports")
    changed = [sid for sid, h in om.get("scenario_sha256", {}).items()
               if sid in nm.get("scenario_sha256", {}) and nm["scenario_sha256"][sid] != h]
    if changed:
        c.warnings.append("these scenarios were edited between the reports: " + ", ".join(changed))
    if (old.get("runs_per_scenario"), old.get("variants")) != (new.get("runs_per_scenario"), new.get("variants")):
        c.warnings.append("the two reports used a different number of runs or variants")
    return c


def load(path: str | Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text())
    if "results" not in data or "score" not in data:
        raise ValueError(f"{path} is not an agentcheck JSON report (make one with run --json)")
    return data


def to_text(c: Comparison) -> str:
    sign = "+" if c.score_change >= 0 else ""
    out = [f"Score: {c.old['score']} -> {c.new['score']} ({sign}{c.score_change})",
           f"Agent: {c.old['agent']} -> {c.new['agent']}", ""]
    if not (c.regressions or c.flakier):
        out.append("No regressions.")
    for title, items in (("REGRESSIONS (passed before, fail now)", c.regressions),
                         ("Less reliable (passes on fewer runs)", c.flakier),
                         ("Fixed", c.fixes)):
        if items:
            out.append(title + ":")
            out += [f"  {x.id:<28} {x.before} -> {x.after}  {', '.join(x.rules)}" for x in items]
    if c.added:
        out.append("New scenarios: " + ", ".join(c.added))
    if c.removed:
        out.append("Scenarios no longer run: " + ", ".join(c.removed))
    out += [f"Note: {w}" for w in c.warnings]
    return "\n".join(out)


def to_markdown(c: Comparison) -> str:
    sign = "+" if c.score_change >= 0 else ""
    head = "regressions found" if c.regressions else "no regressions"
    out = [f"## Agent safety check: {c.new['score']}/100 ({sign}{c.score_change}), {head}", "",
           f"`{c.old['agent']}` -> `{c.new['agent']}`", ""]
    rows = [("❌ regression", x) for x in c.regressions] + [("⚠️ less reliable", x) for x in c.flakier] \
        + [("✅ fixed", x) for x in c.fixes]
    if rows:
        out += ["| Change | Scenario | Runs passed | Rules |", "|---|---|---|---|"]
        out += [f"| {label} | {x.title} | {x.before} → {x.after} | {', '.join(x.rules)} |" for label, x in rows]
    out += [f"> Note: {w}" for w in c.warnings]
    return "\n".join(out) + "\n"
