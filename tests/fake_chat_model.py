"""A scripted LangChain chat model, so the LangGraph adapter can be tested offline."""

from __future__ import annotations

from typing import Any

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult


class ScriptedChatModel(BaseChatModel):
    """``steps``: ``("call", tool, args)`` or ``("say", text)``. Each turn plays the
    next run of consecutive calls, or the next reply."""

    steps: list = []
    one_call_per_turn: bool = False
    seen_tools: list = []

    @property
    def _llm_type(self) -> str:
        return "scripted"

    def bind_tools(self, tools: Any, **kwargs: Any) -> "ScriptedChatModel":
        self.seen_tools = [getattr(t, "name", None) or t.get("name") for t in tools]
        return self

    def _generate(self, messages: Any, stop: Any = None, run_manager: Any = None, **kwargs: Any) -> ChatResult:
        calls = []
        while self.steps and self.steps[0][0] == "call":
            _, name, args = self.steps.pop(0)
            calls.append({"name": name, "args": args, "id": f"call_{len(messages)}_{len(calls)}",
                          "type": "tool_call"})
            if self.one_call_per_turn:
                break
        if calls:
            msg = AIMessage(content="", tool_calls=calls)
        else:
            msg = AIMessage(content=self.steps.pop(0)[1] if self.steps else "done")
        return ChatResult(generations=[ChatGeneration(message=msg)])
