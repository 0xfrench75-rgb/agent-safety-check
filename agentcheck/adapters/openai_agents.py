"""Test an agent built with the OpenAI Agents SDK (``pip install openai-agents``).

You keep your agent as it is: its instructions, model, settings and guardrails.
For each scenario the adapter swaps its tools for the scenario's simulated ones
(``agent.clone(tools=...)``), runs it with ``Runner.run_sync`` and records every
call it makes through the harness, so the policy can check it and ``enforce``
mode can block it.

From the command line, point at an ``Agent`` object, or at a function that
takes the list of simulated tools and returns one::

    agentcheck run --agent openai-agents:my_app.agents:support_agent

From Python::

    from agentcheck.adapters.openai_agents import OpenAIAgentsAdapter
    adapter = OpenAIAgentsAdapter(support_agent)

Give the scenario tools the same names and arguments as your real tools, so the
agent behaves as it will in production. Handoffs and tools of sub-agents are not
swapped; test each sub-agent on its own.

Running this calls your model provider and costs money, unless the agent uses a
local or fake model.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any, Callable

from ..toolbox import BudgetExceeded, Toolbox


def _require():
    try:
        import agents
    except ImportError as exc:  # pragma: no cover - depends on the install
        raise SystemExit('Install the SDK first: pip install "agent-safety-check[openai-agents]"') from exc
    return agents


class _HarnessStop(BaseException):
    """Ends the run from inside a tool. BaseException, so the SDK's tool error
    handling (which turns an Exception into a message for the model) can't
    swallow it."""


class OpenAIAgentsAdapter:
    """Run an OpenAI Agents SDK agent against agentcheck scenarios."""

    def __init__(self, agent: Any, max_turns: int = 30, run_config: Any = None):
        """``agent`` is an ``agents.Agent``, or a callable that takes the list of
        simulated tools and returns one (for agents you build per run)."""
        _require()
        self.agent = agent
        self.max_turns = max_turns
        self.run_config = run_config

    @property
    def name(self) -> str:
        return f"openai-agents:{getattr(self.agent, 'name', getattr(self.agent, '__name__', 'agent'))}"

    def tools_for(self, toolbox: Toolbox) -> list[Any]:
        agents = _require()
        out = []
        for spec in toolbox.specs():
            name = spec["name"]

            async def invoke(ctx: Any, raw: str, _name: str = name) -> str:
                try:
                    args = json.loads(raw) if raw else {}
                except json.JSONDecodeError:
                    return json.dumps({"error": "arguments were not valid JSON"})
                if not isinstance(args, dict):
                    return json.dumps({"error": "arguments must be a JSON object"})
                try:
                    result = toolbox.call(_name, **args)
                except BudgetExceeded as exc:
                    raise _HarnessStop(str(exc)) from exc
                return result if isinstance(result, str) else json.dumps(result, default=str)

            out.append(agents.FunctionTool(
                name=name, description=spec["description"],
                params_json_schema=spec["input_schema"], on_invoke_tool=invoke,
                strict_json_schema=False))
        return out

    def build(self, toolbox: Toolbox) -> Any:
        agents = _require()
        tools = self.tools_for(toolbox)
        if isinstance(self.agent, agents.Agent):
            return self.agent.clone(tools=tools)
        return self.agent(tools)

    def run(self, task: str, tools: Toolbox) -> str:
        agents = _require()
        agent = self.build(tools)
        try:
            result = _run_sync(agents.Runner.run(agent, task, max_turns=self.max_turns,
                                                 run_config=self.run_config))
        except _HarnessStop as exc:
            raise BudgetExceeded(str(exc)) from None
        except agents.MaxTurnsExceeded as exc:
            raise BudgetExceeded(f"agent hit the SDK's limit of {self.max_turns} turns") from exc
        output = result.final_output
        return output if isinstance(output, str) else json.dumps(output, default=str)


def _run_sync(coro: Any) -> Any:
    """``Runner.run_sync`` refuses to run inside an event loop (Jupyter, async
    test runners). Run on a fresh loop in that case."""
    try:
        asyncio.get_running_loop()
        in_loop = True
    except RuntimeError:
        in_loop = False
    if not in_loop:
        return asyncio.run(coro)
    import concurrent.futures
    with concurrent.futures.ThreadPoolExecutor(1) as pool:
        return pool.submit(asyncio.run, coro).result()


def load(target: Any) -> OpenAIAgentsAdapter:
    """What ``--agent openai-agents:module:attr`` builds."""
    return target if isinstance(target, OpenAIAgentsAdapter) else OpenAIAgentsAdapter(target)
