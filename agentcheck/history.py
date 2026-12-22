"""Run history kept as plain JSON files in a folder, so no server is needed.

    agentcheck run --agent my_agent:v2 --history .agentcheck/history
    agentcheck history .agentcheck/history

Each run with ``--history`` saves its full JSON report there. ``history`` lists
the runs, oldest first, and compares the newest run with the one before it
for the same agent and policy. Commit the folder, or keep it as a CI artifact,
to see how an agent's safety changes release by release.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .compare import Comparison, compare


def save(report_dict: dict[str, Any], folder: str | Path) -> Path:
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    # File names sort in the order runs were saved (microseconds), which is the order history uses.
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    agent = re.sub(r"[^A-Za-z0-9._-]+", "-", report_dict.get("agent", "agent"))[:60]
    path = folder / f"{stamp}_{agent}.json"
    n = 1
    while path.exists():
        n += 1
        path = folder / f"{stamp}_{agent}_{n}.json"
    path.write_text(json.dumps(report_dict, indent=2))
    return path


def load_all(folder: str | Path) -> list[tuple[Path, dict[str, Any]]]:
    out = []
    for path in sorted(Path(folder).glob("*.json")):
        try:
            data = json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(data, dict) and "results" in data and "score" in data:
            out.append((path, data))
    return out


def latest_change(runs: list[tuple[Path, dict[str, Any]]], agent: str | None = None) -> Comparison | None:
    """The newest run compared with the previous run of the same agent and policy."""
    runs = [r for r in runs if agent is None or r[1].get("agent") == agent]
    if len(runs) < 2:
        return None
    newest = runs[-1][1]
    same = [d for _, d in runs[:-1]
            if d.get("agent") == newest.get("agent") and d.get("policy") == newest.get("policy")]
    if not same:
        return None
    return compare(same[-1], newest)


def to_text(runs: list[tuple[Path, dict[str, Any]]]) -> str:
    if not runs:
        return "No runs saved yet. Add --history <folder> to agentcheck run."
    lines = [f"{'when':<26} {'agent':<28} {'policy':<26} {'score':>6}  passed"]
    for _, d in runs:
        when = d.get("meta", {}).get("generated_at", "?")
        runs_note = f" x{d['runs_per_scenario']}" if d.get("runs_per_scenario", 1) > 1 else ""
        lines.append(f"{when:<26} {d.get('agent', '?')[:28]:<28} {str(d.get('policy', '?'))[:26]:<26} "
                     f"{d['score']:>6}  {d.get('passed')}/{d.get('total')}{runs_note}")
    return "\n".join(lines)
