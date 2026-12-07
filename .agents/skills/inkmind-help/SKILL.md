---
name: inkmind-help
description: >-
  Show the complete InkMind 2.0 command reference: `/inkmind` feature flags and keywords,
  preset slash commands (`/inkmind-pdf`, `/inkmind-illustrated`, `/inkmind-compact`,
  `/inkmind-revision`, `/inkmind-diagrams`, `/inkmind-restyle`), themes, and CLI/MCP setup.
---

<arguments>$ARGUMENTS</arguments>

# `/inkmind-help` — Skill Command & Feature Reference

When invoked, call `parse_skill_command("/inkmind-help " + $ARGUMENTS)` (or run `inkmind help`) and present the returned command reference cleanly to the user without running document generation unless the user subsequently gives a topic or input file.

Include:
1. Unified `/inkmind [flags/keywords] <topic or file>` usage and examples.
2. Shortcut slash commands (`/inkmind-pdf`, `/inkmind-illustrated`, `/inkmind-compact`, `/inkmind-revision`, `/inkmind-diagrams`, `/inkmind-restyle`, `/inkmind-help`).
3. Page flow (`--flow` / `--topic-per-page`), visual themes, image provider flags (`--provider`), and `inkmind help` / `inkmind install-skills` CLI equivalents.
