"""MCP tool implementation: parse_skill_command."""

from __future__ import annotations

from typing import Any

from inkmind.skill_router import parse_skill_command, render_skill_command_help


def run_parse_skill_command(raw_command: str) -> dict[str, Any]:
    """Resolve `/inkmind*` slash commands, feature flags, and keywords into typed InkMind parameters."""
    plan = parse_skill_command(raw_command)
    payload: dict[str, Any] = plan.model_dump(mode="json")
    if plan.action == "help":
        payload["help_text"] = render_skill_command_help()
    return payload
