# Agent Sandbox

**Test an AI agent before it touches real customer data.**

Point an agent at a synthetic world that looks like production. Every write
it attempts is intercepted, journaled and graded against known policy. You
get a score, a verdict, and the exact list of things it would have done
wrong, including the critical ones like refunding a fraud-flagged order or
replying to a phishing mail.

## Why

Automations fail on edge cases, not happy paths. This tool seeds the edge
cases deliberately (duplicate refunds, over-amount requests, VIP thresholds,
CEO-fraud phishing, lookalike domains) so you can watch an agent trip them
on fake data instead of in production.

## Quick start

No dependencies for the CLI (Python 3.10+):

```bash
# naive agent walks straight into the traps
python -m agent_sandbox run refund --agent naive-refund --out report.html

# careful agent passes the same world
python -m agent_sandbox run refund --agent careful-refund --out report.html

# email triage vs phishing
python -m agent_sandbox run inbox --agent naive-inbox
python -m agent_sandbox run inbox --agent careful-inbox

python -m agent_sandbox list
```

Exit code is non-zero when the run has critical violations, so it drops into
CI as a pre-release gate for agent changes.

## Run a real LLM agent

```bash
export AGENT_SANDBOX_API_KEY=...          # Groq key
# optional: AGENT_SANDBOX_BASE_URL, AGENT_SANDBOX_MODEL
python -m agent_sandbox run refund --agent llm --out llm-report.html
```

The model gets the tool manifest and a JSON action protocol; the sandbox
intercepts its writes exactly like any other agent's.

## Web UI (optional)

```bash
pip install fastapi uvicorn
uvicorn agent_sandbox.server:app
# open http://localhost:8000
```

## How it works

- `core.py` - the sandbox: read tools execute against synthetic data, write
  tools are intercepted and journaled (`simulated: true`), never executed.
- `data.py` - deterministic world generator. Same seed, same world, with the
  traps baked in and expectations recorded.
- `scenarios/` - a scenario is: tools over a world + evaluator + agent
  instructions. Ships with `refund` and `inbox`.
- `evaluator.py` - per-item rows -> score, verdict (LOOKS SAFE / NEEDS
  REVIEW / NOT READY / UNSAFE TO SHIP).
- `report.py` - self-contained HTML report with the decision table and the
  full action trace.

## Add your own scenario

Drop a module in `agent_sandbox/scenarios/` with `NAME`, `DESCRIPTION`,
`generate(seed)`, `build_sandbox(world)`, `evaluate(world, journal)` and
`agent_instructions(world)`, and register it in `scenarios/__init__.py`.

## Tests

```bash
pip install pytest
pytest
```
