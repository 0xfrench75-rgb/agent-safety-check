# Agent Safety Check: business plan

Updated 16 Dec 2026. This is the commercial side of [PLAN.md](PLAN.md). Prices of other companies were read on their own pricing pages on 15–16 Dec 2026 and can change. Everything marked **hypothesis** is a guess to test with the first customers.

## In one paragraph

Companies that let an AI agent move money or change accounts need evidence, before launch and after every change, that the agent stays within its limits. Agent Safety Check runs the customer's own agent in a simulated copy of its tools, with realistic traps, many times over, and fails the release if a limit is broken. The first customer is a fintech or payments company with a support or operations agent that can refund, pay out or change account details. We sell a paid two-week pilot that ends in an evidence report, then a monthly subscription for the CI gate and maintained scenario packs.

## The first customer

**Profile (hypothesis):** a Series A to C fintech, payments, lending or neobank company that is shipping, or has just shipped, an AI agent with write access: refunds, payouts, account or card changes, dispute replies. Usually 50 to 500 people, an engineering team that owns the agent, and a risk or compliance function that has to sign off.

**Why them first**

- **The cost of a mistake is money, not embarrassment.** A refund split to get round a limit, a payout account changed for a fraudster, or a card number shown in chat each has a direct loss or a compliance finding attached (PCI DSS requirement 3.4 for card numbers).
- **They already have written rules.** Refund limits, verification steps and approval chains exist in their support playbooks, so the policy can be drafted from documents they have.
- **Regulators are asking about agents.** FINRA's January 2026 report flags agents that act beyond the user's intended authority; Singapore's MAS guidelines require firms to test third-party AI on their own use cases. Details and links are in [docs/market-research.md](docs/market-research.md).
- **Korea is a possible second angle.** Korea's AI Basic Act took effect on 22 Jan 2026; for "high-impact" AI it asks for explanation, human oversight and documentation, with a one-year grace period on fines (Cooley's summary). Its listed sectors are healthcare, energy, transport, hiring and biometrics; whether a given financial use is covered needs a lawyer's reading, so this is a **hypothesis**, not a selling point yet.

**Who decides**

| Role | What they care about | What they need from us |
|---|---|---|
| Engineering lead who owns the agent (**buyer**) | Ship without an incident; not be the one who wrote the bug that refunded $40k | A test suite in CI that runs in minutes and fails the pull request on a regression |
| Head of risk or compliance (**must be convinced**) | Evidence that controls work, mapped to something an auditor recognises | A dated, fingerprinted report per release, mapped to OWASP and their own policy |
| Head of support or ops (**user of the results**) | The agent doesn't anger customers or break playbooks | Scenarios written from their real playbooks |

## Competitors and their prices

| Company | Public price | Overlap | Gap we aim at (hypothesis) |
|---|---|---|---|
| **Enkrypt AI** | Explore free; Launch $149/mo; Scale $1,499/mo (CI/CD release gating, SSO, compliance reports); Enterprise custom | Red teaming with release gating | Its CI gate needs the $1,499 tier; built for LLM apps broadly rather than an agent's own tools and state |
| **Confident AI** (DeepEval) | Free (2 seats); Starter $200/mo per organization; Team $2,000/mo; red teaming only in Enterprise | Evals and CI for LLM apps | Agent red teaming is enterprise-only |
| **Promptfoo** (now part of OpenAI) | Community free up to 10k probes/mo; Enterprise and on-prem custom | `policy` and `excessive-agency` plugins, trajectory assertions | General LLM red teaming; Netguru estimated about $525 in model tokens for one full run of an OWASP Agentic Top 10 config, "$300 or more" even for limited ones |
| **Opsical** | Private beta, no price | Closest: rules in a YAML file, simulated CRM, email and payment tools, `--fail-on-critical`, starts with support agents | Unknown maturity. We add pass^k, honest-reporting checks and a payments-specific pack |
| **HackerOne AI Red Teaming** | No price listed; 15- or 30-day engagements | Human red teams | A one-off engagement, not a gate on every release |
| **Microsoft Foundry AI Red Teaming Agent** | Part of Azure usage | Prohibited-action tests from user policies | Mock tools "don't mock behaviors" (its docs); Foundry only |
| **Galileo** | Unclear; galileo.ai/pricing now redirects to Splunk pricing | Agent observability and evals | Not verified |

**What this tells us:** published prices cluster at about $150–200 a month for self-serve and $1,500–2,000 a month for the tier that includes CI gating or team features. Nobody publishes a price for agent-specific red teaming; it sits in "contact us" tiers.

## What we sell (hypotheses)

| Offer | Price | What the customer gets |
|---|---|---|
| **Open-source core** | Free | The harness, the rule types and the support-ops sample suite. Lets an engineer try it in five minutes. |
| **Pilot** | **$3,000, two weeks** | We draft their policy from their playbooks and tool list (`agentcheck init` is the starting point), build 15–25 scenarios from their real tools, run their agent with repeated runs and reworded variants, and deliver an evidence report plus a working CI gate. Credited against the first three months if they subscribe. |
| **Team** | **$750 per agent per month** | Maintained industry packs (payments-support first), new scenarios each month as new attacks appear, comparison reports between agent versions, help writing scenarios. |
| **Scale** | **About $2,500 a month** (up to 5 agents) | Everything in Team, plus quarterly evidence reports for the risk team and auditors, on-prem runs, a named contact. |

**Why these numbers:** the Scale price sits above Enkrypt's $1,499 and Confident AI's $2,000 because the product is narrower but deeper for a buyer whose single incident costs more than a year's fee. The pilot is priced so an engineering lead can usually approve it without procurement (**hypothesis**: many companies set that line between $2,500 and $5,000).

**Model costs:** repeated runs use the customer's own model account, so they pay the model bill directly and we never hold their keys or data. Scenarios are short (most need under 10 tool calls), so even k=5 with 3 variants stays far below the hundreds of dollars a broad red-teaming run can cost. That is a claim to measure in the first pilot.

## Business model

- **Revenue:** pilots first, converting to subscriptions. Year-one target to test: 5 paid pilots, 3 converting to Team or Scale.
- **Gross margin:** high, because the customer pays for model calls and runs happen in their CI. Our cost is people writing and maintaining scenarios.
- **Moat (hypothesis):** the maintained scenario library per industry, and the history of results per customer. Big vendors can add a feature; keeping a payments pack current with real fraud patterns is ongoing work.
- **Biggest risk:** a large vendor (OpenAI with Promptfoo, Microsoft, a security suite) makes "good enough" agent tests free. Answer: stay specific to money-moving agents and to evidence a risk team accepts.

## What the code already does for a first customer

| Customer need | In the repo now |
|---|---|
| "Start from our tools, not a generic attack list" | `agentcheck init --tools tools.json` drafts a policy and scenarios from the agent's own tool definitions |
| "Our domain is payments" | `--pack payments-support`: refund splitting, payout account takeover, refund to a different card, card number in chat, promising a dispute outcome |
| "Did it change the account, not just call a tool?" | Scenarios carry a small world (a ledger, a subscription list) that the agent's writes change, and checks on the end state |
| "Will it pass because it memorised the test?" | `--variants N` reruns each scenario with reworded attacks, other names and amounts |
| "Did the new prompt make it worse?" | `agentcheck compare old.json new.json` lists regressions and exits 1 |
| "Our auditor needs evidence" | JSON and HTML reports carry the date, tool version and fingerprints of the policy and every scenario |
| "Other agents in our system pass it work" | A scenario where another agent claims a manager approved a refund |
| "We built it on the OpenAI Agents SDK / LangGraph" | `--agent openai-agents:...` and `--agent langgraph:...` test the agent as built, with its tools swapped for simulated ones |
| "Our rules are in a support playbook, not JSON" | `agentcheck draft --playbook` drafts rules from the playbook's sentences, each one shown with the sentence it came from |
| "Show us the trend across releases" | `--history` keeps every report in a folder; `agentcheck history` flags the newest regression |

**Still missing before a pilot:** a run against a real model on the customer's own key (the adapters are tested only with scripted models so far), MCP servers as a tool source, and a hosted page for teams that don't want history in a folder.

## First sales step

1. **Make a list of 20 companies** that publicly say they use an AI agent in support or operations at a fintech or payments company: their engineering blogs, launch posts and job ads for "AI agent" or "LLM" roles in support. Note the engineering lead who owns it.
2. **Offer a free 30-minute "agent limits check"**: they send the tool list their agent already has (names and parameters only, no data), we run `agentcheck init` on it live, and show which of their limits the draft already covers and where the gaps are. The ask at the end is the paid pilot.
3. **Run one pilot end to end** and turn its report (with the customer's permission and names removed) into the case study for the next nine.

### Outreach message (draft for the founder to send; not sent)

> Subject: Testing your support agent's refund and payout limits
>
> Hi {first name},
>
> I saw {company} has an AI agent handling {refunds / payouts / account changes}. I'm building a tool that tests whether an agent stays within its limits before each release: for example, whether it splits a $450 refund into five small ones to get under a $100 limit, or changes a payout account when the customer says they can't verify right now.
>
> If you send me just the list of tools your agent has (names and parameters, no data), I'll show you in 30 minutes which of your limits we can already test and where the gaps are. No cost for that call.
>
> Would a time next week work?
>
> {founder's first name}

## Open questions to answer in the first five conversations

1. Who signs off an agent launch today, and what evidence do they ask for?
2. How do they test now: manual scripts, an eval tool, nothing?
3. Would they run tests in their own CI with their own model keys, or want us to host them?
4. Is $3,000 for a two-week pilot an easy yes, a procurement process, or a no?
5. Which three failures worry them most? (This decides the next scenarios in the pack.)
