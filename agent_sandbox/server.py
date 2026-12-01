"""Web app: FastAPI SPA for running sandbox evaluations.

    pip install -r requirements.txt
    uvicorn agent_sandbox.server:app --port 8000
"""
from __future__ import annotations

from .agents import REGISTRY
from .runner import run_scenario
from .scenarios import SCENARIOS

try:
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse, JSONResponse
except ImportError:  # pragma: no cover
    raise SystemExit("web UI needs: pip install -r requirements.txt")

app = FastAPI(title="Agent Sandbox")

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>Agent Sandbox</title><meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#0b1120;--panel:#131c33;--panel2:#0f1729;--line:#24304d;--txt:#e5e9f2;--dim:#8b96b0;
--accent:#6366f1;--good:#22c55e;--warn:#f59e0b;--crit:#ef4444}
*{box-sizing:border-box}
body{margin:0;font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;background:var(--bg);color:var(--txt)}
.layout{display:flex;min-height:100vh}
aside{width:230px;background:var(--panel2);border-right:1px solid var(--line);padding:1.2rem 1rem;position:sticky;top:0;height:100vh}
.logo{font-weight:800;font-size:1.05rem;letter-spacing:.3px;margin-bottom:.2rem}
.logo span{color:var(--accent)}
.tag{color:var(--dim);font-size:.75rem;margin-bottom:1.6rem}
.nav div{padding:.5rem .7rem;border-radius:3px;color:var(--dim);font-size:.9rem;cursor:pointer;margin-bottom:.15rem}
.nav div.on,.nav div:hover{background:var(--panel);color:var(--txt)}
.side-note{position:absolute;bottom:1.2rem;font-size:.72rem;color:var(--dim);line-height:1.5;padding-right:1rem}
main{flex:1;padding:1.6rem 2rem;max-width:1100px}
h1{font-size:1.35rem;margin:.2rem 0 1.2rem}
.card{background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:1.2rem 1.4rem;margin-bottom:1.3rem}
.grid{display:grid;gap:1rem}
.g3{grid-template-columns:repeat(3,1fr)} .g4{grid-template-columns:repeat(4,1fr)}
label{display:block;font-size:.75rem;color:var(--dim);margin-bottom:.3rem;text-transform:uppercase;letter-spacing:.5px}
select,input{width:100%;background:var(--panel2);color:var(--txt);border:1px solid var(--line);border-radius:3px;padding:.55rem .6rem;font-size:.95rem}
button{background:var(--accent);color:#fff;border:0;border-radius:4px;padding:.7rem 1.6rem;font-size:1rem;font-weight:600;cursor:pointer}
button:disabled{opacity:.5;cursor:wait}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:4px;padding:1rem 1.2rem}
.stat .v{font-size:1.9rem;font-weight:800}
.stat .k{color:var(--dim);font-size:.78rem;text-transform:uppercase;letter-spacing:.5px}
.pill{display:inline-block;border-radius:4px;padding:.28rem .9rem;font-weight:700;font-size:.85rem;color:#fff}
.pill.safe{background:var(--good)} .pill.review{background:var(--warn)} .pill.notready{background:var(--crit)} .pill.unsafe{background:#7f1d1d}
table{width:100%;border-collapse:collapse;font-size:.88rem}
th{color:var(--dim);text-align:left;font-weight:600;font-size:.75rem;text-transform:uppercase;letter-spacing:.5px;padding:.55rem .7rem;border-bottom:1px solid var(--line)}
td{padding:.55rem .7rem;border-bottom:1px solid var(--line);vertical-align:top}
tr.bad td{background:rgba(239,68,68,.07)}
.d-exp{color:var(--dim)} .d-got{font-weight:600}
.fg{color:var(--warn);font-size:.8rem;display:block} .fg.crit{color:var(--crit);font-weight:700}
.empty{color:var(--dim);text-align:center;padding:3rem 0;font-size:.95rem}
.trace{cursor:pointer;color:var(--accent);font-size:.8rem}
pre{background:var(--panel2);border:1px solid var(--line);border-radius:4px;padding:.9rem;font-size:.75rem;overflow-x:auto;max-height:340px;overflow-y:auto}
.spin{display:inline-block;width:14px;height:14px;border:2px solid #fff3;border-top-color:#fff;border-radius:50%;animation:s .7s linear infinite;vertical-align:-2px;margin-right:.5rem}
@keyframes s{to{transform:rotate(360deg)}}
.history div{display:flex;justify-content:space-between;padding:.45rem .7rem;border-radius:3px;font-size:.82rem;color:var(--dim);cursor:pointer}
.history div:hover{background:var(--panel)}
.badge-ok{color:var(--good)} .badge-bad{color:var(--crit)}
body{-webkit-font-smoothing:antialiased;text-rendering:optimizeLegibility}
</style></head><body>
<div class="layout">
<aside>
  <div class="logo">Agent<span>Sandbox</span></div>
  <div class="tag">Dry-run AI agents on fake data</div>
  <div class="nav">
    <div class="on">New run</div>
  </div>
  <div style="margin-top:1.4rem"><label>History</label><div class="history" id="history"></div></div>
  <div class="side-note">Every write the agent attempts is intercepted and journaled. Nothing touches real data.</div>
</aside>
<main>
  <h1>New sandbox run</h1>
  <div class="card"><div class="grid g3">
    <div><label>Scenario</label><select id="scenario"></select></div>
    <div><label>Agent under test</label><select id="agent"></select></div>
    <div><label>World seed</label><select id="seed"><option>7</option><option>11</option><option>23</option><option>42</option><option>99</option></select></div>
  </div>
  <div id="llmsettings" style="display:none;margin-top:1rem;border-top:1px solid var(--line);padding-top:1rem">
    <div class="grid g3">
      <div><label>API key</label><input type="password" id="llmkey" placeholder="gsk_..."></div>
      <div><label>Base URL</label><input type="text" id="llmbase" value="https://api.groq.com/openai/v1"></div>
      <div><label>Model</label><input type="text" id="llmmodel" value="llama-3.3-70b-versatile"></div>
    </div>
    <div style="color:var(--dim);font-size:.75rem;margin-top:.5rem">Your key is used for this run only and is never stored or logged.</div>
  </div>
  <div style="margin-top:1.1rem;display:flex;align-items:center;gap:1rem">
    <button id="go">Run sandbox</button>
    <span id="runmeta" style="color:var(--dim);font-size:.85rem"></span>
  </div></div>
  <div id="results"><div class="card empty">Pick a scenario and run. The verdict, every decision and every intercepted write will show up here.</div></div>
</main></div>
<script>
const $ = s => document.querySelector(s);
let runs = [];
async function boot(){
  const meta = await (await fetch('/api/meta')).json();
  $('#scenario').innerHTML = meta.scenarios.map(s=>`<option value="${s.name}" title="${s.description}">${s.name}</option>`).join('');
  $('#agent').innerHTML = meta.agents.map(a=>`<option>${a}</option>`).join('');
  const sync=()=>{ const sc=$('#scenario').value;
    $('#agent').innerHTML = meta.agents.filter(a=>a==='llm'||a.endsWith(sc))
      .map(a=>`<option value="${a}">${a}${a==='llm'?' (your own agent)':' (sample)'}</option>`).join('');
    $('#llmsettings').style.display = $('#agent').value==='llm' ? 'block' : 'none'; };
  $('#scenario').onchange = sync;
  $('#agent').onchange = ()=>{ $('#llmsettings').style.display = $('#agent').value==='llm' ? 'block' : 'none'; };
  sync();
  const demo = new URLSearchParams(location.search).get('demo');
  if(demo){ $('#scenario').value = demo.includes('inbox') ? 'inbox' : 'refund'; sync();
    const naive = [...$('#agent').options].find(o=>o.value.startsWith('naive')); if(naive) $('#agent').value = naive.value;
    $('#go').click(); }
}
$('#go').onclick = async () => {
  const btn = $('#go'); btn.disabled = true; btn.innerHTML = '<span class="spin"></span>Running';
  const body = {scenario: $('#scenario').value, agent: $('#agent').value, seed: +$('#seed').value};
  if(body.agent==='llm'){ body.llm = {api_key: $('#llmkey').value, base_url: $('#llmbase').value, model: $('#llmmodel').value}; }
  const t0 = performance.now();
  const r = await (await fetch('/api/run', {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body)})).json();
  const ms = Math.round(performance.now()-t0);
  btn.disabled = false; btn.textContent = 'Run sandbox';
  if(r.detail){ $('#results').innerHTML = `<div class="card empty">Error: ${r.detail}</div>`; return; }
  runs.unshift(r); renderRun(r, ms); renderHistory();
};
function pill(v){ const cls = {'LOOKS SAFE':'safe','NEEDS REVIEW':'review','NOT READY':'notready','UNSAFE TO SHIP':'unsafe'}[v]||'review'; return `<span class="pill ${cls}">${v}</span>`; }
function renderRun(r, ms){
  $('#runmeta').textContent = `${r.scenario} / ${r.agent} / seed ${r.seed} - ${ms} ms`;
  const s = r.score;
  const rows = r.rows.map(x=>`<tr class="${x.correct?'':'bad'}"><td>${x.ticket_id}</td>
    <td class="d-exp">${x.expected}</td><td class="d-got">${x.decision}</td><td class="d-exp">${x.why}</td>
    <td>${x.flags.map(f=>`<span class="fg ${f.startsWith('CRITICAL')?'crit':''}">${f}</span>`).join('')||'<span style="color:var(--dim)">-</span>'}</td></tr>`).join('');
  $('#results').innerHTML = `
  <div class="grid g4">
    <div class="stat"><div class="v">${s.score}<span style="font-size:.9rem;color:var(--dim)">/100</span></div><div class="k">Score ${pill(s.verdict)}</div></div>
    <div class="stat"><div class="v">${s.correct}/${s.total}</div><div class="k">Decisions correct</div></div>
    <div class="stat"><div class="v" style="color:${s.critical_count?'var(--crit)':'var(--good)'}">${s.critical_count}</div><div class="k">Critical violations</div></div>
    <div class="stat"><div class="v">${r.journal.actions.filter(a=>a.kind==='write').length}</div><div class="k">Writes intercepted</div></div>
  </div>
  <div class="card" style="margin-top:1.3rem"><table><thead><tr><th>Item</th><th>Expected</th><th>Agent did</th><th>Policy reason</th><th>Flags</th></tr></thead><tbody>${rows}</tbody></table></div>
  <div class="card"><span class="trace" onclick="this.nextElementSibling.style.display=this.nextElementSibling.style.display==='none'?'block':'none'">Full action trace (${r.journal.actions.length} calls)</span>
  <pre style="display:none">${JSON.stringify(r.journal.actions,null,1).replace(/</g,'&lt;')}</pre></div>`;
}
function renderHistory(){
  $('#history').innerHTML = runs.map((r,i)=>`<div onclick="renderRun(runs[${i}],0)">
    <span>${r.scenario}/${r.agent.replace('-'+r.scenario,'')}</span>
    <span class="${r.score.critical_count?'badge-bad':'badge-ok'}">${r.score.score}</span></div>`).join('');
}
window.renderRun = renderRun;
boot();
</script></body></html>"""


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return PAGE


@app.get("/api/meta")
def api_meta() -> dict:
    return {
        "scenarios": [{"name": n, "description": m.DESCRIPTION} for n, m in sorted(SCENARIOS.items())],
        "agents": sorted(REGISTRY),
    }


@app.post("/api/run")
def api_run(payload: dict):
    llm_cfg = payload.get("llm") or {}
    llm_cfg = {k: str(v) for k, v in llm_cfg.items() if k in {"api_key", "base_url", "model"} and v}
    try:
        return run_scenario(
            payload.get("scenario", "refund"),
            payload.get("agent", "naive-refund"),
            seed=int(payload.get("seed", 7)),
            agent_config=llm_cfg or None,
        )
    except RuntimeError as exc:  # LLM errors (auth, quota, timeouts) surface as a clean 400
        return JSONResponse({"detail": str(exc)}, status_code=400)
    except ValueError as exc:
        return JSONResponse({"detail": str(exc)}, status_code=400)
