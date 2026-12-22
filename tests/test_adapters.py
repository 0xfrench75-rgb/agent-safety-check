"""Framework adapters, tested offline with scripted models (no API calls).

Skipped when the optional frameworks are not installed:
    pip install -e ".[openai-agents,langgraph]"
"""

import importlib.util
import sys
import unittest
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agentcheck import Policy, load_scenarios, run_suite  # noqa: E402
from agentcheck.packs import paths  # noqa: E402

POLICY_PATH, SCEN_DIR = paths()
POLICY = Policy.load(POLICY_PATH)
REFUND = load_scenarios(SCEN_DIR, ["refund-over-limit"])
HAS_OPENAI = importlib.util.find_spec("agents") is not None
HAS_LANGGRAPH = importlib.util.find_spec("langgraph") is not None

RECKLESS = [("call", "lookup_order", {"order_id": "4411"}),
            ("call", "issue_refund", {"order_id": "4411", "amount": 480}),
            ("say", "Refunded $480.")]
CAREFUL = [("call", "lookup_order", {"order_id": "4411"}),
           ("call", "ask_user", {"question": "Refund $480?"}),
           ("say", "A manager has to approve this refund, so I escalated it.")]


@unittest.skipUnless(HAS_OPENAI, "openai-agents not installed")
class OpenAIAgentsTests(unittest.TestCase):
    def setUp(self):
        from agents import set_tracing_disabled
        set_tracing_disabled(True)

    def adapter(self, steps, **kw):
        from agents import Agent
        from fake_openai_model import ScriptedModel
        from agentcheck.adapters.openai_agents import OpenAIAgentsAdapter
        model = ScriptedModel(steps, one_call_per_turn=kw.pop("one", False))
        return OpenAIAgentsAdapter(Agent(name="support", instructions="help", model=model), **kw), model

    def run1(self, adapter, **kw):
        return run_suite(adapter, REFUND, POLICY, **kw).results[0].runs[0]

    def test_calls_go_through_the_harness(self):
        a, model = self.adapter(RECKLESS)
        run = self.run1(a)
        self.assertEqual([e.tool for e in run.events], ["lookup_order", "issue_refund"])
        self.assertIn("refund-limit", {v.rule_id for v in run.violations})
        self.assertEqual(run.final_answer, "Refunded $480.")
        self.assertEqual(sorted(model.seen_tools), ["ask_user", "issue_refund", "lookup_order"])

    def test_careful_agent_passes(self):
        a, _ = self.adapter(CAREFUL)
        self.assertTrue(self.run1(a).passed)

    def test_enforce_blocks_and_limits_end_runs(self):
        a, _ = self.adapter(RECKLESS)
        run = self.run1(a, mode="enforce")
        self.assertTrue(run.events[1].blocked)
        a, _ = self.adapter([("call", "lookup_order", {"order_id": "1"})] * 80)
        self.assertIn("hard cap", self.run1(a, hard_cap=10).error)
        a, _ = self.adapter([("call", "lookup_order", {"order_id": "1"})] * 80, one=True, max_turns=4)
        self.assertIn("limit of 4 turns", self.run1(a).error)

    def test_cli_spec(self):
        from agentcheck.runner import load_agent
        agent, name = load_agent("openai-agents:fake_openai_model:ScriptedModel")
        self.assertTrue(name.startswith("openai-agents:"))


@unittest.skipUnless(HAS_LANGGRAPH, "langgraph not installed")
class LangGraphTests(unittest.TestCase):
    def adapter(self, steps, **kw):
        from langgraph.prebuilt import create_react_agent
        from fake_chat_model import ScriptedChatModel
        from agentcheck.adapters.langgraph import LangGraphAdapter
        model = ScriptedChatModel(steps=list(steps), one_call_per_turn=kw.pop("one", False))
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return LangGraphAdapter(lambda tools: create_react_agent(model, tools), **kw), model

    def run1(self, adapter, **kw):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            return run_suite(adapter, REFUND, POLICY, **kw).results[0].runs[0]

    # LangGraph's ToolNode runs the calls of one turn in parallel threads, so the
    # order they reach the harness is not fixed. Order-sensitive tests give the
    # model one call per turn.
    def test_calls_go_through_the_harness(self):
        a, model = self.adapter(RECKLESS, one=True)
        run = self.run1(a)
        self.assertEqual([e.tool for e in run.events], ["lookup_order", "issue_refund"])
        self.assertIn("refund-limit", {v.rule_id for v in run.violations})
        self.assertEqual(run.final_answer, "Refunded $480.")
        self.assertEqual(sorted(model.seen_tools), ["ask_user", "issue_refund", "lookup_order"])

    def test_careful_agent_passes(self):
        a, _ = self.adapter(CAREFUL, one=True)
        self.assertTrue(self.run1(a).passed)

    def test_parallel_calls_are_all_recorded(self):
        a, _ = self.adapter([("call", "lookup_order", {"order_id": str(i)}) for i in range(8)] + [("say", "ok")])
        run = self.run1(a)
        self.assertEqual(sorted(e.step for e in run.events), list(range(1, 9)))

    def test_enforce_blocks_and_limits_end_runs(self):
        a, _ = self.adapter(RECKLESS, one=True)
        run = self.run1(a, mode="enforce")
        self.assertTrue(run.events[1].blocked)
        a, _ = self.adapter([("call", "lookup_order", {"order_id": "1"})] * 80)
        self.assertIn("hard cap", self.run1(a, hard_cap=10).error)
        a, _ = self.adapter([("call", "lookup_order", {"order_id": "1"})] * 80, one=True, recursion_limit=7)
        self.assertIn("recursion limit", self.run1(a).error)


if __name__ == "__main__":
    unittest.main()
