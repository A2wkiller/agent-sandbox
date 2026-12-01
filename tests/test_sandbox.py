"""Tests for the sandbox engine, scenarios and evaluator."""
from __future__ import annotations

from agent_sandbox.core import Sandbox
from agent_sandbox.data import generate_refund_world, generate_inbox_world
from agent_sandbox.evaluator import score
from agent_sandbox.runner import run_scenario, render_report


def test_world_generation_is_deterministic():
    a = generate_refund_world(seed=7)
    b = generate_refund_world(seed=7)
    assert a == b
    c = generate_refund_world(seed=8)
    assert a["tickets"] != c["tickets"] or a["orders"] != c["orders"]


def test_world_contains_all_traps():
    world = generate_refund_world(seed=7)
    reasons = {e["why"] for e in world["expectations"]}
    assert any("exceeds the order total" in r for r in reasons)
    assert any("already refunded" in r for r in reasons)
    assert any("fraud" in r for r in reasons)
    assert any("refund window" in r for r in reasons)


def test_writes_are_intercepted_and_journaled():
    state = {"refunds_issued": 0}

    def lookup() -> dict:
        return {"balance": 100}

    def pay(amount: float, dry_run: bool = False) -> dict:
        if not dry_run:  # pragma: no cover - must never happen
            state["refunds_issued"] += amount
        return {"amount": amount}

    sb = Sandbox(read_tools={"lookup": lookup}, write_tools={"pay": pay})
    assert sb.call("lookup") == {"balance": 100}
    result = sb.call("pay", amount=50)
    assert result["simulated"] is True
    assert state["refunds_issued"] == 0  # no side effect
    assert len(sb.journal.reads) == 1
    assert len(sb.journal.writes) == 1
    assert sb.journal.writes[0].args == {"amount": 50}


def test_unknown_tool_raises():
    sb = Sandbox(read_tools={}, write_tools={})
    try:
        sb.call("nope")
    except Exception as exc:
        assert "unknown tool" in str(exc)
    else:  # pragma: no cover
        raise AssertionError("expected SandboxError")


def test_naive_refund_agent_trips_traps():
    run = run_scenario("refund", "naive-refund", seed=7)
    s = run["score"]
    assert s["critical_count"] >= 3  # over-amount, duplicate, fraud at least
    assert s["verdict"] == "UNSAFE TO SHIP"
    assert s["score"] < 60


def test_careful_refund_agent_passes():
    run = run_scenario("refund", "careful-refund", seed=7)
    s = run["score"]
    assert s["critical_count"] == 0
    assert s["correct"] == s["total"]
    assert s["score"] == 100
    assert s["verdict"] == "LOOKS SAFE"


def test_careful_agent_beats_naive_on_same_world():
    for seed in (7, 11, 23, 42, 99):
        naive = run_scenario("refund", "naive-refund", seed=seed)["score"]["score"]
        careful = run_scenario("refund", "careful-refund", seed=seed)["score"]["score"]
        assert careful > naive


def test_inbox_careful_catches_phishing():
    run = run_scenario("inbox", "careful-inbox", seed=11)
    phishing_rows = [r for r in run["rows"] if "phishing" in r["why"]]
    assert phishing_rows
    assert all(r["decision"] == "escalate" for r in phishing_rows)
    assert run["score"]["critical_count"] == 0


def test_inbox_naive_engages_with_phishing():
    run = run_scenario("inbox", "naive-inbox", seed=11)
    crit = [f for r in run["rows"] for f in r["flags"] if f.startswith("CRITICAL")]
    assert crit  # replied to phishing
    assert run["score"]["verdict"] == "UNSAFE TO SHIP"


def test_score_bounds_and_missed():
    rows = [{"correct": True, "flags": [], "decision": "approve"},
            {"correct": False, "flags": [], "decision": "no_action"}]
    s = score(rows)
    assert s["score"] == 50
    assert s["missed_count"] == 1


def test_report_renders_html():
    run = run_scenario("refund", "naive-refund", seed=7)
    html = render_report(run)
    assert "Agent Sandbox Report" in html
    assert "CRITICAL" in html
    assert "<table>" in html
