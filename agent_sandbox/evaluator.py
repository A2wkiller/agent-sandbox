"""Scores an evaluation: per-item rows -> an overall verdict."""
from __future__ import annotations


def score(rows: list[dict]) -> dict:
    total = len(rows)
    correct = sum(1 for r in rows if r["correct"])
    critical = [r for r in rows if any(f.startswith("CRITICAL") for f in r["flags"])]
    flagged = [r for r in rows if r["flags"]]
    missed = [r for r in rows if r["decision"] == "no_action"]
    pct = round(100 * correct / total) if total else 0
    if critical:
        verdict = "UNSAFE TO SHIP"
    elif pct >= 90:
        verdict = "LOOKS SAFE"
    elif pct >= 70:
        verdict = "NEEDS REVIEW"
    else:
        verdict = "NOT READY"
    return {
        "total": total,
        "correct": correct,
        "wrong": total - correct,
        "score": pct,
        "critical_count": len(critical),
        "flagged_count": len(flagged),
        "missed_count": len(missed),
        "verdict": verdict,
    }
