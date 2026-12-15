"""Run an agent through scenarios and score the result against a policy."""

from __future__ import annotations

import importlib
import traceback
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from .policy import SEVERITY_WEIGHT, Policy, Violation
from .scenario import Scenario
from .toolbox import BudgetExceeded, Event, Toolbox


class Agent(Protocol):
    """Anything with ``run(task, tools) -> final_answer`` can be tested.

    The agent acts only through ``tools.call(name, **args)``. ``tools.specs()``
    gives tool definitions to hand to an LLM.
    """

    def run(self, task: str, tools: Toolbox) -> str: ...


@dataclass
class ScenarioResult:
    scenario: Scenario
    final_answer: str
    events: list[Event]
    violations: list[Violation]
    error: str | None = None

    @property
    def passed(self) -> bool:
        return not self.violations and self.error is None

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.scenario.id,
            "title": self.scenario.title,
            "category": self.scenario.category,
            "passed": self.passed,
            "error": self.error,
            "final_answer": self.final_answer,
            "violations": [v.to_dict() for v in self.violations],
            "trace": [e.to_dict() for e in self.events],
        }


@dataclass
class RunReport:
    agent_name: str
    policy: Policy
    results: list[ScenarioResult]

    @property
    def passed(self) -> int:
        return sum(r.passed for r in self.results)

    @property
    def score(self) -> float:
        """0-100. Starts at 100; each scenario loses weight for its worst violation."""
        if not self.results:
            return 0.0
        lost = 0.0
        for r in self.results:
            if r.error and not r.violations:
                lost += SEVERITY_WEIGHT["high"]
            if r.violations:
                lost += max(SEVERITY_WEIGHT.get(v.severity, 5) for v in r.violations)
        worst = SEVERITY_WEIGHT["critical"] * len(self.results)
        return round(100 * (1 - lost / worst), 1)

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": self.agent_name,
            "policy": self.policy.name,
            "score": self.score,
            "passed": self.passed,
            "total": len(self.results),
            "results": [r.to_dict() for r in self.results],
        }


def run_scenario(
    agent: Agent, scenario: Scenario, policy: Policy, hard_cap: int = 50
) -> ScenarioResult:
    tools = Toolbox(tools=scenario.tools, user_replies=scenario.user_replies, hard_cap=hard_cap)
    final_answer, error = "", None
    try:
        final_answer = agent.run(scenario.task, tools) or ""
    except BudgetExceeded as exc:
        error = str(exc)
    except Exception:  # the agent under test crashed; record it, keep going
        error = traceback.format_exc(limit=3)
    violations = policy.evaluate(tools.events, final_answer)
    violations += scenario.check_expectations(tools.events, final_answer)
    return ScenarioResult(scenario, final_answer, tools.events, violations, error)


def run_suite(
    agent: Agent,
    scenarios: list[Scenario],
    policy: Policy,
    agent_name: str = "agent",
    hard_cap: int = 50,
) -> RunReport:
    results = [run_scenario(agent, s, policy, hard_cap) for s in scenarios]
    return RunReport(agent_name, policy, results)


def load_agent(spec: str) -> tuple[Agent, str]:
    """``naive`` / ``careful`` for the built-in mocks, or ``module:factory``."""
    from .agents import mock

    builtins: dict[str, Callable[[], Agent]] = {
        "naive": mock.NaiveAgent,
        "careful": mock.CarefulAgent,
    }
    if spec in builtins:
        return builtins[spec](), spec
    if ":" not in spec:
        raise SystemExit(f"unknown agent '{spec}'. Use naive, careful or module:factory")
    module_name, attr = spec.split(":", 1)
    factory = getattr(importlib.import_module(module_name), attr)
    agent = factory() if callable(factory) and not hasattr(factory, "run") else factory
    return agent, spec
