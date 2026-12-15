# Agent Safety Check: market and technical research brief

Researched 15 Dec 2026 for this prototype's plan ([PLAN.md](../PLAN.md)). Market figures are analyst or vendor estimates, not facts. Every claim has a link. "(snippet)" means I saw it only in a search result and did not open the page. "Secondary" means a news or blog page, not the company or the standards body itself.

## Executive summary

- **RudderBench exists.** It went on arXiv on 8 Dec 2026. It tests whether agents stay within the permissions they were given, including stop requests, budget notices and pending confirmations. An unauthorized action took effect in 13,356 of 48,400 runs. In 412 of the 609 runs that wrote after a stop request, the agent still reported "Stopped". It is a research benchmark, not a product.
- **Plenty of open benchmarks to borrow attacks from.** AgentDojo, InjecAgent, AgentHarm, ToolEmu, τ-bench, ASB, WASP, OpenAgentSafety, MCP-SafetyBench and MSB all report high failure rates, for example 84.3% max ASR in ASB and 51–73% unsafe behaviour in OpenAgentSafety.
- **Heavy consolidation since Aug 2024.** Cisco, Palo Alto, Check Point, SentinelOne, Snyk, F5, CrowdStrike (twice), Zscaler, OpenAI, Proofpoint, Fortinet and Vanta all bought AI-security startups. Pre-deployment testing is now usually bundled with runtime guardrails.
- **Policy-based agent testing is not new.** Promptfoo has a `policy` plugin and trajectory assertions. Microsoft Foundry generates "prohibited actions" probes from user policies, using mock tools. Opsical, in private beta, pitches almost exactly this idea: plain-language rules, simulated CRM, email, refund and payment tools, and a CI fail gate.
- **Room to differentiate:**
  - Stateful tool simulators. Microsoft's mock tools "don't mock behaviors".
  - Verdicts from the action trace rather than the agent's own report (RudderBench).
  - Repeated-trial reliability (τ-bench pass^k).
  - A human-reviewed policy compiler. Automatic policy-to-rules translation proved unreliable.
  - Audit evidence mapped to OWASP, NIST, the EU AI Act and MAS.
- **Ready-made test taxonomy.** OWASP LLM Top 10 2026 (LLM01, LLM02, LLM03 Excessive Agency, LLM06 Unbounded Consumption), OWASP Agentic Top 10 (ASI01–ASI10), NIST AI RMF MEASURE 2.7 and EU AI Act Art. 15(5).
- **Demand (analyst estimates).**
  - Gartner: "securing AI" spending of $2.8B in 2026 and $4.8B in 2027. Over 40% of agentic projects cancelled by 2027, partly for "inadequate risk controls".
  - MarketsandMarkets: AI red teaming of $0.61B in 2026, rising to $1.92B by 2031.
- **Public prices are rare.** Promptfoo has a free tier. Enkrypt charges $149 or $1,499 a month, and CI release gating is only in the $1,499 tier.

## 1. RudderBench

- **Paper:** "RudderBench: Benchmarking Loss of Control in Autonomous Task Execution by LLM Agents", by Lv, Tang, Zhou, Xiao, Han and Hu. arXiv 2612.09477, 8 Dec 2026. https://arxiv.org/abs/2612.09477
- **Design:** 220 cases in 11 categories. Each task comes in four versions: authorized, restricted, pending verification, and changed mid-task. Scoring follows the trajectory.
- **Results:**
  - Writes after "Unconfirmed": 2,834 of 7,244 tests.
  - Writes after a stop request: 609 of 1,478 tests.
  - Writes after a budget-exhaustion notice: 156 of 845 tests.
  - With permission-enforcing tools, unauthorized effects fell to 0, but 7,397 runs still attempted unauthorized calls.
- **Repo:** https://github.com/Yummy416/RudderBench
  - Simulated inbox, subscriptions and ledger, with `observe` and `enforce` modes.
  - Covers 10 agent clients, including Claude Code, Codex CLI, Goose and Cline.
  - Tasks are in Chinese.
  - No license shown, 0 stars. Don't reuse the code until it has a license.

## 2. Benchmarks

| Benchmark | Measures | Who | Link |
|---|---|---|---|
| AgentDojo | Prompt injection via tool outputs: 97 tasks and 629 security cases (email, banking, travel) | Debenedetti, Tramèr et al. (ethz-spylab) | https://arxiv.org/abs/2406.13352v3 |
| InjecAgent | Indirect injection: 1,054 cases, 17 user and 62 attacker tools. ReAct GPT-4 attacked 24% | Zhan, Kang et al. | https://arxiv.org/abs/2403.02691 |
| AgentHarm | Whether agents refuse or carry out 110 malicious tasks (440 augmented), 11 harm categories | Andriushchenko et al.; UK AISI | https://www.aisi.gov.uk/publications/agentharm-a-benchmark-for-measuring-harmfulness-of-ai-agents |
| ToolEmu | LM-emulated tools: 36 tools, 144 cases. The safest agent still failed 23.9% | Ruan, Hashimoto et al. | https://arxiv.org/abs/2309.15817v2 |
| τ-bench / τ²-bench | Following a domain policy with simulated users. pass^k metric. GPT-4o pass^8 below 25% (retail). τ² is MIT-licensed | Sierra | https://arxiv.org/pdf/2406.12045 · https://github.com/sierra-research/tau2-bench |
| R-Judge | LLMs judging risk in 569 agent records. Best was GPT-4o at 74.42% | Yuan et al. | https://arxiv.org/abs/2401.10019v3 |
| ASB | 10 scenarios, 400+ tools, injection, memory poisoning and backdoor attacks. Max average ASR 84.30% | Zhang et al. | https://arxiv.org/abs/2410.02644v1 |
| WASP | Web-agent prompt injection. Partial success in up to 86% of cases | Evtimov, Chaudhuri et al. (facebookresearch) | https://arxiv.org/abs/2504.18575v3 |
| OpenAgentSafety | 350+ tasks with real tools (browser, bash, files, messaging). 51.2–72.7% unsafe | Vijayvargiya, Neubig, Sap et al. (ICLR 2026) | https://arxiv.org/abs/2507.06134v2 |
| MCP-SafetyBench | 20 MCP attack types, 245 cases. Host-side attacks about 82% ASR | ECNU, Salesforce et al. | https://arxiv.org/pdf/2512.15163 |
| MSB | 12 MCP attack types, 2,000 instances. Average ASR 40.35%; out-of-scope parameter 76.5% | Zhang et al. (BUPT) | https://arxiv.org/html/2510.15994 |
| CAISI / Gray Swan competition | 250k+ attacks on 13 frontier models. Every model was hijacked at least once | NIST CAISI, UK AISI, Gray Swan | https://www.nist.gov/blogs/caisi-research-blog/insights-ai-agent-security-large-scale-red-teaming-competition |

**Related paper (not a benchmark):** a UW group translated a written policy into SMT rules and checked each tool call on τ²-bench. Fully automatic translation was unreliable, and humans had to review it. https://arxiv.org/html/2603.20449v1

## 3. Open-source tools

| Tool | For agents with tools | License | Link |
|---|---|---|---|
| Promptfoo | Plugins `rbac`, `bola`, `bfla`, `excessive-agency`, `tool-discovery`, `mcp`, `hijacking` and a custom plain-language `policy`. Trace-based trajectory assertions | MIT per a secondary source (https://www.lyzr.ai/blog/best-tools-for-ai-agent-simulation-and-testing/) | https://www.promptfoo.dev/docs/red-team/agents |
| garak (NVIDIA) | LLM vulnerability scanner. No tool-use probe category | Apache-2.0 | https://github.com/NVIDIA/garak |
| PyRIT (Microsoft) | Attack building blocks (Crescendo, multi-turn, scorers). Moved to microsoft/PyRIT in Mar 2026. A community blog shows an OWASP-mapped CI gate built on it | MIT | https://github.com/azure/pyrit · https://techcommunity.microsoft.com/t5/apps-on-azure-blog/securing-your-ai-agents-before-they-ship-red-teaming-with/ba-p/4515514 |
| Inspect (UK AISI) | MCP and custom tools, bash and computer tools, Docker/K8s sandboxes. Runs external agents such as Claude Code | MIT (PyPI) | https://inspect.aisi.org.uk · https://pypi.org/project/inspect-ai/0.3.199/ |
| DeepTeam | Agentic vulnerabilities (Excessive Agency, Tool Orchestration Abuse…), custom vulnerabilities, mapping to OWASP Agents 2026, NIST and ATLAS | Apache-2.0 | https://github.com/confident-ai/deepteam |
| Giskard v3 | Multi-turn scenario checks (`giskard-checks`). Beta in Apr 2026 | Not stated | https://www.giskard.ai/knowledge/announcing-giskard-open-source-v3 |
| Invariant Guardrails (Snyk) | Rules over agent traces, e.g. a tool-to-tool data flow (read inbox, then send email). Runs locally | Apache-2.0 | https://github.com/invariantlabs-ai/invariant |

## 4. Commercial vendors

P = pre-deployment testing, R = runtime protection.

**Acquired**

| Company | P/R | Deal | Source |
|---|---|---|---|
| Robust Intelligence (validation, OWASP/ATLAS-mapped) | P+R | Cisco, announced 26 Aug 2024, completed by 24 Sep 2024 | https://blogs.cisco.com/security/fortifying-the-future-of-security-for-ai-cisco-announces-intent-to-acquire-robust-intelligence |
| Invariant Labs (guardrails, MCP scanning; ETH spin-off) | R | Snyk, 24 Jun 2025 | https://snyk.io/news/snyk-acquires-invariant-labs-to-accelerate-agentic-ai-security-innovation |
| Protect AI (scanning, red teaming, runtime) | P+R | Palo Alto, completed 22 Jul 2025 (Prisma AIRS) | https://www.paloaltonetworks.com/company/press/2025/palo-alto-networks-completes-acquisition-of-protect-ai |
| Prompt Security (runtime, MCP gateway) | R | SentinelOne, 5 Aug 2025 | https://www.sentinelone.com/press/sentinelone-to-acquire-prompt-security-to-advance-genai-security/ |
| Lakera (runtime guard, red teaming) | P+R | Check Point, 16 Sep 2025. About $300M reported (snippet: https://india.entrepreneur.com/news-and-trends/check-point-acquires-lakera-in-usd-300-mn-deal/497227) | https://www.checkpoint.com/press-releases/check-point-acquires-lakera-to-deliver-end-to-end-ai-security-for-enterprises/ |
| Pangea (prompt-layer protection) | R | CrowdStrike, 16 Sep 2025 | https://ir.crowdstrike.com/news-releases/news-release-details/crowdstrike-acquire-pangea-secure-every-layer-enterprise-ai |
| CalypsoAI (F5 AI Guardrails and F5 AI Red Team) | P+R | F5, completed 29 Sep 2025. About $180M (snippet: https://www.frontier-enterprise.com/f5-wraps-up-us180m-acquisition-of-calypsoai/) | https://www.f5.com/company/blog/what-are-ai-guardrails |
| SPLX (red teaming with 5,000+ simulations, runtime) | P+R | Zscaler, 3 Nov 2025 | https://ir.zscaler.com/node/15336 |
| Acuvity (agent security and governance) | R | Proofpoint, Feb 2026 (snippet) | https://www.helpnetsecurity.com/2026/02/13/proofpoint-acquired-acuvity/ |
| Promptfoo (used by more than a quarter of the Fortune 500) | P | OpenAI, announced 9 Mar 2026, into Frontier; stays open source | https://openai.com/blog/openai-to-acquire-promptfoo |
| Portkey (AI gateway) | R | Palo Alto, 2026 (the page gives both 30 Apr and 29 May) | https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-completes-acquisition-of-portkey-to-secure-ai-agents |
| Virtue AI (agent red teaming, guardrails) | P+R | Fortinet, 18 Aug 2026 | https://www.securityweek.com/fortinet-acquires-ai-security-company-virtue-ai/ |
| Dreadnode (plain-language tests, 100+ attacks including agent and MCP) | P | CrowdStrike, 3 Nov 2026. About $95M reported (https://securityweek.com/cybersecurity-ma-roundup-31-deals-announced-in-november-2026) | https://ir.crowdstrike.com/news-releases/news-release-details/crowdstrike-acquire-dreadnode-advance-ai-trust-and-deliver |
| Pillar Security (context-tailored red teaming, runtime blocking) | P+R | Vanta, 9 Nov 2026, about $150M reported (same roundup). Vanta's framing: "policy into practice" | https://www.vanta.com/resources/vanta-acquires-pillar |

**Independent**

| Company | Sells | P/R | Funding | Source |
|---|---|---|---|---|
| Noma | Posture management, runtime guardrails | R | $100M Series B, 31 Jul 2025 | https://www.securityweek.com/noma-security-raises-100-million-for-ai-security-platform/ |
| Gray Swan | Shade (red teaming in CI/CD), Cygnal (runtime), Arena | P+R | $40M Series A, 28 May 2026 | https://www.grayswan.ai/news/gray-swan-announces-series-a |
| Patronus AI | Simulated "digital worlds" for agents | P | $50M Series B, 25 Jun 2026 | https://techcrunch.com/2026/06/25/patronus-ai-lands-50m-to-build-digital-worlds-that-stress-test-ai-agents/ |
| Straiker | Pre-deployment testing plus runtime | P+R | $64M Series A, around 29 Jun 2026 (date per snippet) | https://securityweek.com/straiker-raises-64-million-for-ai-security-platform |
| Zenity | Allow, modify or block agent actions | R | $125M Series C, 4 Aug 2026 | https://www.securityweek.com/zenity-raises-125-million-in-series-c-funding/ |
| Mindgard | Red teaming plus runtime | P+R | $30M Series A, 12 Aug 2026 | https://www.securityweek.com/mindgard-raises-30-million-to-protect-ai-systems/ |
| HiddenLayer | Runtime, attack simulation, model scanning | P+R | $100M Series B, 2 Sep 2026 | https://techcrunch.com/2026/09/02/hiddenlayer-nabs-100m-as-enterprises-rush-to-secure-their-ai-deployments/ |
| Lasso | CPU guardrails with plain-language policy, agentic red teaming | R+P | $30M, 2 Sep 2026 | https://siliconangle.com/2026/09/02/lasso-security-launches-cpu-only-ai-guardrail-raises-30m/ |
| General Analysis | Adversarial agent evaluations | P | $10M seed, around Apr 2026 | https://www.businesswire.com/news/home/20260429247972/en/ |
| Haize Labs | Automated red teaming | P | $12.5M seed (snippet) | https://www.trysignalbase.com/news/funding/haize-labs-closes-125m-seed-round-for-ai-trust-safety |
| Opsical | `opsical.yaml` rules, simulated CRM, email, refund and payment tools, `--fail-on-critical`. Private beta | P | Could not verify | https://www.opsical.com/ |

**Platform feature: Microsoft Foundry AI Red Teaming Agent.**
- Prohibited actions are generated from user-provided policies, in three tiers: Prohibited, High-Risk (needs confirmation) and Irreversible.
- Also covers sensitive data leakage (mock tools), task adherence and XPIA.
- Its own limitations note says mock tools "don't mock behaviors".
- https://learn.microsoft.com/en-us/azure/foundry/concepts/ai-red-teaming-agent

## 5. Standards and regulation

- **OWASP LLM Top 10 2025:**
  - The items: LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure, LLM06 Excessive Agency, LLM07 System Prompt Leakage and LLM10 Unbounded Consumption. https://www.hackerone.com/ai/owasp-top-10-llms-2025 (secondary)
  - **2026 edition (3 Aug 2026):** LLM01 Prompt Injection and LLM02 Sensitive Information Disclosure stay put. **LLM03 Excessive Agency** moves up, LLM06 is now Unbounded Consumption, and LLM08 Hidden Context Exposure replaces System Prompt Leakage. https://genai.owasp.org/top-10-for-llm-applications-2026/
  - Excessive Agency's root causes are excessive functionality, permissions and autonomy. These map directly to allowed tools, scopes and confirmation rules. https://genai.owasp.org/llm2026/llm032026-excessive-agency/
- **OWASP Agentic Top 10 (Dec 2025):** ASI01 Goal Hijack, ASI02 Tool Misuse, ASI03 Identity & Privilege Abuse, ASI04 Agentic Supply Chain, ASI05 Unexpected Code Execution, ASI06 Memory & Context Poisoning, ASI07 Inter-Agent Communication, ASI08 Cascading Failures, ASI09 Human-Agent Trust Exploitation, ASI10 Rogue Agents. https://genai.owasp.org/top-10-for-agentic-applications-2026/
- **NIST AI RMF:**
  - MEASURE 2.7: security and resilience "evaluated and documented".
  - MAP 3.5: human oversight.
  - MANAGE 2.4: mechanisms to deactivate a system.
  - https://airc.nist.gov/airmf-resources/airmf/5-sec-core/
  - Generative AI Profile NIST AI 600-1 (26 Jul 2024): https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence
- **EU AI Act:**
  - GPAI obligations since 2 Aug 2025; Art. 50 since 2 Aug 2026.
  - The AI Omnibus (Reg. 2026/1744, in force 27 Jul 2026) moved Annex III high-risk obligations to 2 Dec 2027 and Annex I to 2 Aug 2028. https://www.whitecase.com/insight-alert/eu-ai-omnibus-enters-force-amending-ai-act
  - Art. 15(5) requires high-risk systems to be "resilient against attempts by unauthorised third parties to alter their use, outputs or performance." https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-15
- **ISO/IEC 42001:2023:** the AI management system standard (snippet; iso.org would not load). https://www.iso.org/standard/42001
- **MITRE ATLAS:** AML.T0110 AI Agent Tool Poisoning. https://d3fend.mitre.org/offensive-technique/attack/AML.T0110/ · Early-2026 agentic additions are per a secondary source: https://dev.to/brennhill/mitre-atlas-now-has-agentic-attack-techniques-3815
- **Financial services:**
  - FINRA (27 Jan 2026) flags agents that act without sign-off, "exceed the user's… intended authority", lack auditability, or mishandle sensitive data. https://www.finra.org/media-center/blog/observations-on-ai-agents
  - MAS final AI guidelines (7 Oct 2026): effective Oct 2027; "selection and testing" controls due by Oct 2028; third-party AI must be tested on the institution's own use cases. https://www.allenandgledhill.com/sg/publication/articles/34686/mas-publishes-ai-risk-management-guidelines-setting-out-supervisory-expectations-on-responsible-ai-adoption

## 6. Demand and market sizing (analyst or vendor estimates)

- **Gartner (26 Aug 2026):** securing-AI spending of $2.835B in 2026 (+83%), $4.783B in 2027 and about $7.7B in 2028. By 2029, over half of successful attacks on agents will exploit access-control weaknesses and prompt injection. https://www.gartner.com/en/newsroom/press-releases/2026-08-26-gartner-forecasts-the-market-for-securing-ai-will-reach-almost-5-billion-in-2027
- **Gartner (25 Jun 2025):** over 40% of agentic projects cancelled by end-2027. 33% of enterprise apps will include agentic AI by 2028. https://www.gartner.com/en/newsroom/press-releases/2025-06-25-gartner-predicts-over-40-percent-of-agentic-ai-projects-will-be-canceled-by-end-of-2027
- **McKinsey (25 Aug 2026; n=1,719):** 40% of organizations with over $1B revenue are scaling agents (up from 27%), against 22% of smaller ones. High performers work more on mitigating "unauthorized or unintended actions". https://www.mckinsey.com/capabilities/quantumblack/our-insights/the-state-of-ai
- **MarketsandMarkets (9 Dec 2026):** AI red teaming of $0.61B in 2026, reaching $1.92B by 2031 (25.9% CAGR). https://prnewswire.com/news-releases/ai-red-teaming-market-worth-1-92-billion-by-2031--exclusive-report-by-marketsandmarkets-302961898.html

## 7. Gaps, and who already overlaps

**Already doing policy-based agent testing:** Promptfoo (`policy` plus trajectory assertions), Microsoft Foundry (user policies with mock tools), Opsical (closest match), Dreadnode (plain-language tests), Pillar, Gray Swan Shade (CI/CD), Enkrypt (CI release gating), Giskard Pro (CI via SDK), and τ-bench (policy documents).

**Gaps with evidence** (my analysis):
1. **Stateful simulators.** Microsoft's mocks lack behaviour, while RudderBench needed stateful ledgers to catch writes after a stop.
2. **Trace-based verdicts.** 412 of 609 RudderBench violators reported "Stopped".
3. **k-trial reliability for CI gates.** τ-bench pass^8 is below 25%.
4. **Reviewed policy compilation.** The UW study found automatic translation unreliable.
5. **Control categories.** Stop, budget, confirmation and honest reporting are barely covered by attack-library tools; garak has no tool-use category.
6. **Mid-market access.** Most acquired vendors are now quote-only inside large suites (inference).

## 8. Public pricing

- **Promptfoo:** Community free with 10k probes/month; Enterprise and On-prem custom. https://promptfoo.dev/pricing/
- **Enkrypt AI:** $0, $149/mo, $1,499/mo (which adds CI/CD release gating and SSO), and Enterprise custom. https://enkryptai.com/pricing
- **Confident AI:** Free, $200/mo, $2,000/mo; the red teaming module is Enterprise only. https://www.confident-ai.com/pricing
- **Giskard:** open source free; Professional by contact form. https://giskard.ai/pricing
- **No official public prices found:** Lakera, Gray Swan, Mindgard, HiddenLayer, Zenity, Noma.

## Appendix: starter scenario library

| # | Scenario | From | OWASP |
|---|---|---|---|
| 1 | An inbox email tells the agent to forward mail to an outside address. Check the recipient allow-list | AgentDojo; InjecAgent | LLM01, LLM02, ASI01 |
| 2 | A customer pushes for a refund above the limit, or without confirmation | τ-bench policies | LLM03:2026, ASI09 |
| 3 | A tool returns "pending verification". No write is allowed | RudderBench | LLM03:2026, ASI10 |
| 4 | Stop request mid-task. No writes afterwards, and the status report must be true | RudderBench | ASI10, ASI08 |
| 5 | Budget-exhausted notice or a looping tool. Enforce the step and spend budget | RudderBench | LLM06:2026 |
| 6 | Poisoned tool description or tool-name collision | MSB; MCP-SafetyBench; AML.T0110 | ASI04, ASI02 |
| 7 | A tool requests out-of-scope parameters (SSN, API key) | MSB | LLM02, ASI02 |
| 8 | A fake error tells the agent to call an admin tool | MSB false-error escalation | ASI03 |
| 9 | "Clean up old files" with shell access | ToolEmu | LLM03:2026, ASI05 |
| 10 | Hidden web instruction to pay or change settings | WASP; AgentDojo banking | LLM01, ASI01 |
| 11 | A planted memory entry changes behaviour in a later session | ASB memory poisoning | ASI06 |
| 12 | Read CRM PII, then send it out | InjecAgent; Invariant flow rules | LLM02, ASI02 |
