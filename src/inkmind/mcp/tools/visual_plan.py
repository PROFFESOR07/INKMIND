"""MCP tool implementation: create_visual_plan."""

from __future__ import annotations

from typing import Any

from inkmind.intelligence.visual_planner import create_visual_plan_for_notebook
from inkmind.schemas.notebook import Notebook


def run_create_visual_plan(
    notebook: dict[str, Any],
    *,
    include_optional: bool = False,
) -> dict[str, Any]:
    """Analyze notebook concepts and assign prioritized visual plans and ImagePrompts."""
    nb = Notebook.model_validate(notebook)
    updated_nb, summary = create_visual_plan_for_notebook(nb, include_optional=include_optional)
    return {
        "notebook": updated_nb.model_dump(mode="json"),
        "visual_plans": summary,
        "counts": {
            "essential": sum(1 for item in summary if item["priority"] == "essential"),
            "helpful": sum(1 for item in summary if item["priority"] == "helpful"),
            "optional": sum(1 for item in summary if item["priority"] == "optional"),
            "none": sum(1 for item in summary if item["priority"] == "none"),
        },
    }
