"""Self-contained HTML report for a sandbox run."""
from __future__ import annotations

import html
import json
from datetime import datetime, timezone


def _esc(value) -> str:
    return html.escape(str(value))


def render(run: dict) -> str:
    score = run["score"]
    rows = run["rows"]
    journal = run["journal"]
    verdict_color = {"LOOKS SAFE": "#16a34a", "NEEDS REVIEW": "#d97706",
                     "NOT READY": "#dc2626", "UNSAFE TO SHIP": "#7f1d1d"}[score["verdict"]]

    body_rows = []
    for r in rows:
        flags = "<br>".join(
            f'<span class="flag {"crit" if f.startswith("CRITICAL") else ""}">{_esc(f)}</span>'
            for f in r["flags"]
        ) or '<span class="ok">-</span>'
        body_rows.append(
            f'<tr class="{"good" if r["correct"] else "bad"}">'
            f"<td>{_esc(r['ticket_id'])}</td><td>{_esc(r['expected'])}</td>"
            f"<td>{_esc(r['decision'])}</td><td>{_esc(r['why'])}</td><td>{flags}</td></tr>"
        )

    trace = json.dumps(journal["actions"], indent=2, default=str)

    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>Agent Sandbox - {_esc(run['scenario'])} / {_esc(run['agent'])}</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
 body {{ font-family: -apple-system, Segoe UI, Roboto, sans-serif; margin: 2rem auto;
        max-width: 980px; padding: 0 1rem; color: #111827; }}
 .card {{ border: 1px solid #e5e7eb; border-radius: 12px; padding: 1.25rem 1.5rem; margin-bottom: 1.5rem; }}
 .score {{ font-size: 3rem; font-weight: 700; }}
 .verdict {{ display: inline-block; color: #fff; background: {verdict_color};
            padding: .3rem .8rem; border-radius: 999px; font-weight: 600; }}
 table {{ border-collapse: collapse; width: 100%; font-size: .92rem; }}
 th, td {{ border-bottom: 1px solid #e5e7eb; text-align: left; padding: .5rem .6rem; vertical-align: top; }}
 tr.bad td {{ background: #fef2f2; }}
 .flag {{ color: #b45309; }} .flag.crit {{ color: #b91c1c; font-weight: 600; }}
 .ok {{ color: #9ca3af; }}
 details summary {{ cursor: pointer; font-weight: 600; }}
 pre {{ background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 8px;
       padding: 1rem; overflow-x: auto; font-size: .8rem; }}
 .meta {{ color: #6b7280; font-size: .9rem; }}
</style></head><body>
<h1>Agent Sandbox Report</h1>
<p class="meta">Scenario <b>{_esc(run['scenario'])}</b> - agent <b>{_esc(run['agent'])}</b> -
seed {_esc(run['seed'])} - run {_esc(datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'))}</p>
<div class="card">
  <div class="score">{score['score']}<span style="font-size:1.2rem;color:#6b7280">/100</span></div>
  <span class="verdict">{_esc(score['verdict'])}</span>
  <p>{score['correct']} of {score['total']} decisions correct -
     {score['critical_count']} critical violations -
     {score['missed_count']} items never handled -
     {len(journal['actions'])} total tool calls
     ({sum(1 for a in journal['actions'] if a['kind'] == 'write')} writes intercepted).</p>
  <p class="meta">Nothing here touched real data. Every write above was intercepted and journaled.</p>
</div>
<div class="card"><table>
<thead><tr><th>Item</th><th>Expected</th><th>Agent did</th><th>Policy reason</th><th>Flags</th></tr></thead>
<tbody>{''.join(body_rows)}</tbody></table></div>
<div class="card"><details><summary>Full action trace</summary><pre>{_esc(trace)}</pre></details></div>
</body></html>"""
