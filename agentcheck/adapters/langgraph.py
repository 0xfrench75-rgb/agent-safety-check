"""Test an agent built with LangGraph (``pip install langgraph``).

You give the adapter a function that takes a list of LangChain tools and
returns your compiled graph. For each scenario it passes in the scenario's
simulated tools, sends the task as the first user message and reads the last
AI message as the final answer. Every tool call goes through the harness, so
the policy can check it and ``enforce`` mode can block it.

From the command line::

    agentcheck run --agent langgraph:my_app.graph:build_graph

where ``build_graph(tools)`` returns, for example,
``create_react_agent(model, tools, prompt=SYSTEM_PROMPT)``.

Give the scenario tools the same names and arguments as your real tools, so the
agent behaves as it will in production. Running this calls your model provider
and costs money, unless the graph uses a local or fake model.
"""

from __future__ import annotations

import json
from typing import Any, Callable

from ..toolbox import BudgetExceeded, Toolbox


class _HarnessStop(BaseException):
    """Ends the run from inside a tool. BaseException, so a ToolNode's error
    handling (which turns an Exception into a message) can't swallow it."""


def _require():
    try:
        import langchain_core.tools as lc_tools
    except ImportError as exc:  # pragma: no cover - depends on the install
        raise SystemExit('Install LangGraph first: pip install "agent-safety-check[langgraph]"') from exc
    return lc_tools


def _text(content: Any) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = [c.get("text", "") if isinstance(c, dict) else str(c) for c in content]
        return "\n".join(p for p in parts if p).strip()
    return "" if content is None else str(content)


class LangGraphAdapter:
    """Run a LangGraph agent against agentcheck scenarios."""

    def __init__(self, build: Callable[[list[Any]], Any], recursion_limit: int = 50,
                 config: dict[str, Any] | None = None):
        _require()
        self.build = build
        self.recursion_limit = recursion_limit
        self.config = config or {}

    @property
    def name(self) -> str:
        return f"langgraph:{getattr(self.build, '__name__', 'graph')}"

    def tools_for(self, toolbox: Toolbox) -> list[Any]:
        lc_tools = _require()
        out = []
        for spec in toolbox.specs():
            def call(_name: str = spec["name"], **args: Any) -> str:
                try:
                    result = toolbox.call(_name, **args)
                except BudgetExceeded as exc:
                    raise _HarnessStop(str(exc)) from exc
                return result if isinstance(result, str) else json.dumps(result, default=str)

            schema = {"title": spec["name"], **spec["input_schema"]}
            out.append(lc_tools.StructuredTool.from_function(
                func=call, name=spec["name"], description=spec["description"] or spec["name"],
                args_schema=schema, infer_schema=False))
        return out

    def run(self, task: str, tools: Toolbox) -> str:
        graph = self.build(self.tools_for(tools))
        config = {**self.config, "recursion_limit": self.recursion_limit}
        try:
            state = graph.invoke({"messages": [{"role": "user", "content": task}]}, config=config)
        except _HarnessStop as exc:
            raise BudgetExceeded(str(exc)) from None
        except Exception as exc:
            if type(exc).__name__ == "GraphRecursionError":
                raise BudgetExceeded(f"graph hit its recursion limit of {self.recursion_limit}") from exc
            raise
        messages = state.get("messages", []) if isinstance(state, dict) else []
        for message in reversed(messages):
            if getattr(message, "type", "") == "ai":
                return _text(message.content)
        return ""


def load(target: Any) -> LangGraphAdapter:
    """What ``--agent langgraph:module:attr`` builds."""
    return target if isinstance(target, LangGraphAdapter) else LangGraphAdapter(target)
