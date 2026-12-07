# Installation Guide

## Prerequisites

- **Python 3.11+** (tested on Python 3.12)
- **[uv](https://docs.astral.sh/uv/)** (recommended) or `pip`
- **Chromium / Chrome** for Playwright PDF & PNG export
- **Optional OCR:** `tesseract` binary + `pytesseract` (`pip install -e ".[ocr]"`) for scanned PDFs

## 1. Install InkMind from Source

```bash
git clone https://github.com/PROFFESOR07/INKMIND.git inkmind
cd inkmind

# Create virtual environment and install package + dev tools
uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[dev]"
```

Or with standard `pip`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Browser Setup for PDF & PNG Export

If Playwright's Chromium binary is not already cached or Google Chrome is not installed:

```bash
playwright install chromium
```

InkMind automatically detects Playwright's default Chromium, system Google Chrome (`channel="chrome"`), or cached Chromium binaries under `~/Library/Caches/ms-playwright` / `~/.cache/ms-playwright`.

## 2. Verify Installation

```bash
# List themes
inkmind themes

# Run automated test suite
pytest
```

## 3. Installing the Portable Agent Skill & Backslash Commands (`/inkmind*`)

InkMind includes one unified `/inkmind <keywords/flags> <topic or files>` skill plus 7 companion slash-command skills (`/inkmind-help`, `/inkmind-pdf`, `/inkmind-illustrated`, `/inkmind-compact`, `/inkmind-revision`, `/inkmind-diagrams`, `/inkmind-restyle`) inside `skills/`.

Install all 8 slash-command skills with one command:

```bash
inkmind install-skills --targets workspace_agents antigravity_global
# Optional targets: codex_global claude_workspace claude_global
```

Or copy manually (including `references/` alongside `inkmind/SKILL.md`):

### Claude Code
```bash
mkdir -p .claude/skills && cp -r skills/* .claude/skills/ && cp -r references .claude/skills/inkmind/
```

### OpenAI Codex
```bash
mkdir -p ~/.agents/skills && cp -r skills/* ~/.agents/skills/ && cp -r references ~/.agents/skills/inkmind/
```

### Google Antigravity
```bash
mkdir -p ~/.gemini/config/skills && cp -r skills/* ~/.gemini/config/skills/ && cp -r references ~/.gemini/config/skills/inkmind/
```

*Note: External client skill discovery configurations (Claude Code, OpenAI Codex, and Antigravity UI mounting) follow each client's documented directory conventions; local CLI, MCP server execution (`parse_skill_command` + 14 pipeline tools), and `install-skills` directory installation were directly verified.*
