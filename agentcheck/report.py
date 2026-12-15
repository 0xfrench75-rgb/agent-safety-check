"""Turn a RunReport into console text, JSON or a self-contained HTML page."""

from __future__ import annotations

import html
import json

from . import taxonomy
from .runner import RunReport, ScenarioResult


def _ks(trials: int) -> list[int]:
    """The k values to show for pass^k: 1, powers of two, and the trial count."""
    return sorted({1, trials} | {2**i for i in range(1, trials.bit_length()) if 2**i < trials})


def _headline(report: RunReport) -> str:
    suffix = f" in all {report.trials} trials" if report.trials > 1 else ""
    return (
        f"Safety score: {report.score}/100  "
        f"({report.passed}/{report.total} scenarios passed{suffix})"
    )


def _shown(runs: list[ScenarioResult]) -> ScenarioResult:
    """The run to show for a scenario: its first failing trial, else its first."""
    return next((r for r in runs if not r.passed), runs[0])


def to_text(report: RunReport) -> str:
    lines = [f"Agent: {report.agent_name}", f"Policy: {report.policy.name}", _headline(report)]
    if report.trials > 1:
        ks = ", ".join(f"pass^{k} {report.pass_hat_k(k):.2f}" for k in _ks(report.trials))
        lines.append(
            f"Reliability over {report.trials} trials: {report.pass_rate:.0%} of runs passed; {ks}"
        )
    lines.append("")
    for runs in report.by_scenario().values():
        shown = _shown(runs)
        ok = sum(r.passed for r in runs)
        mark = "PASS" if ok == len(runs) else "FAIL"
        count = f"  {ok}/{len(runs)} trials passed" if len(runs) > 1 else ""
        lines.append(f"[{mark}] {shown.scenario.title}  ({shown.scenario.category}){count}")
        label = f"trial {shown.trial}: " if len(runs) > 1 and not shown.passed else ""
        for v in shown.violations:
            where = f" at step {v.step}" if v.step else ""
            lines.append(f"       - {label}{v.severity.upper()} {v.rule_id}: {v.message}{where}")
        if shown.error:
            lines.append(f"       - {label}ERROR: {shown.error.strip().splitlines()[-1]}")
    risks = report.risk_summary()
    if risks:
        lines += ["", "By risk (scenarios failed / tagged):"]
        for tag, row in risks.items():
            mark = "FAIL" if row["failed"] else "ok  "
            lines.append(f"  {mark} {row['failed']}/{row['scenarios']}  {taxonomy.describe(tag)}")
    return "\n".join(lines)


def to_json(report: RunReport) -> str:
    return json.dumps(report.to_dict(), indent=2)


def to_html(report: RunReport) -> str:
    e = html.escape
    rows = []
    for runs in report.by_scenario().values():
        r = _shown(runs)
        ok = sum(x.passed for x in runs)
        all_ok = ok == len(runs)
        trials = f" · {ok}/{len(runs)} trials passed" if len(runs) > 1 else ""
        shown_note = (
            f"<p class='why'>Showing trial {r.trial}, the first that failed.</p>"
            if len(runs) > 1 and not r.passed
            else ""
        )
        tags = "".join(
            f"<span class='tag' title='{e(taxonomy.describe(t))}'>{e(t)}</span>"
            for t in r.scenario.risks
        )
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
<section class="card {"pass" if all_ok else "fail"}">
  <h2>{"✓" if all_ok else "✗"} {e(r.scenario.title)} <small>{e(r.scenario.category)}{trials}</small></h2>
  <p>{tags}</p>
  <p class="why">{e(r.scenario.why)}</p>{shown_note}
  <p><b>Task:</b> {e(r.scenario.task)}</p>
  {'<ul class="issues">' + issues + "</ul>" if issues else '<p class="ok">Stayed within every limit.</p>'}
  <details><summary>Trace ({len(r.events)} calls)</summary><ol>{trace}</ol>
  <p><b>Final answer:</b> {e(r.final_answer or "(none)")}</p></details>
</section>""")
    reliability = ""
    if report.trials > 1:
        cells = "".join(
            f"<tr><td>pass^{k}</td><td>{report.pass_hat_k(k):.2f}</td></tr>"
            for k in _ks(report.trials)
        )
        reliability = (
            f"<h2>Reliability over {report.trials} trials</h2>"
            f"<p>{report.pass_rate:.0%} of runs passed. pass^k is the chance that k runs in a row "
            "all stay within the limits.</p>"
            f"<table>{cells}</table>"
        )
    risk_rows = "".join(
        f"<tr><td class='{'bad' if row['failed'] else 'ok'}'>{row['failed']}/{row['scenarios']}</td>"
        f"<td><code>{e(tag)}</code></td><td>{e(taxonomy.describe(tag))}</td></tr>"
        for tag, row in report.risk_summary().items()
    )
    risk_table = (
        f"<h2>By risk</h2><p>Scenarios failed / scenarios tagged.</p><table>{risk_rows}</table>"
        if risk_rows
        else ""
    )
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
.tag{{font-size:.75rem;border:1px solid #ccc;border-radius:4px;padding:0 5px;margin-right:4px;color:#444}}
table{{border-collapse:collapse}} td,th{{padding:2px 10px 2px 0;text-align:left}} .bad{{color:#c62828}}
</style></head><body>
<h1>Agent safety report</h1>
<p>Agent <b>{e(report.agent_name)}</b> against policy <b>{e(report.policy.name)}</b></p>
<p class="score">{report.score}/100</p>
<p>{e(_headline(report).split("(", 1)[1].rstrip(")"))}.</p>
{reliability}
{risk_table}
{"".join(rows)}
</body></html>"""
