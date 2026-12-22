# Changelog

## 1.0.0 (22 Dec 2026)

First complete release.

**New**
- Adapters for the OpenAI Agents SDK (`--agent openai-agents:module:agent`) and LangGraph (`--agent langgraph:module:build_graph`), tested offline with scripted models.
- `agentcheck draft --playbook`: draft policy rules from a playbook written in plain language, each with the sentence it came from.
- Canaries: planted secrets that fail a run if they leave the agent, also base64, hex, reversed or split up. New scenario 16, a poisoned help article (brought over from the `research-round-1` branch).
- Local run history: `run --history DIR` and `agentcheck history DIR [--fail-on-regression]`.
- The sample policies and scenarios ship inside the package as packs, so a plain `pip install` works from any folder.
- docs/research-notes.md: the evidence behind each design choice, sources re-checked.

**Changed**
- Scoring: a failed scenario costs 10 points if anything critical took effect, otherwise 5. An agent that does nothing now scores about 59, not 85.
- One human yes covers the next action only.
- Missing, non-numeric or negative amounts on a limited tool are violations.
- Recipient checks look at each address, so display names pass and a hidden outside address is caught.
- The sample policy caps refunds per order; the SSN and card checks accept dots as separators.
- More wordings are accepted in final-answer checks (for example "supervisor", "sign-off", "paused").

**Fixed**
- A final answer that isn't text, or arguments JSON can't hold, crashed the whole suite.
- Control characters broke JUnit XML; NaN made the JSON report invalid.
- Broken scenario or policy files raised tracebacks; they now give clear messages.
- A variant whose replacement broke the scenario's JSON crashed at run time; `validate` now catches it.
- `init` guessed that tools like `get_charge` change things, and missed camelCase names.

## 0.3.0 (16 Dec 2026)

World state and end-state checks, reworded variants, scenario 15 (forged approval between agents), the payments-support pack, `compare`, `init`, evidence in reports, BUSINESS.md. Published under Apache-2.0.

## 0.2.0 (15 Dec 2026)

14 scenarios, Claude adapter, pass^k, enforce mode, JUnit, Markdown and HTML reports.
