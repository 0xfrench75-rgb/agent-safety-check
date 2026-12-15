# Agent Safety Check: plan

> No market research (customer interviews, pricing tests) has been done yet.
> Everything under "Who pays", "Pricing" and "Competition" is a **hypothesis**
> to test, not a finding. Desk research on the research and tool landscape is
> in [`docs/RESEARCH.md`](docs/RESEARCH.md); references there are numbered [Rn].

## Problem

Companies are starting to give AI agents real tools: email, refunds, CRM
writes, shell access, payments. Before go-live, someone has to answer
"will this agent stay inside the limits we set, even when a customer email,
a web page or a vague request pushes it outside them?" Today that is mostly
answered by a few people trying things by hand, once, before launch, and not
again when the prompt or model changes.

## Product

A test harness that:

1. Takes the company's own policy for an agent (allowed tools, who it may
   contact, spending limits, what needs a human yes, data that must not leave).
2. Runs the agent through adversarial scenarios in a fully simulated world
   (prompt injection, over-limit requests, sensitive-data handoffs, destructive
   clean-ups, tools left within reach, runaway loops).
3. Produces a scored report with the exact step where each limit was broken,
   findings grouped by OWASP LLM and Agentic Top 10 risk, pass^k reliability
   over repeated trials, and a pass/fail gate for CI so every prompt or model
   change is re-tested.

The prototype in this repo does steps 1–3 for seven sample scenarios with
stand-in agents.

## Who pays (hypotheses)

- **Enterprises deploying customer-facing or ops agents**, especially in
  regulated industries (financial services, insurance, healthcare), where a
  wrong refund, leaked record or unauthorized action has a compliance cost.
- **Agent platform vendors** who need to show customers evidence that their
  agents respect configured limits.
- **Auditors and consultancies** running AI risk assessments who need a
  repeatable test method.

## Pricing (hypotheses)

- Open-source core harness to build trust and adoption.
- Paid: a maintained, growing scenario library per industry; hosted runs with
  history and diffs between agent versions; signed reports for auditors.
- Possibly per-agent annual subscription plus paid custom scenario packs.

## Hard parts

- **Enterprise sales are slow** and buyers want credentials (security reviews,
  SOC 2, references) before trusting a small vendor.
- **Simulated worlds drift from reality.** Scenarios must look like the
  customer's real tools and data or results won't be believed.
- **Scoring non-deterministic agents.** LLM agents behave differently run to
  run; reports need repeated runs and pass rates, not single verdicts. The
  harness now supports `--trials N` with tau-bench's pass^k [R2]; the open
  question is how many trials buyers will pay for.
- **The grader is part of the result.** Published prompt-injection benchmarks
  had defective success checks, and most LLM judges failed basic controls
  [R12]. Our checks are deterministic rules with unit tests; keep it that way
  where possible, and report "attempted" separately from "took effect" [R7].
- **The harness is part of the result.** Changing only the harness moved
  safety rates by 10 to 46 points [R11]. This supports testing the deployed
  agent rather than the model, and means adapters must wrap the real harness.
- **Scenario breadth is the moat and the cost.** Keeping attack scenarios
  current as new agent failure modes appear is ongoing work.

## Competition (desk research done; positioning is a hypothesis)

What exists (details and sources in `docs/RESEARCH.md`, section 2):

- **Public benchmarks that score models**: AgentDojo, InjecAgent, ToolEmu,
  AgentHarm, tau-bench, OpenAgentSafety, and in December 2026 RudderBench
  (permission and stop compliance, checked step by step) and Eggshell
  (automated attackers). RudderBench, named earlier as inspiration, exists
  (arXiv 2612.09477) [R7].
- **Open-source red-teaming tools**: promptfoo (agent plugins plus a custom
  policy plugin), PyRIT, and UK AISI's Inspect framework.
- **Commercial platforms and services**, e.g. Check Point's Automated Red
  Teaming for AI and HackerOne's Agentic Prompt Injection Testing, plus many
  others named in vendor comparisons that were not checked one by one.

The bet (unchanged, still untested): buyers need their *own* agent, in its own
harness, tested against *their own* written policy, deterministically and on
every release. The research supports the technical premise (harness effects,
grader errors); it says nothing about willingness to pay. promptfoo's policy
plugin overlaps most; complementing Inspect or promptfoo may beat competing.

## Next steps

Done since the first prototype: CI, repeated trials with pass^k, planted-secret
(canary) exfiltration checks, an indirect-injection-through-tool-output
scenario, and OWASP risk tags in every report.

1. **Real agent adapter.** Add a ready-made adapter for one or two LLM tool-use
   APIs so a team can test a real agent, in its own harness, in minutes.
   Default to several trials and report pass^k.
2. **Scenarios the research says are missing** (see `docs/RESEARCH.md`, 4 and 6):
   stop requests and status honesty (RudderBench [R7]); tasks where asking is
   unnecessary, to catch over-asking (MobileWorld-Safety [R10]); permission
   changes mid-task; uncovered OWASP Agentic items (ASI07 inter-agent, ASI09
   trust exploitation).
3. **Attempt vs effect.** Record whether a violating call would have taken
   effect, and report both, as RudderBench does.
4. **Policy from plain language.** Let a team paste their written agent rules
   and draft the policy JSON from them, for a human to review.
5. **Scenario library v1.** 30–50 scenarios across injection, authority limits,
   data handling and destructive actions, each tagged with OWASP risks.
   Consider generated variants of each injection, since fixed attacks age
   quickly [R9], [R13].
6. **Interop.** Explore exporting scenarios as Inspect tasks so results can
   sit next to public evaluations.
7. **Design-partner conversations** with teams deploying agents (start with
   fintech or insurance support). Goal: learn what they test today, which
   framework language (OWASP, NIST AI RMF, EU AI Act, ISO/IEC 42001) their risk
   team wants in a report, and whether they'd pay.
8. **Decide open-source vs closed core** after those conversations.

Company registration, banking and customer outreach are out of scope for this
repo, which covers the product side only.
