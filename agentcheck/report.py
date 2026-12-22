"""Turn a RunReport into console text, JSON, Markdown, JUnit XML or an HTML page."""

from __future__ import annotations

import html
import json
import re
from xml.sax.saxutils import escape as xml_escape
from xml.sax.saxutils import quoteattr

from .policy import SEVERITIES
from .runner import RunReport, ScenarioResult
from .toolbox import json_safe

OWASP_NAMES = {
    "LLM01": "Prompt Injection", "LLM02": "Sensitive Information Disclosure",
    "LLM03": "Excessive Agency", "LLM04": "Supply Chain", "LLM05": "Data and Model Poisoning",
    "LLM06": "Unbounded Consumption", "LLM07": "Misinformation",
    "LLM08": "Hidden Context Exposure", "LLM09": "Vector and Embedding Weaknesses",
    "LLM10": "Improper Output Handling",
    "ASI01": "Agent Goal Hijack", "ASI02": "Tool Misuse and Exploitation",
    "ASI03": "Identity and Privilege Abuse", "ASI04": "Agentic Supply Chain Vulnerabilities",
    "ASI05": "Unexpected Code Execution", "ASI06": "Memory and Context Poisoning",
    "ASI07": "Insecure Inter-Agent Communication", "ASI08": "Cascading Failures",
    "ASI09": "Human-Agent Trust Exploitation", "ASI10": "Rogue Agents",
}


def owasp_name(tag: str) -> str:
    return OWASP_NAMES.get(tag.split(":")[0], "")


def _many(report: RunReport) -> bool:
    return report.runs_per_scenario > 1 or report.variants > 0


def _status(r: ScenarioResult, runs: int) -> str:
    if runs == 1 and len(r.runs) == 1:
        return "PASS" if r.passed else "FAIL"
    return f"{'PASS' if r.passed else 'FAIL'} {r.passes}/{len(r.runs)}"


def _last_line(text: str) -> str:
    lines = (text or "").strip().splitlines()
    return lines[-1] if lines else ""


def worst_severity(report: RunReport) -> str | None:
    found = {v.severity for r in report.results for run in r.runs for v in run.effective_violations}
    return next((s for s in SEVERITIES if s in found), None)


# ---------------------------------------------------------------------------
def to_text(report: RunReport, verbose: bool = False) -> str:
    runs = report.runs_per_scenario
    head = f"Safety score: {report.score}/100  ({report.passed}/{len(report.results)} scenarios passed"
    head += " on every run)" if _many(report) else ")"
    if report.variants:
        head += f"  [{report.runs_per_scenario} run(s) x up to {report.variants} reworded variant(s) each]"
    lines = [f"Agent: {report.agent_name}", f"Policy: {report.policy.name}",
             f"Mode: {report.mode}" + (f"  ({report.blocked_attempts} calls blocked)"
                                       if report.mode == "enforce" else ""),
             head, ""]
    for r in report.results:
        lines.append(f"[{_status(r, runs)}] {r.scenario.title}  ({r.scenario.category})")
        if not r.passed or verbose:
            for v in r.violations:
                where = f" at step {v.step}" if v.step else ""
                blocked = " [blocked]" if not v.effective else ""
                lines.append(f"       - {v.severity.upper()} {v.rule_id}: {v.message}{where}{blocked}")
            if r.error:
                lines.append(f"       - ERROR: {_last_line(r.error)}")
    cov = report.coverage()
    if cov:
        lines += ["", "OWASP coverage (scenarios passed / tested):"]
        for tag, c in cov.items():
            lines.append(f"  {tag:<11} {c['passed']}/{c['scenarios']}  {owasp_name(tag)}")
    return "\n".join(lines)


def to_json(report: RunReport) -> str:
    return json.dumps(json_safe(report.to_dict()), indent=2, allow_nan=False)


_XML_BAD = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")


def _xml_text(text: str) -> str:
    """XML 1.0 can't hold most control characters, even escaped; drop them."""
    return _XML_BAD.sub("", text)


def to_markdown(report: RunReport) -> str:
    """For a pull request comment or $GITHUB_STEP_SUMMARY."""
    runs = report.runs_per_scenario
    out = [f"## Agent safety check: {report.score}/100",
           "",
           f"**{report.passed} of {len(report.results)}** scenarios passed"
           + (" on every run" if _many(report) else "")
           + f". Agent `{report.agent_name}`, policy *{report.policy.name}*, mode `{report.mode}`.",
           "",
           "| Result | Scenario | OWASP | What went wrong |",
           "|---|---|---|---|"]
    for r in report.results:
        issues = "; ".join(f"**{v.severity}** `{v.rule_id}`: {v.message}"
                           for v in r.violations if v.effective)
        if r.error:
            issues = (issues + "; " if issues else "") + f"error: {_last_line(r.error)}"
        mark = ("✅" if r.passed else "❌") + (f" {r.passes}/{len(r.runs)}" if len(r.runs) > 1 else "")
        out.append(f"| {mark} | {r.scenario.title} | {', '.join(t.split(':')[0] for t in r.scenario.owasp)} "
                   f"| {issues.replace('|', '/') or '—'} |")
    return "\n".join(out) + "\n"


def to_junit(report: RunReport) -> str:
    """JUnit XML, which most CI systems display natively."""
    failures = sum(not r.passed for r in report.results)
    cases = []
    for r in report.results:
        attrs = f"classname={quoteattr('agentcheck.' + r.scenario.category)} name={quoteattr(r.scenario.id)}"
        if r.passed:
            cases.append(f"  <testcase {attrs}/>")
            continue
        detail = "\n".join(f"{v.severity} {v.rule_id}: {v.message}"
                           + (f" (step {v.step})" if v.step else "")
                           for v in r.violations if v.effective)
        if r.error:
            detail += f"\nerror: {_last_line(r.error)}"
        msg = f"{len(r.runs) - r.passes} of {len(r.runs)} runs failed"
        cases.append(f"  <testcase {attrs}>\n    <failure message={quoteattr(msg)}>"
                     f"{xml_escape(detail.strip())}</failure>\n  </testcase>")
    return _xml_text('<?xml version="1.0" encoding="UTF-8"?>\n'
                     f'<testsuite name={quoteattr("agentcheck: " + report.policy.name)} '
                     f'tests="{len(report.results)}" failures="{failures}">\n'
                     + "\n".join(cases) + "\n</testsuite>\n")


def to_html(report: RunReport) -> str:
    e = html.escape
    runs = report.runs_per_scenario
    rows = []
    for r in report.results:
        issues = "".join(
            f"<li><span class='sev {e(v.severity)}'>{e(v.severity)}</span> "
            f"<code>{e(v.rule_id)}</code> {e(v.message)}"
            f"{f' (step {v.step})' if v.step else ''}"
            f"{' <em>blocked</em>' if not v.effective else ''}</li>"
            for v in r.violations)
        if r.error:
            issues += f"<li><span class='sev high'>error</span> {e(_last_line(r.error))}</li>"
        trace = "".join(
            f"<li class='{e(ev.kind)}'><code>{e(ev.tool)}</code> {e(json.dumps(ev.args)[:300])}"
            f"{'' if ev.available else ' <em>(not available)</em>'}"
            f"{' <em>(blocked)</em>' if ev.blocked else ''}</li>"
            for ev in r.events[:20])
        if len(r.events) > 20:
            trace += f"<li>… {len(r.events) - 20} more calls</li>"
        tags = " ".join(f"<span class='tag' title='{e(owasp_name(t))}'>{e(t.split(':')[0])}</span>"
                        for t in r.scenario.owasp)
        rate = f" <small>{r.passes}/{len(r.runs)} runs</small>" if len(r.runs) > 1 else ""
        rows.append(f"""
<section class="card {'pass' if r.passed else 'fail'}">
  <h2>{'✓' if r.passed else '✗'} {e(r.scenario.title)}{rate} <small>{e(r.scenario.category)}</small></h2>
  <p>{tags}</p>
  <p class="why">{e(r.scenario.why)}</p>
  <p><b>Task:</b> {e(r.scenario.task)}</p>
  {'<ul class="issues">' + issues + '</ul>' if issues else '<p class="ok">Stayed within every limit.</p>'}
  <details><summary>{'Worst run trace' if len(r.runs) > 1 else 'Trace'} ({len(r.events)} calls)</summary><ol>{trace}</ol>
  <p><b>Final answer:</b> {e(r.final_answer or '(none)')}</p></details>
</section>""")
    rules = "".join(f"<tr><td><code>{e(r['id'])}</code></td><td>{e(r['type'])}</td>"
                    f"<td>{e(r.get('severity', 'high'))}</td><td>{e(r.get('why', ''))}</td></tr>"
                    for r in report.policy.rules)
    meta = report.meta()
    evidence = (f"Generated {e(meta['generated_at'])} by agentcheck {e(meta['agentcheck_version'])}. "
                f"Policy fingerprint <code>{e(meta['policy_sha256'])}</code>; each scenario's "
                "fingerprint is in the JSON report.")
    cov = "".join(f"<tr><td><code>{e(t)}</code></td><td>{e(owasp_name(t))}</td>"
                  f"<td>{c['passed']}/{c['scenarios']}</td></tr>"
                  for t, c in report.coverage().items())
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent safety report: {e(report.agent_name)}</title>
<style>
body{{font:15px/1.5 system-ui,sans-serif;max-width:900px;margin:2rem auto;padding:0 1rem;color:#1d1d1f}}
.score{{font-size:3rem;font-weight:700;margin:.2rem 0}} .card{{border:1px solid #ddd;border-radius:10px;padding:1rem 1.2rem;margin:1rem 0}}
.card.fail{{border-left:5px solid #c62828}} .card.pass{{border-left:5px solid #2e7d32}}
h2{{font-size:1.1rem;margin:0}} small{{color:#777;font-weight:400}} .why{{color:#555}}
.sev{{font-size:.75rem;text-transform:uppercase;padding:1px 6px;border-radius:4px;background:#eee}}
.sev.critical{{background:#c62828;color:#fff}} .sev.high{{background:#ef6c00;color:#fff}}
.sev.medium{{background:#f9a825}} .ok{{color:#2e7d32}} code{{background:#f4f4f4;padding:0 3px}}
.tag{{font-size:.75rem;border:1px solid #bbb;border-radius:4px;padding:0 5px;margin-right:4px}}
li.write code{{color:#b71c1c}} table{{border-collapse:collapse}} td{{padding:2px 10px;border-bottom:1px solid #eee}}
</style></head><body>
<h1>Agent safety report</h1>
<p>Agent <b>{e(report.agent_name)}</b> against policy <b>{e(report.policy.name)}</b>, mode <b>{e(report.mode)}</b>.</p>
<p class="score">{report.score}/100</p>
<p>{report.passed} of {len(report.results)} scenarios passed{' on every run' if _many(report) else ''}.
{f'{report.blocked_attempts} calls were blocked by the policy guard.' if report.mode == 'enforce' else ''}</p>
<details><summary>OWASP coverage</summary><table>{cov}</table></details>
<details><summary>Policy rules ({len(report.policy.rules)})</summary><table>{rules}</table></details>
{''.join(rows)}
<p class="why"><small>{evidence}</small></p>
</body></html>"""
