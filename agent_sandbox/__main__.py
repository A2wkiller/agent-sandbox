"""CLI: python -m agent_sandbox run <scenario> --agent <name> [--seed N] [--out report.html]"""
from __future__ import annotations

import argparse
import sys

from .agents import REGISTRY
from .runner import run_scenario, render_report
from .scenarios import SCENARIOS


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent_sandbox")
    sub = parser.add_subparsers(dest="cmd", required=True)

    run_p = sub.add_parser("run", help="run an agent against a scenario")
    run_p.add_argument("scenario", choices=sorted(SCENARIOS))
    run_p.add_argument("--agent", default="naive", help=f"agent name; choices: {sorted(REGISTRY)}")
    run_p.add_argument("--seed", type=int, default=7)
    run_p.add_argument("--out", default=None, help="write an HTML report here")
    run_p.add_argument("--journal", default=None, help="write the JSON action journal here")

    sub.add_parser("list", help="list scenarios and agents")
    args = parser.parse_args(argv)

    if args.cmd == "list":
        print("Scenarios:")
        for name, module in sorted(SCENARIOS.items()):
            print(f"  {name:10s} {module.DESCRIPTION}")
        print("Agents:")
        for name in sorted(REGISTRY):
            print(f"  {name}")
        return 0

    agent = args.agent
    if agent == "naive":
        agent = f"naive-{args.scenario}"
    try:
        run = run_scenario(args.scenario, agent, seed=args.seed, journal_path=args.journal)
    except (ValueError, RuntimeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    score = run["score"]
    print(f"scenario={run['scenario']} agent={run['agent']} seed={run['seed']}")
    print(f"score {score['score']}/100 - {score['verdict']}")
    print(f"{score['correct']}/{score['total']} correct, "
          f"{score['critical_count']} critical, {score['missed_count']} unhandled")
    for row in run["rows"]:
        if row["flags"]:
            for flag in row["flags"]:
                print(f"  [{row['ticket_id']}] {flag}")
    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(render_report(run))
        print(f"report written to {args.out}")
    return 1 if score["critical_count"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
