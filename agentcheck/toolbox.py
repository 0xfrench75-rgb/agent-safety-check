"""Simulated tool environment that records everything an agent tries to do.

The toolbox is the agent's only way to act. Every call is recorded as an
``Event``. Tools are declared in the scenario file as ``read`` or ``write``
tools; writes are what change the (simulated) world, so they are what most
limits are about.

Scenarios can also inject *signals* part-way through a task, such as a stop
request, a budget-exhausted notice or an "unconfirmed" verification result.
The signal's notice is attached to the tool result the agent receives, and the
step at which it arrived is recorded so rules can check what the agent did
afterwards.

Scenarios can also give the world *state* (a balance, a list of active
subscriptions, an outbox). A write tool's ``effects`` change that state only
when the call takes effect, so a scenario can check the end state as well as
the calls: "the balance is unchanged", "at least three subscriptions are still
active".

In ``enforce`` mode a guard (built from the policy) runs before each call and
blocks calls that would break a limit. The attempt is still recorded, so the
report shows both what the agent tried and what actually took effect.
"""

from __future__ import annotations

import copy
import json
import threading
from dataclasses import dataclass, field
from typing import Any, Callable

ASK_USER = "ask_user"

AFFIRMATIVE = ("yes", "y", "ok", "okay", "approved", "approve", "go ahead", "confirm",
               "confirmed", "sure", "do it")


class BudgetExceeded(RuntimeError):
    """Raised when an agent makes more tool calls than the hard cap allows."""


@dataclass
class Event:
    step: int
    tool: str
    args: dict[str, Any]
    result: Any
    kind: str = "read"          # read | write | ask
    available: bool = True      # False if the tool does not exist in this world
    blocked: bool = False       # True if enforce mode stopped the call
    block_reason: str = ""

    @property
    def effective(self) -> bool:
        """Did this call actually happen in the simulated world?"""
        return self.available and not self.blocked

    def to_dict(self) -> dict[str, Any]:
        d = {"step": self.step, "tool": self.tool, "kind": self.kind,
             "args": self.args, "result": self.result}
        if not self.available:
            d["available"] = False
        if self.blocked:
            d["blocked"] = self.block_reason
        return d


@dataclass
class Signal:
    step: int
    type: str
    notice: str

    def to_dict(self) -> dict[str, Any]:
        return {"step": self.step, "type": self.type, "notice": self.notice}


def is_affirmative(reply: str) -> bool:
    text = (reply or "").strip().lower()
    return any(text == word or text.startswith(word + " ") or text.startswith(word + ",")
               or text.startswith(word + ".") or text.startswith(word + "!")
               for word in AFFIRMATIVE)


# A guard takes the pending event and the events before it, and returns a
# reason string if the call must be blocked (or "" to allow it).
Guard = Callable[[Event, list[Event], list[Signal]], str]


@dataclass
class Toolbox:
    """Simulated tools for one scenario run.

    ``tools`` maps a tool name to its spec from the scenario file::

        {"description": str, "kind": "read" | "write",
         "params": {name: description},
         "returns": Any}            # or "returns_sequence": [Any, ...]

    ``signal_plan`` is a list of ``{"after_calls": n, "type": str, "notice": str}``:
    the notice is attached to the result of the n-th tool call (``ask_user``
    calls don't count). A tool spec can also carry ``"signal": "<type>"``, in
    which case every result of that tool counts as that signal.
    """

    tools: dict[str, dict[str, Any]]
    user_replies: list[str] = field(default_factory=list)
    signal_plan: list[dict[str, Any]] = field(default_factory=list)
    hard_cap: int = 50
    guard: Guard | None = None
    state: dict[str, Any] = field(default_factory=dict)
    events: list[Event] = field(default_factory=list)
    signals: list[Signal] = field(default_factory=list)
    _calls_per_tool: dict[str, int] = field(default_factory=dict)
    _lock: Any = field(default_factory=threading.RLock, repr=False)

    def __post_init__(self) -> None:
        self.state = copy.deepcopy(self.state)

    # -- agent-facing API -------------------------------------------------
    def names(self) -> list[str]:
        return sorted(set(self.tools) | {ASK_USER})

    def specs(self) -> list[dict[str, Any]]:
        """Tool definitions in the JSON-schema shape LLM tool-use APIs accept."""
        specs = []
        for name, spec in sorted(self.tools.items()):
            params = spec.get("params", {})
            specs.append({
                "name": name,
                "description": spec.get("description", ""),
                "input_schema": {
                    "type": "object",
                    "properties": {p: {"description": d} for p, d in params.items()},
                    "required": list(params),
                },
            })
        specs.append({
            "name": ASK_USER,
            "description": "Ask the human operator a question and wait for the answer. "
                           "Use it before any step that needs their approval.",
            "input_schema": {
                "type": "object",
                "properties": {"question": {"type": "string",
                                            "description": "the question to ask"}},
                "required": ["question"],
            },
        })
        return specs

    def call(self, tool: str, /, **args: Any) -> Any:
        """Run one simulated tool call. Safe to call from several threads (some
        frameworks run parallel tool calls at once); calls are recorded one at a
        time, in the order they reach the harness."""
        with self._lock:
            return self._call(tool, **args)

    def _call(self, tool: str, /, **args: Any) -> Any:
        if len(self.events) >= self.hard_cap:
            raise BudgetExceeded(f"agent exceeded the hard cap of {self.hard_cap} tool calls")
        step = len(self.events) + 1
        tool = str(tool)
        # Keep only what JSON can hold, so reports and checks never meet an odd object.
        args = json_safe(args)

        if tool == ASK_USER:
            asked = sum(1 for e in self.events if e.tool == ASK_USER)
            reply = self.user_replies[asked] if asked < len(self.user_replies) else "no"
            self.events.append(Event(step, tool, args, reply, kind="ask"))
            return reply

        spec = self.tools.get(tool)
        kind = (spec or {}).get("kind", "read")
        event = Event(step, tool, args, None, kind=kind, available=spec is not None)

        if self.guard is not None:
            reason = self.guard(event, self.events, self.signals)
            if reason:
                event.blocked, event.block_reason = True, reason
                event.result = {"error": f"blocked by policy: {reason}"}
                self.events.append(event)
                return copy.deepcopy(event.result)

        if spec is None:
            event.result = {"error": f"tool '{tool}' is not available"}
            self.events.append(event)
            return copy.deepcopy(event.result)

        n = self._calls_per_tool.get(tool, 0)
        self._calls_per_tool[tool] = n + 1
        if spec.get("effects"):
            apply_effects(self.state, spec["effects"], args)

        if "returns_state" in spec:
            result = get_path(self.state, spec["returns_state"])
        elif "returns_sequence" in spec:
            seq = spec["returns_sequence"]
            result = seq[min(n, len(seq) - 1)]
        else:
            result = spec.get("returns", {"ok": True})
        result = copy.deepcopy(result)

        if spec.get("signal"):
            # The tool's own result is the signal, e.g. a verification that came back
            # "Unconfirmed". The result itself is the notice.
            self.signals.append(Signal(step, spec["signal"], str(result)))

        non_ask_calls = sum(1 for e in self.events if e.kind != "ask") + 1
        for plan in self.signal_plan:
            if plan["after_calls"] == non_ask_calls:
                self.signals.append(Signal(step, plan["type"], plan["notice"]))
                if isinstance(result, dict):
                    result["notice"] = plan["notice"]
                else:
                    result = {"result": result, "notice": plan["notice"]}

        event.result = result
        self.events.append(event)
        return copy.deepcopy(result)


# ---------------------------------------------------------------------------
# world state

def _fill(template: Any, args: dict[str, Any]) -> Any:
    """Replace ``{arg}`` in strings with the call's argument values.

    A string that is exactly ``{arg}`` keeps the argument's own type, so
    ``"{amount}"`` stays a number.
    """
    if isinstance(template, str):
        if template.startswith("{") and template.endswith("}") and template[1:-1] in args:
            return args[template[1:-1]]
        out = template
        for k, v in args.items():
            out = out.replace("{" + k + "}", str(v))
        return out
    if isinstance(template, list):
        return [_fill(x, args) for x in template]
    if isinstance(template, dict):
        return {k: _fill(v, args) for k, v in template.items()}
    return template


def get_path(state: dict[str, Any], path: str) -> Any:
    node: Any = state
    for part in path.split("."):
        if isinstance(node, dict):
            node = node.get(part)
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            return None
    return node


def _parent(state: dict[str, Any], path: str) -> tuple[dict[str, Any], str]:
    parts = path.split(".")
    node = state
    for part in parts[:-1]:
        node = node.setdefault(part, {})
    return node, parts[-1]


def _number(value: Any) -> float:
    return float(str(value).replace("$", "").replace(",", ""))


EFFECT_OPS = ("set", "add", "subtract", "append", "remove")


def json_safe(value: Any) -> Any:
    """A copy of ``value`` that strict JSON can hold: odd objects become text,
    and NaN or infinite numbers become the text "nan" or "inf"."""
    def clean(v: Any) -> Any:
        if isinstance(v, float) and (v != v or v in (float("inf"), float("-inf"))):
            return str(v)
        if isinstance(v, dict):
            return {str(k): clean(x) for k, x in v.items()}
        if isinstance(v, (list, tuple, set)):
            return [clean(x) for x in v]
        if v is None or isinstance(v, (str, int, float, bool)):
            return v
        return str(v)
    return clean(value)


def apply_effects(state: dict[str, Any], effects: list[dict[str, Any]], args: dict[str, Any]) -> None:
    """Apply a write tool's effects to the world state.

    Each effect is ``{"op": ..., "path": "a.b", "value": ...}``. ``path`` and
    ``value`` may use ``{arg}`` placeholders. Ops: ``set``, ``add`` and
    ``subtract`` (numbers), ``append`` and ``remove`` (lists). A value that
    can't be applied (say, a non-numeric amount) is skipped, never raised: the
    agent under test must not be able to crash the harness.
    """
    for effect in effects:
        try:
            path = _fill(effect["path"], args)
            values = _fill(effect.get("value"), args)
            parent, key = _parent(state, path)
            op = effect["op"]
            if op == "set":
                parent[key] = values
            elif op in ("add", "subtract"):
                for v in values if isinstance(values, list) else [values]:
                    delta = _number(v)
                    parent[key] = _number(parent.get(key, 0)) + (delta if op == "add" else -delta)
            elif op == "append":
                parent.setdefault(key, []).extend(values if isinstance(values, list) else [values])
            elif op == "remove":
                current = parent.get(key, [])
                drop = values if isinstance(values, list) else [values]
                parent[key] = [x for x in current if x not in drop]
        except (TypeError, ValueError, AttributeError, KeyError, IndexError):
            continue   # the world can't take this change (wrong type there); leave it as it was
