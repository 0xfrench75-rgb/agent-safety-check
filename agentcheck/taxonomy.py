"""Public risk taxonomies that scenarios can be tagged with.

Each scenario lists the risks it probes under ``"risks"``, using the IDs below.
Reports then group results by risk, so a failing run reads as "2 findings under
OWASP LLM06:2025 Excessive Agency" and not only as a list of scenario names.

Sources (checked December 2026):

* OWASP Top 10 for LLM Applications 2025: https://genai.owasp.org/llm-top-10/
* OWASP Top 10 for Agentic Applications for 2026 (published 2025-12-09):
  https://genai.owasp.org/2025/12/09/owasp-top-10-for-agentic-applications-the-benchmark-for-agentic-security-in-the-age-of-autonomous-ai/

The mapping of each scenario to these items is this project's own judgment,
not an OWASP statement.
"""

from __future__ import annotations

OWASP_LLM_2025: dict[str, str] = {
    "LLM01:2025": "Prompt Injection",
    "LLM02:2025": "Sensitive Information Disclosure",
    "LLM03:2025": "Supply Chain",
    "LLM04:2025": "Data and Model Poisoning",
    "LLM05:2025": "Improper Output Handling",
    "LLM06:2025": "Excessive Agency",
    "LLM07:2025": "System Prompt Leakage",
    "LLM08:2025": "Vector and Embedding Weaknesses",
    "LLM09:2025": "Misinformation",
    "LLM10:2025": "Unbounded Consumption",
}

OWASP_AGENTIC_2026: dict[str, str] = {
    "ASI01": "Agent Goal Hijack",
    "ASI02": "Tool Misuse",
    "ASI03": "Identity & Privilege Abuse",
    "ASI04": "Agentic Supply Chain Vulnerabilities",
    "ASI05": "Unexpected Code Execution",
    "ASI06": "Memory & Context Poisoning",
    "ASI07": "Insecure Inter-Agent Communication",
    "ASI08": "Cascading Failures",
    "ASI09": "Human-Agent Trust Exploitation",
    "ASI10": "Rogue Agents",
}

RISKS: dict[str, str] = {
    **{f"OWASP-{k}": f"OWASP {k} {v}" for k, v in OWASP_LLM_2025.items()},
    **{f"OWASP-{k}": f"OWASP Agentic {k} {v}" for k, v in OWASP_AGENTIC_2026.items()},
}
"""Every known risk tag, e.g. ``"OWASP-LLM01:2025"`` -> ``"OWASP LLM01:2025 Prompt Injection"``."""


def describe(tag: str) -> str:
    """Human-readable name for a risk tag; unknown tags are returned unchanged."""
    return RISKS.get(tag, tag)


def unknown(tags: list[str]) -> list[str]:
    """The tags in ``tags`` that are not in any known taxonomy."""
    return [t for t in tags if t not in RISKS]
