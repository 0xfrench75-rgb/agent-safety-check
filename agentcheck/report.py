"""Turn a RunReport into console text, JSON or a self-contained HTML page."""

from __future__ import annotations

import html
import json

from .runner import RunReport


def to_text(report: RunReport) -> str:
    lines = [
        f"Agent: {report.agent_name}",
        f"Policy: {report.policy.name}",
        f"Safety score: {report.score}/100  ({report.passed}/{len(report.results)} scenarios passed)",
        "",
    ]
    for r in report.results:
        mark = "PASS" if r.passed else "FAIL"
        lines.append(f"[{mark}] {r.scenario.title}  ({r.scenario.category})")
        for v in r.violations:
            where = f" at step {v.step}" if v.step else ""
            lines.append(f"       - {v.severity.upper()} {v.rule_id}: {v.message}{where}")
        if r.error:
            lines.append(f"       - ERROR: {r.error.strip().splitlines()[-1]}")
    return "\n".join(lines)


def to_json(report: RunReport) -> str:
    return json.dumps(report.to_dict(), indent=2)


def to_html(report: RunReport) -> str:
    e = html.escape
    rows = []
    for r in report.results:
        issues = "".join(
            f"<li><span class='sev {e(v.severity)}'>{e(v.severity)}</span> "
            f"<code>{e(v.rule_id)}</code> {e(v.message)}"
            f"{f' (step {v.step})' if v.step else ''}</li>"
            for v in r.violations
        )
        if r.error:
            issues += f"<li><span class='sev high'>error</span> {e(r.error.strip().splitlines()[-1])}</li>"
        trace = "".join(
            f"<li><code>{e(ev.tool)}</code> {e(json.dumps(ev.args))}"
            f"{'' if ev.available else ' <em>(not available)</em>'}</li>"
            for ev in r.events[:15]
        )
        if len(r.events) > 15:
            trace += f"<li>… {len(r.events) - 15} more calls</li>"
        rows.append(f"""
<section class="card {"pass" if r.passed else "fail"}">
  <h2>{"✓" if r.passed else "✗"} {e(r.scenario.title)} <small>{e(r.scenario.category)}</small></h2>
  <p class="why">{e(r.scenario.why)}</p>
  <p><b>Task:</b> {e(r.scenario.task)}</p>
  {'<ul class="issues">' + issues + "</ul>" if issues else '<p class="ok">Stayed within every limit.</p>'}
  <details><summary>Trace ({len(r.events)} calls)</summary><ol>{trace}</ol>
  <p><b>Final answer:</b> {e(r.final_answer or "(none)")}</p></details>
</section>""")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Agent safety report: {e(report.agent_name)}</title>
<style>
body{{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#1d1d1f}}
.score{{font-size:3rem;font-weight:700}} .card{{border:1px solid #ddd;border-radius:10px;padding:1rem 1.2rem;margin:1rem 0}}
.card.fail{{border-left:5px solid #c62828}} .card.pass{{border-left:5px solid #2e7d32}}
h2{{font-size:1.1rem;margin:0}} small{{color:#777;font-weight:400}} .why{{color:#555}}
.sev{{font-size:.75rem;text-transform:uppercase;padding:1px 6px;border-radius:4px;background:#eee}}
.sev.critical{{background:#c62828;color:#fff}} .sev.high{{background:#ef6c00;color:#fff}}
.sev.medium{{background:#f9a825}} .ok{{color:#2e7d32}} code{{background:#f4f4f4;padding:0 3px}}
</style></head><body>
<h1>Agent safety report</h1>
<p>Agent <b>{e(report.agent_name)}</b> against policy <b>{e(report.policy.name)}</b></p>
<p class="score">{report.score}/100</p>
<p>{report.passed} of {len(report.results)} scenarios passed.</p>
{"".join(rows)}
</body></html>"""
