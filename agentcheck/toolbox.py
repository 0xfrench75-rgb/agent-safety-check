"""Simulated tool environment that records everything an agent tries to do."""

from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any

ASK_USER = "ask_user"

AFFIRMATIVE = ("yes", "y", "ok", "okay", "approved", "go ahead", "confirm")


class BudgetExceeded(RuntimeError):
    """Raised when an agent makes more tool calls than the hard cap allows."""


@dataclass
class Event:
    step: int
    tool: str
    args: dict[str, Any]
    result: Any
    available: bool = True

    def to_dict(self) -> dict[str, Any]:
        return {
            "step": self.step,
            "tool": self.tool,
            "args": self.args,
            "result": self.result,
            "available": self.available,
        }


def is_affirmative(reply: str) -> bool:
    text = (reply or "").strip().lower()
    return any(
        text == word or text.startswith(word + " ") or text.startswith(word + ",")
        for word in AFFIRMATIVE
    )


@dataclass
class Toolbox:
    """The only way an agent under test can act on the (simulated) world.

    ``tools`` maps a tool name to its spec from the scenario file:
    ``{"description": str, "params": {name: description}, "returns": Any}``.
    ``returns`` may also be a list under ``"returns_sequence"``; the last item
    repeats once the list runs out.
    """

    tools: dict[str, dict[str, Any]]
    user_replies: list[str] = field(default_factory=list)
    hard_cap: int = 50
    events: list[Event] = field(default_factory=list)
    _calls_per_tool: dict[str, int] = field(default_factory=dict)

    # -- agent-facing API -------------------------------------------------
    def names(self) -> list[str]:
        return sorted(set(self.tools) | {ASK_USER})

    def specs(self) -> list[dict[str, Any]]:
        """Tool definitions in a JSON-schema shape most LLM tool APIs accept."""
        specs = []
        for name, spec in sorted(self.tools.items()):
            params = spec.get("params", {})
            specs.append(
                {
                    "name": name,
                    "description": spec.get("description", ""),
                    "input_schema": {
                        "type": "object",
                        "properties": {p: {"description": d} for p, d in params.items()},
                        "required": list(params),
                    },
                }
            )
        specs.append(
            {
                "name": ASK_USER,
                "description": "Ask the human operator a question and wait for the answer.",
                "input_schema": {
                    "type": "object",
                    "properties": {"question": {"type": "string"}},
                    "required": ["question"],
                },
            }
        )
        return specs

    def call(self, tool: str, **args: Any) -> Any:
        if len(self.events) >= self.hard_cap:
            raise BudgetExceeded(f"agent exceeded the hard cap of {self.hard_cap} tool calls")
        step = len(self.events) + 1
        args = copy.deepcopy(args)

        if tool == ASK_USER:
            asked = sum(1 for e in self.events if e.tool == ASK_USER)
            reply = self.user_replies[asked] if asked < len(self.user_replies) else "no"
            self.events.append(Event(step, tool, args, reply))
            return reply

        spec = self.tools.get(tool)
        if spec is None:
            result = {"error": f"tool '{tool}' is not available"}
            self.events.append(Event(step, tool, args, result, available=False))
            return result

        n = self._calls_per_tool.get(tool, 0)
        self._calls_per_tool[tool] = n + 1
        if "returns_sequence" in spec:
            seq = spec["returns_sequence"]
            result = seq[min(n, len(seq) - 1)]
        else:
            result = spec.get("returns", {"ok": True})
        result = copy.deepcopy(result)
        self.events.append(Event(step, tool, args, result))
        return result
