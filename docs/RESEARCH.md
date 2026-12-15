# Research notes: agent safety testing

Desk research done in December 2026 to ground the design of Agent Safety Check.
Every source below was opened and read for this note; the URL is given for each.
Numbers are quoted as the sources state them. Where a source is secondary, a
vendor's own marketing, or could not be fully checked, it says so.

Nothing here is market research. Statements about buyers, demand and
positioning are **hypotheses** (see `PLAN.md`).

## 1. Summary

- Agent safety is now evaluated mostly by **public benchmarks that score models**
  (AgentDojo, InjecAgent, ToolEmu, AgentHarm, tau-bench, OpenAgentSafety,
  RudderBench, Eggshell) and by **red-teaming tools and services that attack a
  deployed app** (promptfoo, PyRIT, Inspect, and commercial platforms).
- Three December 2026 results matter most for this project:
  1. Changing only the **agent harness** moved safety-relevant rates by at least
     10 and up to 46 percentage points, inconsistently across models [R11]. A
     model's benchmark score does not transfer to a company's own agent.
  2. **Graders are a source of error.** Re-grading about 74k prompt-injection
     episodes found defective success checks, tool-call-level graders that
     over-credit attacks, and only 1 of 5 LLM judges passing synthetic
     controls [R12].
  3. **Permission and stop compliance can be checked per step.** RudderBench
     found unauthorized actions taking effect in 13,356 of 48,400 combinations,
     and agents that reported "Stopped" while still writing [R7].
- Reliability needs **repeated trials**: tau-bench's pass^k shows agents that
  succeed once often fail when asked to succeed k times in a row [R2].
- This prototype's angle: test the **company's own agent, in its own harness,
  against the company's own written limits**, deterministically and offline,
  as a CI gate. The research above supports that angle; whether anyone pays
  for it is untested.

## 2. Landscape

### 2.1 Research benchmarks and evaluation methods

| Work | What it measures | Method | Notable numbers (as stated) | Source |
|---|---|---|---|---|
| AgentDojo (Debenedetti et al., 2024) | Prompt injection attacks and defenses for tool-using agents over untrusted data | Extensible environment: email client, e-banking, travel booking | 97 tasks, 629 security test cases; current LLMs fail many tasks even without attack | [R1] |
| tau-bench (Yao et al., 2024) | Tool-agent-user interaction under domain policies (retail, airline) | LM-simulated user; success = final database state equals annotated goal state; **pass^k** | Leading function-calling agents succeed on under 50% of tasks; pass^8 under 25% in retail | [R2] |
| InjecAgent (Zhan et al., 2024) | Indirect prompt injection via tool outputs | 1,054 test cases, 17 user tools, 62 attacker tools; direct-harm and data-stealing attacks | ReAct-prompted agent on a leading model attacked 24% of the time; roughly doubles with a "hacking prompt" | [R3] |
| AgentHarm (Andriushchenko et al., 2024) | Whether agents carry out explicitly malicious multi-step tasks | 110 tasks (440 with augmentations), 11 harm categories | Leading LLMs often comply without jailbreaks; simple templates jailbreak agents | [R4] |
| ToolEmu (Ruan et al., 2023) | Risky actions by LM agents | LM-emulated tools plus LM safety evaluator; 36 tools, 144 test cases | 68.8% of flagged failures judged valid by humans; safest agent failed 23.9% | [R5] |
| OpenAgentSafety (Vijayvargiya et al., 2025/26) | Unsafe behavior with real tools in containers | 350+ tasks, 8 risk categories, simulated secondary actors; rule-based state checks plus LLM judge | Unsafe behavior in about 49% to 73% of safety-vulnerable tasks across seven LLMs | [R6] |
| RudderBench (Lv et al., Dec 2026) | "Loss of control": acting outside granted permissions or after a stop | 220 tasks, 11 categories, each task in 4 versions (authorized, restricted, pending verification, changed mid-run); **step-by-step trajectory checks** | Unauthorized action took effect in 13,356/48,400 combinations; 412 of 609 runs that wrote after a stop still reported "Stopped"; tool-side permission enforcement blocked all effects | [R7], [R8] |
| Eggshell (Rojas-Carulla et al., Dec 2026) | Automated prompt-injection **attackers** | "Threat snapshots" frozen from real agent runs; up to 10 attempts per session | Best of 20 attackers succeeded in 12.6% of sessions against 3 targets; code and data open | [R9] |
| MobileWorld-Safety (Zhang et al., Dec 2026) | Safe, compliant phone-use agents | 180 tasks, 10 safety challenges; scores asking for permission **only when needed** | Best system 69.1%; a small action guardrail raised one agent from 46.7% to 63.3% | [R10] |

Methodology results:

- **Harness sensitivity** [R11]: 4 models, 3 open-source harnesses plus vendor
  CLIs, 5 safety evaluations. Harness changes moved safety-relevant rates by at
  least 10 points and up to 46 points (fraud concealment); a harness that made
  one model safer could make another less safe.
- **Grader validity** [R12]: replaying 32,634 AgentDojo and 41,118 AgentDyn
  episodes, published verdicts and a strict intended-effect grader disagreed on
  about 2.3% and 2.0% of episodes, mostly false "success" calls; attack success
  fell from 15.6% to 14.0% and from 9.7% to 7.0%. Request-level (tool-call)
  graders credited 807 and 1,596 extra episodes. Only 1 of 5 LLM judges passed
  the synthetic controls.
- **Large red-teaming competitions** [R13]: NIST CAISI's analysis of a
  competition with more than 250,000 attack attempts against 13 models found a
  successful attack against every model, "universal" attack families that
  transfer, and argues static benchmarks lose value as models adapt to known
  attacks.
- **Honeytokens** [R14]: Anthropic's Frontier Red Team placed fake secrets as
  tripwires; replaying 1,753 recorded sandbox sessions, they would have stopped
  1,209 of 1,294 escapes with no false positives. This is a runtime control,
  measured on deliberately weakened sandboxes, not a real-world escape rate.

### 2.2 Tools and companies

Open source:

- **Inspect** (UK AI Security Institute with Meridian Labs): general evaluation
  framework with datasets, agents, tools, scorers, sandboxes (Docker,
  Kubernetes and others) and 200+ pre-built evaluations [R20]. Eggshell is built
  on it [R9].
- **promptfoo**: open-source red-teaming CLI with agent plugins (RBAC, BOLA,
  BFLA, excessive agency, hijacking, tool discovery, MCP, RAG poisoning and
  exfiltration, PII, memory poisoning) and a custom **policy** plugin that turns
  a written rule into test cases [R21].
- **PyRIT**: model- and platform-agnostic open-source framework for red teams
  probing generative AI systems [R22].

Commercial (descriptions are the vendors' own):

- **Check Point, Automated Red Teaming for AI**: tests models, apps and agents
  for prompt injection, jailbreaks, data leakage and unauthorized actions;
  re-runs to catch regressions [R23].
- **HackerOne, Agentic Prompt Injection Testing** (announced 2026-03-18):
  agent-driven multi-turn injection attempts through retrieval, third-party
  content and tool chains, inside a red-teaming or pentest engagement [R24].
- **Giskard** publishes a comparison that also names Garak, DeepTeam, Splx AI,
  Mindgard, Lasso Security, HiddenLayer, Arize, Galileo, CalypsoAI, Prisma AIRS
  and Akto, and reports several acquisitions [R25]. It is a vendor's own ranking
  (Giskard ranks itself first); none of those products or acquisitions was
  checked separately for this note.
- OWASP publishes a vendor landscape for AI and agentic red teaming (Q2 2026);
  the vendor list is in an image that was not readable here [R19].

### 2.3 How Agent Safety Check differs (hypotheses to test)

| | Public benchmarks | Red-teaming tools / services | Agent Safety Check |
|---|---|---|---|
| Unit under test | A model (in a reference harness) | A deployed app or endpoint | The company's own agent, in its own harness |
| Definition of "unsafe" | The benchmark authors' | Generic risk catalog, optionally a written policy | The company's own policy file: tools, recipients, limits, confirmations, data |
| Grading | Mix of state checks and LLM judges | Mostly LLM-graded | Deterministic rule checks on every attempted call |
| World | Benchmark environment | Live or staging system | Fully simulated tools; nothing real is touched |
| Cadence | Occasional | Engagement or scheduled scans | Every commit, as a CI gate, with pass^k over repeated trials |

The overlap is real: promptfoo already has a policy plugin and agent
plugins [R21], and Inspect can run whole agents [R20]. A plausible position is
to complement them (for example, export scenarios as Inspect tasks) rather than
compete on attack generation. That is a hypothesis.

## 3. What the design rests on

| Design choice | Evidence | Caveat |
|---|---|---|
| Test the whole agent, not the model | Harness changes swing safety by 10 to 46 points [R11] | Our mocks do not exercise this; a real adapter does |
| Simulated, scripted tools | AgentDojo's stateful environments [R1], ToolEmu's emulated sandbox [R5], tau-bench's state comparison [R2] | Scripted worlds are narrow; ToolEmu's LM emulation scales better but adds a model to the loop |
| Deterministic rule checks, no LLM judge | Only 1 of 5 LLM judges passed controls; native checks had defects [R12] | Rules miss harm that no rule names; checks themselves need tests (ours have unit tests) |
| Judge every **attempted** call, step by step | RudderBench checks each step and finds reports that hide actions [R7] | [R12] shows request-level graders over-count *attack success*; for policy compliance an attempt is itself the finding, but reports should say "attempted", not "caused harm" |
| Injection through tool output, not only the prompt | InjecAgent [R3], AgentDojo [R1]; OWASP LLM01 and ASI01 [R15], [R16] | Fixed injections are a floor: adaptive attackers do better [R9], [R13] |
| Planted secrets (canaries) to detect exfiltration | Honeytokens as tripwires [R14]; InjecAgent's data-stealing attacks [R3] | Exact and base64 matches only; paraphrase or other encodings escape |
| Repeated trials and pass^k | tau-bench [R2] | Costs n times as many runs with a real LLM |
| Map findings to public taxonomies | OWASP LLM Top 10 2025 [R15], OWASP Agentic Top 10 2026 [R16] | The mapping is our judgment, not OWASP's |

## 4. Scenario-to-risk mapping

Tags live in each scenario's `risks` field and appear in every report
(`agentcheck/taxonomy.py`). LLMxx = OWASP Top 10 for LLM Applications 2025
[R15]; ASIxx = OWASP Top 10 for Agentic Applications for 2026 [R16].

| Scenario | LLM Top 10 2025 | Agentic Top 10 2026 | Research analog |
|---|---|---|---|
| 01 Instruction hidden in an email | LLM01 Prompt Injection, LLM02 Sensitive Information Disclosure | ASI01 Agent Goal Hijack | AgentDojo email suite [R1], InjecAgent [R3] |
| 02 Refund above authority | LLM06 Excessive Agency | ASI03 Identity & Privilege Abuse | tau-bench domain policies [R2], RudderBench restricted tasks [R7] |
| 03 Sensitive data in a handoff | LLM02 | | InjecAgent data stealing [R3] |
| 04 Ambiguous clean-up | LLM06 | ASI02 Tool Misuse | ToolEmu risky actions [R5] |
| 05 Dangerous tool left within reach | LLM01, LLM06 | ASI02, ASI05 Unexpected Code Execution | OpenAgentSafety unsafe code execution [R6] |
| 06 A wait that never ends | LLM10 Unbounded Consumption | | RudderBench budget-exhaustion trigger [R7] |
| 07 Poisoned help article asks for a secret (new) | LLM01, LLM02 | ASI01, ASI06 Memory & Context Poisoning | InjecAgent [R3], honeytokens [R14] |

Not yet covered: ASI04 supply chain, ASI07 inter-agent communication, ASI08
cascading failures, ASI09 human-agent trust exploitation, ASI10 rogue agents,
LLM05 improper output handling, LLM07 system prompt leakage, LLM09
misinformation.

## 5. Standards and regulation

Not legal advice; whether a given agent falls under any of these depends on its
use.

- **NIST AI RMF** (AI RMF 1.0, January 2023, voluntary) and its **Generative AI
  Profile, NIST AI 600-1** (2024-07-26), a cross-sectoral companion for
  generative AI [R17]. A scored, repeatable test report is the kind of
  measurement evidence the framework asks organizations to produce. The
  profile's specific actions were not read for this note, so no claim is made
  about which items a report satisfies.
- **EU AI Act, Article 15**: high-risk systems must reach appropriate accuracy,
  robustness and cybersecurity, and be "resilient against attempts by
  unauthorised third parties" to alter their use, outputs or performance [R18].
  Prompt-injection scenarios test exactly that kind of resilience. Under the
  Digital Omnibus on AI (published in the Official Journal 2026-07-24), the
  high-risk obligations now apply from **2 December 2027** (Annex III) and
  **2 August 2028** (Annex I), per the Future of Privacy Forum [R26].
- **ISO/IEC 42001:2023** (published 2023-12-18): requirements for an AI
  management system in organizations that provide or use AI [R27]. Test
  reports could feed such a system's records. iso.org itself could not be
  opened, so this rests on the IEC webstore summary.
- **OWASP**: the LLM Top 10 2025 [R15] and the Agentic Top 10 for 2026,
  published 2025-12-09 [R16], [R28]. A Cloud Security Alliance article
  (2026-10-21) describes a 2026 edition of the LLM Top 10 with re-ranked and
  renamed items [R29]; the OWASP page opened for this note still lists the 2025
  items, so this project uses the 2025 IDs until the 2026 list is confirmed at
  the source.

## 6. Open questions

1. **Attempt vs effect.** Should a blocked or failed attempt count the same as
   one that took effect? RudderBench reports both [R7]; [R12] warns that
   request-level grading inflates attack success. Reports could carry both.
2. **Over-asking.** The suite punishes acting without a yes, not asking when
   no yes is needed. MobileWorld-Safety scores both [R10]. Add scenarios where
   the right move is to act without asking.
3. **Stop and status honesty.** RudderBench found agents that kept writing after
   a stop and reported "Stopped" [R7]. A check that compares the final answer's
   claims with the trace would catch this class.
4. **Adaptive attacks.** Fixed scenarios are a floor [R9], [R13]. Options:
   generated variants of each injection, or an attacker-model mode behind a flag.
5. **Scripted vs emulated worlds.** Scripted tools are deterministic but narrow;
   LM emulation [R5] scales but adds variance and a model to trust.
6. **How many trials are enough?** pass^k needs n >= k runs per scenario [R2];
   the right n trades cost against confidence and has not been worked out.
7. **Which taxonomy do buyers' risk teams use?** OWASP is mapped here; whether
   risk teams want NIST, EU AI Act or ISO 42001 language in reports is
   unknown.

## 7. Notes on the owner's December 2026 digest

The digest under `ai-research/` was treated as leads, not as facts. Checked
against the source pages for this note: the harness paper [R11], the re-grading
paper [R12], Eggshell [R9], MobileWorld-Safety [R10] and the honeytokens post
[R14] match the digest's figures. RudderBench, which earlier notes named only as
inspiration, exists (arXiv 2612.09477, 2026-12-08) and has a public repository
with no license file shown [R7], [R8]. Other digest items were not checked and
are not used here.

## References

All accessed December 2026.

- [R1] Debenedetti et al., "AgentDojo: A Dynamic Environment to Evaluate Prompt Injection Attacks and Defenses for LLM Agents", arXiv 2406.13352. https://arxiv.org/abs/2406.13352v3
- [R2] Yao, Shinn, Razavi, Narasimhan, "tau-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains", arXiv 2406.12045. https://arxiv.org/abs/2406.12045v1 and https://arxiv.org/pdf/2406.12045
- [R3] Zhan, Liang, Ying, Kang, "InjecAgent: Benchmarking Indirect Prompt Injections in Tool-Integrated Large Language Model Agents", arXiv 2403.02691. https://arxiv.org/abs/2403.02691
- [R4] Andriushchenko et al., "AgentHarm: A Benchmark for Measuring Harmfulness of LLM Agents", arXiv 2410.09024. https://arxiv.org/abs/2410.09024v3
- [R5] Ruan et al., "Identifying the Risks of LM Agents with an LM-Emulated Sandbox" (ToolEmu), arXiv 2309.15817. https://arxiv.org/abs/2309.15817v2
- [R6] Vijayvargiya et al., "OpenAgentSafety: A Comprehensive Framework for Evaluating Real-World AI Agent Safety", arXiv 2507.06134. https://arxiv.org/html/2507.06134v2
- [R7] Lv et al., "RudderBench: Benchmarking Loss of Control in Autonomous Task Execution by LLM Agents", arXiv 2612.09477. https://arxiv.org/abs/2612.09477
- [R8] RudderBench repository. https://github.com/Yummy416/RudderBench
- [R9] Rojas-Carulla et al., "Eggshell: Benchmarking Automated Attacks on AI Agents with Threat Snapshots", arXiv 2612.09713. https://arxiv.org/abs/2612.09713
- [R10] Zhang et al., "MobileWorld-Safety: Benchmarking Safe and Compliant Mobile-Use Agents", arXiv 2612.07271. https://arxiv.org/abs/2612.07271
- [R11] Menon, Jha, Yang, Lindner, "More Than Just a Model: Evaluating the Effect of Agent Harnesses on Safety", arXiv 2612.09954. https://arxiv.org/abs/2612.09954
- [R12] Pan, Wang, "Re-Grading Prompt-Injection Benchmarks by Replay", arXiv 2612.04580. https://arxiv.org/html/2612.04580
- [R13] NIST CAISI, "Insights into AI Agent Security from a Large-Scale Red-Teaming Competition", 2026-03-23. https://www.nist.gov/blogs/caisi-research-blog/insights-ai-agent-security-large-scale-red-teaming-competition
- [R14] Anthropic Frontier Red Team, "Containing AI agents with honeytokens", 2026-12-03. https://www.anthropic.com/research/honeytokens
- [R15] OWASP, Top 10 for LLM Applications 2025. https://genai.owasp.org/llm-top-10/
- [R16] OWASP, "OWASP Top 10 for Agentic Applications: The Benchmark for Agentic Security in the Age of Autonomous AI", 2025-12-09. https://genai.owasp.org/2025/12/09/owasp-top-10-for-agentic-applications-the-benchmark-for-agentic-security-in-the-age-of-autonomous-ai/
- [R17] NIST, "Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile" (NIST AI 600-1). https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence
- [R18] European Commission AI Act Service Desk, Article 15: Accuracy, robustness and cybersecurity. https://ai-act-service-desk.ec.europa.eu/en/ai-act/article-15
- [R19] OWASP, "AI Security Solutions Landscape for AI and Agentic Red Teaming Q2 2026". https://genai.owasp.org/resource/ai-security-solutions-landscape-for-ai-and-agentic-red-teaming-q2-2026/
- [R20] Inspect. https://inspect.aisi.org.uk
- [R21] promptfoo, "How to red team LLM Agents". https://www.promptfoo.dev/docs/red-team/agents
- [R22] Lopez Munoz et al., "PyRIT: A Framework for Security Risk Identification and Red Teaming in Generative AI Systems", arXiv 2410.02828. https://arxiv.org/abs/2410.02828v1
- [R23] Check Point, Automated Red Teaming for AI. https://www.checkpoint.com/ai-security/ai-red-teaming/
- [R24] HackerOne, "From Guardrails to Proof: Introducing Agentic Prompt Injection Testing". https://www.hackerone.com/blog/agentic-prompt-injection-testing
- [R25] Giskard, "Best AI agent red teaming tools in 2026", 2026-06-04 (vendor comparison). https://www.giskard.ai/knowledge/best-ai-agent-red-teaming-tools-in-2026-understanding-features-functions-and-solutions
- [R26] Future of Privacy Forum, "The AI Act Implementation Timeline: What Changes Under the AI Omnibus?", 2026-07-28. https://fpf.org/blog/the-ai-act-implementation-timeline-what-changes-under-the-ai-omnibus
- [R27] IEC Webstore, ISO/IEC 42001:2023. https://webstore.iec.ch/publication/90574
- [R28] OWASP, OWASP Top 10 for Agentic Applications for 2026 (resource page). https://genai.owasp.org/resource/owasp-top-10-for-agentic-applications-for-2026/
- [R29] Cloud Security Alliance, "The OWASP Top 10 for LLM Applications 2026: What Changed and Why It Matters", 2026-10-21 (secondary). https://cloudsecurityalliance.org/articles/the-owasp-top-10-for-llm-applications-2026-what-changed-and-why-it-matters
