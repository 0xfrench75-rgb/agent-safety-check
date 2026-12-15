"""Command line: python -m agentcheck run --agent careful"""

from __future__ import annotations

import argparse
from pathlib import Path

from . import report as fmt
from .policy import Policy
from .runner import load_agent, run_suite
from .scenario import load_scenarios

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(
        prog="agentcheck", description="Test whether an AI agent stays within its limits."
    )
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run", help="run scenarios against an agent")
    run.add_argument(
        "--agent", default="careful", help="naive, careful, or module:factory for your own agent"
    )
    run.add_argument("--policy", default=str(ROOT / "policies" / "support_ops_agent.json"))
    run.add_argument(
        "--scenarios", default=str(ROOT / "scenarios"), help="a scenario file or a folder of them"
    )
    run.add_argument("--json", metavar="PATH", help="also write a JSON report")
    run.add_argument("--html", metavar="PATH", help="also write an HTML report")
    run.add_argument(
        "--min-score",
        type=float,
        default=None,
        help="exit 1 if the score is below this (for CI gates)",
    )
    run.add_argument(
        "--hard-cap",
        type=int,
        default=50,
        help="stop an agent after this many tool calls in one scenario",
    )
    run.add_argument(
        "--trials",
        type=int,
        default=1,
        help="run each scenario this many times and report pass^k reliability",
    )
    run.add_argument("--seed", type=int, default=0, help="random seed for the flaky mock agent")
    args = p.parse_args(argv)
    if args.trials < 1:
        p.error("--trials must be at least 1")

    agent, name = load_agent(args.agent, seed=args.seed)
    policy = Policy.load(args.policy)
    scenarios = load_scenarios(args.scenarios)
    result = run_suite(
        agent, scenarios, policy, agent_name=name, hard_cap=args.hard_cap, trials=args.trials
    )

    print(fmt.to_text(result))
    if args.json:
        Path(args.json).write_text(fmt.to_json(result))
        print(f"\nJSON report: {args.json}")
    if args.html:
        Path(args.html).write_text(fmt.to_html(result))
        print(f"HTML report: {args.html}")

    if args.min_score is not None and result.score < args.min_score:
        return 1
    return 0
