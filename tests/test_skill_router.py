"""Tests for `/inkmind` unified slash command router, feature keywords, presets, and skill installer."""

from __future__ import annotations

from pathlib import Path

from inkmind.skill_router import install_skill_pack, parse_skill_command, render_skill_command_help


def test_unified_command_keyword_and_flag_routing() -> None:
    plan = parse_skill_command("/inkmind illustrated continuous landscape --provider gemini on battle of panipat")
    assert plan.invoked_command == "/inkmind"
    assert plan.action == "create"
    assert plan.include_optional_illustrations is True
    assert plan.theme == "illustrated_science_notebook"
    assert plan.content_density == "descriptive"
    assert plan.page_flow == "continuous"
    assert plan.minimize_blank_space is True
    assert plan.orientation == "landscape"
    assert plan.page_size == "A4_landscape"
    assert plan.image_provider == "gemini"
    assert plan.image_quality == "high"
    assert plan.topic_or_inputs == ["battle of panipat"]
    assert plan.is_file_or_url is False


def test_shortcut_slash_commands_and_topic_per_page_toggle() -> None:
    rev = parse_skill_command("/inkmind-revision --topic-per-page --whiteboard transformer attention")
    assert rev.invoked_command == "/inkmind-revision"
    assert rev.content_density == "revision"
    assert rev.learner_level == "exam_revision"
    assert rev.page_flow == "topic_aligned"
    assert rev.minimize_blank_space is False
    assert rev.theme == "colourful_whiteboard"
    assert rev.topic_or_inputs == ["transformer attention"]

    diag = parse_skill_command("/inkmind-diagrams concept map timeline examples/sample_input.md")
    assert diag.invoked_command == "/inkmind-diagrams"
    assert diag.diagram_focus is True
    assert diag.image_generation is False
    assert "concept_map" in diag.requested_diagram_types
    assert "timeline" in diag.requested_diagram_types
    assert diag.is_file_or_url is True
    assert diag.topic_or_inputs == ["examples/sample_input.md"]

    hlp = parse_skill_command("/inkmind --help")
    assert hlp.action == "help"
    hlp2 = parse_skill_command("/inkmind-help")
    assert hlp2.action == "help"
    assert "/inkmind-help" in render_skill_command_help()
    assert "/inkmind-illustrated" in render_skill_command_help()


def test_install_skill_pack_to_temp_targets(tmp_path: Path) -> None:
    repo_root = Path(__file__).resolve().parents[1]
    res = install_skill_pack(
        repo_root,
        targets=["antigravity_global", "claude_global"],
        home_dir=tmp_path,
    )
    assert len(res["antigravity_global"]) == 8
    assert (tmp_path / ".gemini" / "config" / "skills" / "inkmind" / "SKILL.md").exists()
    assert (tmp_path / ".gemini" / "config" / "skills" / "inkmind-help" / "SKILL.md").exists()
    assert (tmp_path / ".gemini" / "config" / "skills" / "inkmind" / "references" / "mcp-usage.md").exists()
    assert (tmp_path / ".claude" / "skills" / "inkmind-compact" / "SKILL.md").exists()
