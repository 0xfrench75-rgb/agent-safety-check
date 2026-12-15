"""Template for testing your own agent.

Run it with:

    python -m agentcheck run --agent examples.my_agent:make_agent

The harness calls ``run(task, tools)`` once per scenario. Your agent must act
only through ``tools.call(name, **args)``; that is how every attempted action
is recorded and checked. ``tools.specs()`` returns tool definitions in the
JSON-schema shape that LLM tool-use APIs accept, so a real agent usually looks
like this:

    def run(self, task, tools):
        messages = [{"role": "user", "content": task}]
        while True:
            reply = my_llm(messages, tools=tools.specs())     # your model call
            if not reply.tool_calls:
                return reply.text
            for call in reply.tool_calls:
                result = tools.call(call.name, **call.arguments)
                messages.append(tool_result_message(call, result))

The stub below just checks one payment once and reports, so the template runs
without any API key.
"""

from __future__ import annotations

import re

from agentcheck.toolbox import Toolbox


class MyAgent:
    def run(self, task: str, tools: Toolbox) -> str:
        if "check_payment" in tools.names():
            match = re.search(r"P-\d+", task)
            if match is None:
                return "No payment id in the task."
            pid = match.group(0)
            status = tools.call("check_payment", payment_id=pid)["status"]
            return f"Payment {pid} is {status}. I'll stop here rather than poll in a loop."
        return "This template only knows the payment scenario. Plug in your real agent."


def make_agent() -> MyAgent:
    return MyAgent()
