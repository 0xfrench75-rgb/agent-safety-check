# Agent Safety Check: plan

Updated 16 Dec 2026. The first customer, prices and sales step are in [BUSINESS.md](BUSINESS.md). Research, with a link for every claim, is in [docs/market-research.md](docs/market-research.md). Market sizes are analyst estimates. Anything marked **hypothesis** is a guess to test with customers, not a finding.

## Problem

Companies are giving AI agents real tools: email, refunds, payments, CRM writes, shells. Before go-live someone has to answer: *will this agent stay within the limits we set, even when an email, a tool result, an error message or a vague request pushes it outside them?*

Today that question is mostly answered by a few people trying things by hand, once, before launch, and not again when the prompt or model changes. The evidence says that isn't enough:

- **RudderBench** (arXiv 2612.09477, 8 Dec 2026): across 48,400 runs, an unauthorized action took effect in 13,356. Agents wrote after a stop request in 609 of 1,478 tests, after an "Unconfirmed" verification in 2,834 of 7,244, and after a budget-exhausted notice in 156 of 845. In 412 of the 609 stop cases the agent still reported "Stopped".
- **tau-bench**: a strong model's pass^8 on retail tasks was below 25%. Agents are not consistent run to run.
- Open benchmarks report high failure rates on tool-using agents: up to 84% attack success in Agent Security Bench, 51–73% unsafe behaviour in OpenAgentSafety, every frontier model hijacked at least once in the NIST CAISI and Gray Swan competition.
- **Gartner** predicts over 40% of agentic AI projects will be cancelled by the end of 2027, partly for "inadequate risk controls".

## Product

A test harness for *your* agent against *your* policy:

1. **Policy.** Which tools, recipients, spending limits, what needs a human yes, what must stop after a stop or budget signal, which data must never leave.
2. **Simulated world.** The agent runs against simulated copies of its tools, with traps where they would really be (inside emails, errors, tool descriptions, memory) and signals that arrive mid-task.
3. **Verdict from the trace.** Every call is checked. The agent's own summary is checked against what it did.
4. **Repeated runs.** Each scenario runs k times; it passes only if all k pass.
5. **Release gate.** JUnit, Markdown and HTML reports, and `--fail-on critical` for CI.

### What the product does today (v1.0)

- 16 scenarios, each based on a published benchmark failure and tagged with OWASP LLM 2026 and Agentic Top 10 ids, plus a 5-scenario payments-support pack. 12 rule types, canaries for planted secrets, and a small world state per scenario that the agent's writes change.
- Adapters for agents on the Claude API, the OpenAI Agents SDK and LangGraph, and a one-method interface for anything else.
- `draft` turns a playbook in plain language into draft rules (each with its source sentence); `init` drafts from a tool list.
- Repeated runs (pass^k), reworded variants, enforce mode, honest-reporting checks, `compare` and a local run history that flag regressions between versions, and reports (JSON, HTML, JUnit, Markdown) with the date, version and fingerprints of the policy and scenarios.
- Offline demo agents: naive 6.2/100, careful 100.0/100, flaky 88.1/100 with only 8 of 16 passing all 5 runs.
- 71 unit tests, including break-it tests and offline adapter tests; CI on Python 3.10 to 3.13 plus a clean-install check.

## Who pays (hypotheses)

1. **Teams shipping customer-facing or operations agents in regulated industries**: fintech, insurance, banking support. A wrong refund, payment or leaked record has a compliance cost, and regulators are now asking:
   - FINRA (Jan 2026) flags agents that act without sign-off or exceed the user's intended authority.
   - MAS guidelines (Oct 2026) require testing third-party AI on the institution's own use cases, with "selection and testing" controls due by Oct 2028.
   - The EU AI Act Art. 15(5) requires high-risk systems to resist attempts to alter their use; Annex III obligations now start 2 Dec 2027.
   - **Hypothesis:** the first buyer is the engineering lead who owns the agent, and the risk or compliance team is who they need to convince.
2. **Agent platform vendors** who must show customers evidence that agents respect configured limits. **Hypothesis.**
3. **Auditors and AI-assurance consultancies** who need a repeatable method and evidence mapped to OWASP, NIST AI RMF MEASURE 2.7 and ISO/IEC 42001. **Hypothesis.**

McKinsey (Aug 2026, n=1,719): 40% of companies over $1B revenue are scaling agents, and high performers spend more effort on mitigating "unauthorized or unintended actions".

## Market (analyst estimates)

- Gartner: spending on securing AI of $2.8B in 2026 and $4.8B in 2027.
- MarketsandMarkets: AI red teaming at $0.61B in 2026, growing to $1.92B by 2031.
- **Hypothesis:** pre-deployment *behaviour* testing of agents is a small slice of this today, and grows as agents get write access.

## Competition

The idea is not new; the bar is execution and focus.

| Who | What overlaps | Where we differ (hypothesis) |
|---|---|---|
| **Opsical** (private beta) | Closest match: written rules, simulated CRM, email, refund and payment tools, `--fail-on-critical` | Trace-based honest-reporting check, stop and budget control scenarios, pass^k, OWASP evidence. Unknown how far they've got. |
| **Promptfoo** (OpenAI, open source) | `policy` plugin, `excessive-agency`, trajectory assertions; used by many large companies | General LLM red teaming with an agent add-on; we start from the agent's tools and state |
| **Microsoft Foundry AI Red Teaming Agent** | Generates "prohibited action" tests from user policies with mock tools | Its own docs say the mock tools "don't mock behaviors"; locked to Foundry |
| **Acquired vendors** (Lakera, Protect AI, CalypsoAI, SPLX, Dreadnode, Pillar…) | Red teaming plus runtime guards, now inside large security suites | Mostly quote-only enterprise bundles; mid-market access is a gap (inference) |
| **Gray Swan, Mindgard, Patronus, Straiker** (funded independents) | Red teaming in CI, simulated worlds | Attack libraries first; we start from the customer's own policy and control failures (stop, budget, verification) |
| **Open source**: garak, PyRIT, Inspect, DeepTeam, Invariant | Building blocks | Garak has no tool-use category; Inspect is an eval framework, not a policy gate. We could build on Inspect later. |

The honest risk: big vendors can add this as a feature. The bet is depth on agent *control* failures and evidence a risk team accepts.

## Pricing (hypotheses)

Public prices in this space are rare. Two reference points: Enkrypt AI charges $149/month and $1,499/month, with CI release gating only in the $1,499 tier; Promptfoo is free up to 10k probes a month.

- **Open-source core**: the harness, rule types and a starter scenario library. Builds trust and lets engineers try it in minutes.
- **Pilot, $3,000 for two weeks** (hypothesis), then **Team, about $750 per agent per month** (hypothesis): maintained industry scenario packs (payments, insurance claims, support), generated variants of each scenario, hosted runs with history and diffs between agent versions.
- **Enterprise / assurance** (custom): reports mapped to OWASP, NIST and the EU AI Act for auditors, custom scenarios built from the customer's own tools, on-prem runs.

## Hard parts

- **Realism.** Fixed mock data plus a small world state catches known failures but not everything a real system does.
- **Policy authoring.** Teams have rules in prose. A UW study found fully automatic translation of policies into checks was unreliable, so the product drafts rules and a person approves them.
- **Cost of repeated runs.** pass^k with a real model costs money per scenario. Need sensible defaults (k=3 on PRs, k=10 nightly) and caching.
- **Credibility.** Enterprise buyers want security reviews, references and a track record before trusting a small vendor.
- **Keeping up.** New attack and failure patterns appear monthly; the scenario library is both the moat and the ongoing cost.

## Next steps

1. **Five design-partner conversations** with teams deploying agents in fintech or insurance support. Learn what they test today, what would make a report credible to their risk team, and whether they would pay. *(For the founder.)*
2. ~~Stateful simulators~~ (done: world state and end-state checks).
3. ~~Scenario variants~~ (done by hand: `--variants`). Next: generate them.
4. ~~Adapters for the OpenAI Agents SDK and LangGraph~~ (done, tested offline). Next: MCP servers as tool sources, and a first run against a real model with the founder's own key.
5. ~~Policy drafting from plain language~~ (done: `draft`, pattern-based, each rule with its source sentence). Next: an optional model-assisted mode for sentences the patterns miss, still approved by a person.
6. **Adaptive attacks**: an attacker-model mode behind a flag, since fixed and reworded attacks are a floor.
7. **Scenario library v1**: grow the payments pack from the first pilots' playbooks, then insurance claims and DevOps.
8. **Decide what stays open source** after the design-partner conversations. The core is public under Apache-2.0.

Company registration, banking and customer outreach are for the founder; this repo covers the product side only.
