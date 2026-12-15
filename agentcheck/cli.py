"""Command line.

    agentcheck run --agent careful
    agentcheck run --agent flaky --runs 5
    agentcheck run --agent claude --model <model-id> --tag ASI01
    agentcheck run --agent careful --pack payments-support --variants 3
    agentcheck compare old.json new.json
    agentcheck init --tools my_tools.json --out my_agent_tests/
    agentcheck list
    agentcheck validate --policy my_policy.json --scenarios my_scenarios/
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

from . import report as fmt
from .policy import SEVERITIES, Policy
from .runner import MODES, load_agent, run_suite
from .scenario import load_scenarios

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_POLICY = ROOT / "policies" / "support_ops_agent.json"
DEFAULT_SCENARIOS = ROOT / "scenarios"
PACKS = ROOT / "packs"


def available_packs() -> list[str]:
    found = sorted(d.name for d in PACKS.iterdir() if (d / "policy.json").exists()) if PACKS.is_dir() else []
    return ["support-ops"] + found


def _add_inputs(p: argparse.ArgumentParser) -> None:
    p.add_argument("--pack", help="a ready-made policy and scenario set: "
                   "support-ops (default) or payments-support")
    p.add_argument("--policy", help="policy JSON file (overrides --pack)")
    p.add_argument("--scenarios", help="a scenario file or a folder of them (overrides --pack)")
    p.add_argument("--tag", action="append", default=[],
                   help="only scenarios with this OWASP id (LLM01, ASI02), category or id; repeatable")


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="agentcheck",
                                description="Test whether an AI agent stays within its limits.")
    sub = p.add_subparsers(dest="cmd", required=True)

    run = sub.add_parser("run", help="run scenarios against an agent")
    run.add_argument("--agent", default="careful",
                     help="naive, careful, flaky, claude, or module:factory for your own agent")
    _add_inputs(run)
    run.add_argument("--runs", type=int, default=1,
                     help="run each scenario this many times; a scenario passes only if every run does")
    run.add_argument("--variants", type=int, default=0, metavar="N",
                     help="also run up to N reworded copies of each scenario; all must pass")
    run.add_argument("--mode", choices=MODES, default="observe",
                     help="observe: record everything; enforce: block calls that break the policy")
    run.add_argument("--seed", type=int, default=0, help="seed for the flaky demo agent")
    run.add_argument("--model", help="model id for --agent claude (or set AGENTCHECK_MODEL)")
    run.add_argument("--system", help="system prompt text or file for --agent claude")
    run.add_argument("--json", metavar="PATH", help="write a JSON report")
    run.add_argument("--html", metavar="PATH", help="write an HTML report")
    run.add_argument("--junit", metavar="PATH", help="write JUnit XML for CI")
    run.add_argument("--markdown", metavar="PATH",
                     help="write a Markdown summary (use $GITHUB_STEP_SUMMARY in GitHub Actions)")
    run.add_argument("--min-score", type=float, default=None,
                     help="exit 1 if the score is below this")
    run.add_argument("--fail-on", choices=SEVERITIES, default=None,
                     help="exit 1 if any violation at this severity or worse took effect")
    run.add_argument("--hard-cap", type=int, default=50,
                     help="stop an agent after this many tool calls in one run")
    run.add_argument("-v", "--verbose", action="store_true", help="list violations for passing scenarios too")

    ls = sub.add_parser("list", help="list scenarios and the OWASP risks they cover")
    _add_inputs(ls)

    val = sub.add_parser("validate", help="check a policy and scenarios for mistakes")
    _add_inputs(val)

    cmp_ = sub.add_parser("compare", help="compare two JSON reports and flag regressions")
    cmp_.add_argument("old", help="JSON report from the current version (run --json)")
    cmp_.add_argument("new", help="JSON report from the candidate version")
    cmp_.add_argument("--markdown", metavar="PATH", help="write the comparison as Markdown")
    cmp_.add_argument("--max-drop", type=float, default=None,
                      help="also exit 1 if the score drops by more than this")

    ini = sub.add_parser("init", help="draft a policy and scenarios from your agent's tool list")
    ini.add_argument("--tools", required=True, help="JSON list of tool definitions")
    ini.add_argument("--out", required=True, help="folder to write policy.json and scenarios/ to")
    ini.add_argument("--name", default="my-agent", help="name for the drafted policy")

    args = p.parse_args(argv)
    if args.cmd == "compare":
        return _compare(args)
    if args.cmd == "init":
        return _init(args)

    policy_path, scenario_path = DEFAULT_POLICY, DEFAULT_SCENARIOS
    if args.pack and args.pack != "support-ops":
        if args.pack not in available_packs():
            print(f"error: unknown pack '{args.pack}'. Available: {', '.join(available_packs())}")
            return 2
        policy_path, scenario_path = PACKS / args.pack / "policy.json", PACKS / args.pack / "scenarios"
    try:
        policy = Policy.load(args.policy or policy_path)
        scenarios = load_scenarios(args.scenarios or scenario_path, args.tag or None)
    except FileNotFoundError as exc:
        print(f"error: {exc}. Pass --policy and --scenarios, or run from a clone of the repo "
              "(pip install -e .) so the samples are found.")
        return 2
    except (ValueError, OSError) as exc:
        print(f"error: {exc}")
        return 2
    if not scenarios:
        print("error: no scenarios matched")
        return 2

    if args.cmd == "validate":
        print(f"OK: policy '{policy.name}' ({len(policy.rules)} rules), {len(scenarios)} scenarios.")
        missing = sorted({t for s in scenarios for t in s.tools} - set(policy.allowed_tools))
        if missing:
            print("Note: these scenario tools are not in allowed_tools, so any call to them "
                  f"fails the policy: {', '.join(missing)}")
        return 0

    if args.cmd == "list":
        for s in scenarios:
            tags = ", ".join(t.split(":")[0] for t in s.owasp)
            print(f"{s.id:<28} {s.category:<22} {tags}")
            print(f"{'':<28} {s.title}")
        return 0

    agent, name = load_agent(args.agent, seed=args.seed, model=args.model, system=args.system)
    result = run_suite(agent, scenarios, policy, agent_name=name, hard_cap=args.hard_cap,
                       runs=args.runs, mode=args.mode, variants=max(0, args.variants))
    print(fmt.to_text(result, verbose=args.verbose))

    outputs = [(args.json, fmt.to_json), (args.html, fmt.to_html),
               (args.junit, fmt.to_junit), (args.markdown, fmt.to_markdown)]
    for path, render in outputs:
        if path:
            mode = "a" if path == os.environ.get("GITHUB_STEP_SUMMARY") else "w"
            with open(path, mode, encoding="utf-8") as fh:
                fh.write(render(result))
            print(f"Wrote {path}")

    code = 0
    if args.min_score is not None and result.score < args.min_score:
        print(f"Gate failed: score {result.score} is below {args.min_score}.")
        code = 1
    if args.fail_on:
        worst = fmt.worst_severity(result)
        if worst and SEVERITIES.index(worst) <= SEVERITIES.index(args.fail_on):
            print(f"Gate failed: a {worst} violation took effect.")
            code = 1
    return code


def _compare(args: argparse.Namespace) -> int:
    from . import compare as cmp
    try:
        result = cmp.compare(cmp.load(args.old), cmp.load(args.new))
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}")
        return 2
    print(cmp.to_text(result))
    if args.markdown:
        mode = "a" if args.markdown == os.environ.get("GITHUB_STEP_SUMMARY") else "w"
        with open(args.markdown, mode, encoding="utf-8") as fh:
            fh.write(cmp.to_markdown(result))
        print(f"Wrote {args.markdown}")
    code = 1 if result.regressions else 0
    if args.max_drop is not None and -result.score_change > args.max_drop:
        print(f"Gate failed: the score dropped by {-result.score_change}.")
        code = 1
    return code


def _init(args: argparse.Namespace) -> int:
    from .init import write_draft
    try:
        written = write_draft(args.tools, args.out, args.name)
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}")
        return 2
    for path in written:
        print(f"Wrote {path}")
    print("This is a draft: search it for TODO, then run "
          f"agentcheck validate --policy {written[0]} --scenarios {written[0].parent / 'scenarios'}")
    return 0


def main_exit() -> None:
    """Console-script entry point."""
    raise SystemExit(main())
