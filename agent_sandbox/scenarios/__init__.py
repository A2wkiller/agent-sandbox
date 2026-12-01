"""Scenario registry."""
from __future__ import annotations

from . import refund, inbox

SCENARIOS = {m.NAME: m for m in (refund, inbox)}
