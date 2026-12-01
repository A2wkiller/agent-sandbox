"""Optional web UI: FastAPI app serving a run form and HTML reports.

    pip install fastapi uvicorn
    uvicorn agent_sandbox.server:app --reload
"""
from __future__ import annotations

from .agents import REGISTRY
from .runner import run_scenario, render_report
from .scenarios import SCENARIOS

try:
    from fastapi import FastAPI, Form
    from fastapi.responses import HTMLResponse
except ImportError:  # pragma: no cover
    raise SystemExit("web UI needs: pip install fastapi uvicorn")

app = FastAPI(title="Agent Sandbox")

_PAGE = """<!doctype html><html><head><meta charset="utf-8"><title>Agent Sandbox</title>
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;max-width:640px;margin:3rem auto;padding:0 1rem}}
select,button{{font-size:1rem;padding:.4rem .7rem;margin:.2rem 0}}label{{display:block;margin-top:1rem}}</style></head>
<body><h1>Agent Sandbox</h1>
<p>Dry-run an AI agent against fake data. See what it <i>would have done</i> before it touches anything real.</p>
<form method="post" action="/run">
<label>Scenario <select name="scenario">{scenario_options}</select></label>
<label>Agent <select name="agent">{agent_options}</select></label>
<label>Seed <select name="seed">{seed_options}</select></label>
<button type="submit">Run sandbox</button></form></body></html>"""


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return _PAGE.format(
        scenario_options="".join(f"<option>{n}</option>" for n in sorted(SCENARIOS)),
        agent_options="".join(f"<option>{n}</option>" for n in sorted(REGISTRY) if n != "llm"),
        seed_options="".join(f"<option>{s}</option>" for s in (7, 11, 23, 42)),
    )


@app.post("/run", response_class=HTMLResponse)
def run(scenario: str = Form(...), agent: str = Form(...), seed: int = Form(7)) -> str:
    try:
        result = run_scenario(scenario, agent, seed=seed)
    except (ValueError, RuntimeError) as exc:
        return f"<p>error: {exc}</p><p><a href='/'>back</a></p>"
    return render_report(result)


@app.get("/api/scenarios")
def api_scenarios() -> dict:
    return {name: module.DESCRIPTION for name, module in SCENARIOS.items()}


@app.post("/api/run")
def api_run(payload: dict) -> dict:
    return run_scenario(
        payload.get("scenario", "refund"),
        payload.get("agent", "naive-refund"),
        seed=int(payload.get("seed", 7)),
    )
