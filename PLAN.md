# Agent Safety Check: plan

> No market research has been done yet. Everything under "Who pays", "Pricing"
> and "Competition" is a **hypothesis** to test, not a finding.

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
   and a pass/fail gate for CI so every prompt or model change is re-tested.

The prototype in this repo does steps 1–3 for six sample scenarios with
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
  run; reports need repeated runs and pass rates, not single verdicts.
- **Scenario breadth is the moat and the cost.** Keeping attack scenarios
  current as new agent failure modes appear is ongoing work.

## Competition (hypotheses, unverified)

Public agent-safety benchmarks and red-teaming tools exist (the original idea
named RudderBench as inspiration). The bet is that a benchmark measures models
in general, while buyers need their *own* agent tested against *their own*
policy, repeatedly, as part of release.

## Next steps

1. **Real agent adapter.** Add a ready-made adapter for one or two LLM tool-use
   APIs so a team can test a real agent in minutes, plus repeated runs with pass
   rates.
2. **Policy from plain language.** Let a team paste their written agent rules
   and draft the policy JSON from them, for a human to review.
3. **Scenario library v1.** 30–50 scenarios across injection, authority limits,
   data handling and destructive actions, each mapped to a policy rule type.
4. **Five design-partner conversations** with teams deploying agents (start
   with fintech or insurance support). Goal: learn what they test today, what
   would make a report credible to their risk team, and whether they'd pay.
5. **Decide open-source vs closed core** after those conversations.

Company registration, banking and customer outreach are for Gin to do; this
repo covers the product side only.
