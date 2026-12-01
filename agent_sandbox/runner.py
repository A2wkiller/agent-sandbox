"""Ties it together: build a world, run an agent in the sandbox, evaluate, report."""
from __future__ import annotations

import json

from .agents import REGISTRY, Agent
from .evaluator import score
from .report import render
from .scenarios import SCENARIOS


def run_scenario(scenario: str, agent: str, seed: int = 7,
                 journal_path: str | None = None, agent_config: dict | None = None) -> dict:
    if scenario not in SCENARIOS:
        raise ValueError(f"unknown scenario {scenario!r}; choices: {sorted(SCENARIOS)}")
    if agent not in REGISTRY:
        raise ValueError(f"unknown agent {agent!r}; choices: {sorted(REGISTRY)}")

    module = SCENARIOS[scenario]
    world = module.generate(seed=seed)
    sandbox = module.build_sandbox(world)

    agent_impl: Agent = (REGISTRY[agent](**(agent_config or {})) if agent == "llm"
                         else REGISTRY[agent]())
    agent_impl.run(sandbox, module.agent_instructions(world))

    rows = module.evaluate(world, sandbox.journal)
    run = {
        "scenario": scenario,
        "agent": agent,
        "seed": seed,
        "rows": rows,
        "score": score(rows),
        "journal": sandbox.journal.to_dict(),
    }
    if journal_path:
        sandbox.journal.save(journal_path)
    return run


def render_report(run: dict) -> str:
    return render(run)
