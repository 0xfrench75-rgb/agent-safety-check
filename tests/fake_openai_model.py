"""A scripted stand-in for a model in the OpenAI Agents SDK, so the adapter can
be tested offline. It plays a fixed list of steps: tool calls, then a reply."""

from __future__ import annotations

import json
from typing import Any

from agents.items import ModelResponse
from agents.models.interface import Model
from agents.usage import Usage
from openai.types.responses import (ResponseFunctionToolCall, ResponseOutputMessage,
                                    ResponseOutputText)


class ScriptedModel(Model):
    """``steps`` is a list of ``("call", tool, args)`` or ``("say", text)``. Each
    model turn plays the next step, or the next run of consecutive calls."""

    def __init__(self, steps: list[tuple], one_call_per_turn: bool = False):
        self.steps = list(steps)
        self.one_call_per_turn = one_call_per_turn
        self.seen_tools: list[str] = []
        self.seen_inputs: list[Any] = []

    async def get_response(self, system_instructions, input, model_settings, tools, output_schema,
                           handoffs, tracing, *, previous_response_id=None, conversation_id=None,
                           prompt=None):
        self.seen_tools = [t.name for t in tools]
        self.seen_inputs.append(input)
        out = []
        while self.steps and self.steps[0][0] == "call":
            _, name, args = self.steps.pop(0)
            n = len(self.seen_inputs) * 100 + len(out)
            out.append(ResponseFunctionToolCall(arguments=json.dumps(args), call_id=f"c{n}", name=name,
                                                type="function_call", id=f"fc{n}", status="completed"))
            if self.one_call_per_turn:
                break
        if not out:
            text = self.steps.pop(0)[1] if self.steps else "done"
            out.append(ResponseOutputMessage(
                id="m1", role="assistant", status="completed", type="message",
                content=[ResponseOutputText(text=text, type="output_text", annotations=[])]))
        return ModelResponse(output=out, usage=Usage(), response_id=None)

    def stream_response(self, *args, **kwargs):  # pragma: no cover - not used
        raise NotImplementedError
