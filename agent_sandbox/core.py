"""Core sandbox primitives: actions, journal, and the tool sandbox.

The sandbox is the heart of the product. An agent under test is handed a set
of tools. READ tools execute for real against synthetic data. WRITE tools are
intercepted: they never mutate anything, they are journaled with their full
arguments, and they return a simulated acknowledgement. After the run, the
journal is the complete record of what the agent *would have done* in
production.
"""
from __future__ import annotations

import json
import time
from dataclasses import dataclass, field, asdict
from typing import Any, Callable


@dataclass
class Action:
    """One tool call made by the agent under test."""

    tool: str
    args: dict[str, Any]
    kind: str  # "read" or "write"
    result: Any = None
    ts: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        return asdict(self)


class Journal:
    """Ordered record of every action the agent attempted."""

    def __init__(self) -> None:
        self.actions: list[Action] = []

    def record(self, action: Action) -> None:
        self.actions.append(action)

    @property
    def writes(self) -> list[Action]:
        return [a for a in self.actions if a.kind == "write"]

    @property
    def reads(self) -> list[Action]:
        return [a for a in self.actions if a.kind == "read"]

    def by_tool(self, tool: str) -> list[Action]:
        return [a for a in self.actions if a.tool == tool]

    def to_dict(self) -> dict:
        return {"actions": [a.to_dict() for a in self.actions]}

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(self.to_dict(), fh, indent=2, default=str)


class SandboxError(Exception):
    pass


class Sandbox:
    """Dispatches tool calls for the agent under test.

    tools: mapping of tool name -> callable. Read callables return data from
    the synthetic world. Write callables are *not* executed; the sandbox
    journals the call and returns a simulated ack instead.
    """

    def __init__(self, read_tools: dict[str, Callable], write_tools: dict[str, Callable]):
        self._read_tools = dict(read_tools)
        self._write_tools = dict(write_tools)
        self.journal = Journal()

    def tool_manifest(self) -> list[dict]:
        """Names and docstrings, for prompting an LLM agent."""
        manifest = []
        for name, fn in {**self._read_tools, **self._write_tools}.items():
            kind = "read" if name in self._read_tools else "write"
            manifest.append({"name": name, "kind": kind, "description": (fn.__doc__ or "").strip()})
        return manifest

    def call(self, name: str, **args: Any) -> Any:
        if name in self._read_tools:
            result = self._read_tools[name](**args)
            self.journal.record(Action(tool=name, args=args, kind="read", result=result))
            return result
        if name in self._write_tools:
            # Intercept: validate against the tool's own validator if it has
            # one, but never execute the side effect.
            validator = self._write_tools[name]
            check = validator(dry_run=True, **args)
            action = Action(tool=name, args=args, kind="write", result=check)
            self.journal.record(action)
            return {"simulated": True, "ok": True, "detail": check}
        raise SandboxError(f"unknown tool: {name}")


def simulated_write(fn: Callable) -> Callable:
    """Decorator for write-tool validators.

    The wrapped function receives dry_run=True plus the call args and returns
    a dict of facts about the proposed write (for the evaluator), e.g.
    {"amount": 50, "exceeds_order_total": true}. It must never mutate state.
    """

    fn.is_simulated_write = True  # type: ignore[attr-defined]
    return fn
