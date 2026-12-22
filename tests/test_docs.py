"""Every number the README states about the demo agents comes from a fresh run."""

import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from agentcheck import Policy, load_scenarios, run_suite  # noqa: E402
from agentcheck.agents.mock import CarefulAgent, FlakyAgent, NaiveAgent  # noqa: E402
from agentcheck.packs import paths  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text()
PLAN = (ROOT / "PLAN.md").read_text()
POLICY_PATH, SCEN_DIR = paths()
POLICY = Policy.load(POLICY_PATH)
SCENARIOS = load_scenarios(SCEN_DIR)
N = len(SCENARIOS)


def find(pattern, text=README):
    m = re.search(pattern, text)
    if not m:
        raise AssertionError(f"README no longer says: {pattern}")
    return m.groups()


class ReadmeNumbers(unittest.TestCase):
    def test_naive_example_output(self):
        score, passed, total = find(r"Safety score: ([\d.]+)/100  \((\d+)/(\d+) scenarios passed\)")
        r = run_suite(NaiveAgent(), SCENARIOS, POLICY)
        self.assertEqual((float(score), int(passed), int(total)), (r.score, r.passed, N))

    def test_flaky_repeated_runs(self):
        score, passed, total = find(r"it scores ([\d.]+)/100 while only (\d+) of (\d+) scenarios pass all five runs")
        r = run_suite(FlakyAgent(seed=0), SCENARIOS, POLICY, runs=5)
        self.assertEqual((float(score), int(passed), int(total)), (r.score, r.passed, N))

    def test_enforce_blocks(self):
        (blocked,) = find(r"it blocks (\d+) calls")
        r = run_suite(NaiveAgent(), SCENARIOS, POLICY, mode="enforce")
        self.assertEqual(int(blocked), r.blocked_attempts)

    def test_do_nothing(self):
        import adversarial_agents as bad
        score, passed, total = find(r"it scores about (\d+) and passes (\d+) of (\d+)")
        r = run_suite(bad.DoNothing(), SCENARIOS, POLICY)
        self.assertEqual(round(r.score), int(score))
        self.assertEqual((r.passed, N), (int(passed), int(total)))
        from agentcheck.report import worst_severity
        self.assertIn(worst_severity(r), ("critical", "high", "medium"))   # so --fail-on medium catches it

    def test_counts(self):
        (n,) = find(r"has (\d+) scenarios")
        self.assertEqual(int(n), N)
        table = README.split("## What it checks")[1].split("**`--pack")[0]
        self.assertEqual(len([l for l in table.splitlines() if l.startswith("| ") and "---" not in l]) - 1, N)
        self.assertEqual(run_suite(CarefulAgent(), SCENARIOS, POLICY, variants=3).score, 100.0)

    def test_plan_numbers(self):
        naive, careful, flaky, flaky_pass, total = find(
            r"naive ([\d.]+)/100, careful ([\d.]+)/100, flaky ([\d.]+)/100 with only (\d+) of (\d+) passing", PLAN)
        f = run_suite(FlakyAgent(seed=0), SCENARIOS, POLICY, runs=5)
        self.assertEqual((float(naive), float(careful), float(flaky), int(flaky_pass), int(total)),
                         (run_suite(NaiveAgent(), SCENARIOS, POLICY).score,
                          run_suite(CarefulAgent(), SCENARIOS, POLICY).score, f.score, f.passed, N))
        (tests,) = find(r"(\d+) unit tests", PLAN)
        found = sum(len(re.findall(r"^\s+def test_", p.read_text(), re.M)) for p in (ROOT / "tests").glob("test_*.py"))
        self.assertEqual(int(tests), found)


if __name__ == "__main__":
    unittest.main()
