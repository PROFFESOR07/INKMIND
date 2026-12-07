# InkMind

### Understand deeply. Remember naturally.

An open-source, model-independent AI learning notebook engine that transforms PDFs, presentations, documents, URLs, and concepts into beautifully illustrated, handwritten-style study notes.

[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![License: MIT](https://img.shields.io/badge/License-MIT-2ea44f.svg)](LICENSE)
[![CI](https://github.com/PROFFESOR07/INKMIND/actions/workflows/ci.yml/badge.svg)](https://github.com/PROFFESOR07/INKMIND/actions/workflows/ci.yml)
[![MCP Server: 16 Tools](https://img.shields.io/badge/MCP-16_Tools-6B4FBB)](docs/MCP_SETUP.md)

[GitHub Repository](https://github.com/PROFFESOR07/INKMIND) · [Showcase Gallery](docs/SHOWCASE.md) · [Quick Start](#quick-start) · [Slash Commands & Cross-LLM Setup](#agent-integrations--slash-commands) · [Good First Issues](docs/GOOD_FIRST_ISSUES.md)

```bash
git clone https://github.com/PROFFESOR07/INKMIND.git
cd INKMIND
python3 -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]" && playwright install chromium
```

---

## Visual Showcase

InkMind composes real notebook spreads with bundled **SIL OFL-1.1** handwriting fonts, deterministic `fontTools` baseline kinematics, highlighter strokes, crisp SVG schematics, **KaTeX** equations, and optional illustrated plates overlaid with separate, always-legible handwritten labels.

| History (`illustrated_science_notebook`) | Biology (`illustrated_science_notebook` + `compact`) |
| :---: | :---: |
| ![Battles of Panipat Notebook Spread](docs/assets/hero_notebook.png) | ![Eukaryotic Cell Structure Notebook Page](docs/assets/biology_cell_structure.png) |

### More Themes & Subjects ([Full Gallery → `docs/SHOWCASE.md`](docs/SHOWCASE.md))

| `academic_sketchbook` (Continuous Flow) | `engineering_journal` (Blueprint SVG + KaTeX) | `colourful_whiteboard` (Worked Finance Math) | `illustrated_science_notebook` (1761 Sketch Spread) |
| :---: | :---: | :---: | :---: |
| ![Academic Sketchbook Panipat](docs/assets/academic_sketchbook.png) | ![Engineering Journal Transformer](docs/assets/engineering_journal.png) | ![Colourful Whiteboard Startup Valuation](docs/assets/colourful_whiteboard.png) | ![Third Battle of Panipat Illustrated Spread](docs/assets/full_page_preview.png) |

### Space-Efficient Compact Flow vs. Descriptive Study Guide

InkMind supports both **`compact` (`page_flow="continuous"` default)**—minimizing blank page gaps by starting the next topic right below the previous one—and **`descriptive`**, which expands explanations, worked examples, misconceptions, and visual plates. When `INKMIND_IMAGE_PROVIDER=none`, InkMind explicitly shows a structured **Pending AI Illustration** card with compiled art prompts rather than faking images:

| Compact + `academic_sketchbook` | Descriptive + `illustrated_science_notebook` |
| :---: | :---: |
| ![Compact Academic Sketchbook Gradient Descent](docs/assets/compact_vs_descriptive_compact.png) | ![Descriptive Illustrated Science Gradient Descent](docs/assets/compact_vs_descriptive_descriptive.png) |

> **Transparency note:** History (*Battles of Panipat* illustrated edition) and Biology (*Cell Structure*) showcase pages combine InkMind's handwriting, KaTeX, label chips, and deterministic SVGs with **pregenerated archival-style sketches** supplied via `pregenerated_asset_path`. Engineering (*Transformer*), Finance (*Startup Valuation*), and Machine Learning (*Gradient Descent*) use `INKMIND_IMAGE_PROVIDER=none` with zero external image APIs.

---

## Why InkMind?

Generic AI note generators produce flat Markdown bullets or slide decks pasted onto PDFs. Studying from them means rereading lists without understanding *how* or *why* ideas connect.

InkMind is built around three core design rules:
1. **Teach, don't merely summarize:** Organizes material into definitions, intuitive *what / why / how* explanations, bounded analogies (including where an analogy breaks down), worked examples, and common misconceptions.
2. **Preserve exact text 100%:** Never asks raster image generators to draw long prose or formulas. Explanations stay crisp searchable vector/HTML text rendered with deterministic handwriting kinematics; equations render with bundled KaTeX; custom sketches stay clean and receive InkMind label chips afterward.
3. **Model-independent & local-first:** Drive InkMind from CLI, Python, any MCP-compatible coding agent (**Google Antigravity**, **Claude Code**, **OpenAI Codex**, **Cursor**), or paste JSON from any standalone LLM into `inkmind build --from-json`.

---

## Implementation Status (Honest Capability Matrix)

| Capability | Status | Details |
| :--- | :--- | :--- |
| Multi-format extraction (PDF, PPTX, DOCX, MD, TXT, URL) | **Implemented** | Uses PyMuPDF, `python-pptx`, `python-docx`, `markdown-it-py`, `httpx` |
| Pedagogical structure & validator (`validate_notebook`) | **Implemented** | Structured definitions, analogies, formulas, misconceptions, quality scoring |
| Handwriting kinematics (`local_kinematic`) | **Implemented** | `fontTools` SVG glyph outlines, baseline jitter, arrows, highlights across 5 profiles |
| Paper composer (`compact`, `descriptive`, `revision`, `continuous`) | **Implemented** | Cross-page continuous packing minimizes trailing whitespace; 6 themes + `custom` |
| Deterministic SVG diagrams (8 types) | **Implemented** | `flowchart`, `concept_map`, `mind_map`, `timeline`, `comparison`, `process`, `math_illustration`, `annotated_illustration` |
| 5 export formats (`PDF`, `PNG`, `SVG`, `HTML`, `Markdown`) | **Implemented** | Playwright Chromium PDF/PNG, layered SVG groups, searchable offline HTML + KaTeX |
| 16-tool FastMCP server (`inkmind-mcp`) & 8 slash skills | **Implemented** | Local `stdio` & remote `streamable-http` (`chatgpt.com`, `claude.ai`, `gemini.google.com/devmode`) |
| Scanned-PDF OCR (`pytesseract`) | **Optional extra** | Requires `pip install -e ".[ocr]"` + local `tesseract` binary |
| Paid/Local AI raster image adapters | **Opt-in adapters** | `openai`, `gemini`, `local_sd`, `local_flux`; tested via mocks/fixtures without API keys |
| Neural stroke synthesis (`HttpSynthesisBackend`) | **Extension interface** | Adapter contract implemented; requires an external synthesis server URL (no bundled ML weights) |
| External host IDE mounting | **Config documented** | CLI, FastMCP tool execution, and `install-skills` verified locally; host app configs match published specs |

---

## Quick Start

### 1. Install (macOS / Linux / Windows)

Requires **Python 3.11+** (tested on `3.11`, `3.12`, and `3.13`).

<details open>
<summary><b>macOS / Linux (bash / zsh)</b></summary>

```bash
git clone https://github.com/PROFFESOR07/INKMIND.git
cd INKMIND

python3 -m venv .venv
source .venv/bin/activate

pip install -e ".[dev]"
playwright install chromium
```

</details>

<details>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
git clone https://github.com/PROFFESOR07/INKMIND.git
cd INKMIND

py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1

pip install -e ".[dev]"
playwright install chromium
```

</details>

### 2. Verify Setup & Run Your First Notebook

```bash
# Inspect built-in themes and slash-command reference
inkmind themes
inkmind help

# Run the offline automated test suite (no API keys required)
pytest -v

# Build a continuous-flow PDF + PNG + SVG + HTML + Markdown bundle from Markdown
inkmind build examples/sample_input.md --theme academic_sketchbook --flow continuous --output-dir ./output

# Or run the repo showcase generators (results appear in examples/generated/)
python examples/demos/generate_demos.py
python examples/demos/generate_cell_showcase.py
```

---

## Image Generation Setup & Defaults

**Safe by default:** `INKMIND_IMAGE_PROVIDER` defaults to `"none"` so InkMind **never** calls a paid external API unless you explicitly configure one. When `none` is active, deterministic SVG diagrams still render normally, supplied `pregenerated_asset_path` sketches render with handwritten labels, and planned raster visuals display a clean placeholder box showing the exact compiled prompt.

| Mode | Environment Configuration | Cost / Requirement |
| :--- | :--- | :--- |
| **Offline / Safe Default** | `INKMIND_IMAGE_PROVIDER=none` | Free; uses deterministic SVGs & optional `pregenerated_asset_path` / `base64` |
| **Host-LLM Native Mode** | `INKMIND_IMAGE_PROVIDER=host_llm` | Free; connected LLM draws sketches natively & attaches via `attach_illustration` |
| **OpenAI Images** | `INKMIND_IMAGE_PROVIDER=openai`, `INKMIND_IMAGE_MODEL=gpt-image-1`, `INKMIND_IMAGE_API_KEY=...` | Paid external OpenAI API |
| **Google Gemini / Imagen** | `INKMIND_IMAGE_PROVIDER=gemini`, `INKMIND_IMAGE_MODEL=gemini-2.5-flash-image`, `INKMIND_IMAGE_API_KEY=...` | Paid external Gemini API |
| **Local Stable Diffusion** | `INKMIND_IMAGE_PROVIDER=local_sd`, `INKMIND_IMAGE_BASE_URL=http://127.0.0.1:7860` | Free; local Automatic1111 WebUI (`--api`) |
| **Local FLUX / OpenAI-Compat** | `INKMIND_IMAGE_PROVIDER=local_flux`, `INKMIND_IMAGE_BASE_URL=http://127.0.0.1:8000/v1` | Free; local `/v1/images/generations` server |

Additional safeguards: SHA-256 disk caching (`INKMIND_IMAGE_CACHE_DIR`), `INKMIND_IMAGE_REUSE_EXISTING=true`, per-notebook cap (`INKMIND_IMAGE_MAX_PER_NOTEBOOK=6`), and automatic asset QC (`src/inkmind/imaging/qc.py`). Full configuration options are in [`docs/MCP_SETUP.md`](docs/MCP_SETUP.md).

---

## Agent Integrations & Slash Commands

InkMind ships both an interactive **16-tool MCP server** (`inkmind-mcp`) and **8 portable agent skills** under [`skills/`](skills/) (plus root [`SKILL.md`](SKILL.md)).

### Unified `/inkmind` Command & Help

Type `/inkmind-help` in your skill-enabled assistant—or run `inkmind help` in your terminal—to view every option:

```text
/inkmind [flags or natural-language keywords] <topic, file path, or URL>

Feature Flags & Keywords:
  --illustrated / illustrated     illustrated_science_notebook + descriptive + optional visuals
  --flow / continuous / pack      Pack next topic into remaining space to minimize blank gaps (default)
  --topic-per-page                Start each major topic on a fresh page
  --compact | --descriptive       2-col balanced notebook (default) vs. deep comprehensive guide
  --revision / cheatsheet         High-yield exam revision sheet
  --diagrams / flowchart / map    Prioritize deterministic vector SVG diagrams
  --theme <name>                  academic_sketchbook | colourful_whiteboard | engineering_journal |
                                  illustrated_science_notebook | personal_study_journal | custom

Shortcut Commands:
  /inkmind-help       Show complete command & setup reference
  /inkmind-pdf        Compact, continuous-flow multi-format PDF notes
  /inkmind-illustrated Illustration-heavy visual study guide
  /inkmind-compact    Maximum space efficiency
  /inkmind-revision   Rapid exam cheat sheet
  /inkmind-diagrams   Diagram-first flowcharts, concept maps & timelines
  /inkmind-restyle    Reflow/restyle an existing Notebook JSON without rewriting prose
```

### Install Skills Across Coding Agents

```bash
# Install into workspace .agents/skills and global Google Antigravity skills
inkmind install-skills --targets workspace_agents antigravity_global

# Other supported targets: codex_global claude_workspace claude_global
```

### Connect the MCP Server (`inkmind-mcp`)

<details>
<summary><b>Google Antigravity (<code>~/.gemini/config/mcp_config.json</code>)</b></summary>

```json
{
  "mcpServers": {
    "inkmind": {
      "command": "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp",
      "args": ["--transport", "stdio"],
      "env": {
        "INKMIND_WORKSPACE_ROOTS": "/ABSOLUTE/PATH/TO/WORKSPACE",
        "INKMIND_OUTPUT_DIR": "/ABSOLUTE/PATH/TO/WORKSPACE/output",
        "INKMIND_IMAGE_PROVIDER": "none"
      }
    }
  }
}
```

</details>

<details>
<summary><b>Claude Code (<code>.mcp.json</code>)</b></summary>

```json
{
  "mcpServers": {
    "inkmind": {
      "command": "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp",
      "args": [],
      "env": {
        "INKMIND_WORKSPACE_ROOTS": ".",
        "INKMIND_OUTPUT_DIR": "./output",
        "INKMIND_IMAGE_PROVIDER": "none"
      }
    }
  }
}
```

</details>

<details>
<summary><b>OpenAI Codex (<code>~/.codex/config.toml</code>)</b></summary>

```toml
[mcp_servers.inkmind]
command = "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp"
args = ["--transport", "stdio"]

[mcp_servers.inkmind.env]
INKMIND_WORKSPACE_ROOTS = "/ABSOLUTE/PATH/TO/WORKSPACE"
INKMIND_OUTPUT_DIR = "/ABSOLUTE/PATH/TO/WORKSPACE/output"
INKMIND_IMAGE_PROVIDER = "none"
```

</details>

<details>
<summary><b>Web AI Apps — ChatGPT (<code>chatgpt.com</code>), Claude (<code>claude.ai</code>), Gemini (<code>gemini.google.com/devmode</code>)</b></summary>

Web chats run in the provider's cloud and connect over **HTTPS (`streamable-http` on `/mcp`)** rather than local `stdio`. Start InkMind locally in **Host-LLM image mode** (so ChatGPT/Claude/Gemini generate illustrations with **their own built-in image tools—no `INKMIND_IMAGE_API_KEY` needed**):

```bash
export INKMIND_WORKSPACE_ROOTS="$(pwd)"
export INKMIND_OUTPUT_DIR="$(pwd)/output"
export INKMIND_IMAGE_PROVIDER=host_llm

inkmind-mcp --transport streamable-http --host 127.0.0.1 --port 8000 --stateless-http --allow-remote-hosts
```

In a second terminal, expose port `8000` over HTTPS (e.g. `ngrok http 8000` or `cloudflared tunnel --url http://127.0.0.1:8000`) and copy **`https://<your-tunnel-domain>/mcp`**:

- **ChatGPT (`chatgpt.com`):** **Settings → Connectors → Advanced settings → Developer mode (On)** → **Create / Add custom MCP server** → paste `https://<your-tunnel-domain>/mcp` → check the warning box → enable **InkMind** under **`+`** in any chat.
- **Claude Web (`claude.ai`):** **Customize → Connectors (`claude.ai/customize/connectors`) → `+` → Add custom connector** → paste `https://<your-tunnel-domain>/mcp`.
- **Gemini (`gemini.google.com/devmode` / Connected Apps):** Register your HTTPS endpoint in **Gemini Apps Developer Mode** (or **Gemini Enterprise**); for terminal use, Gemini CLI reads local `stdio` in `~/.gemini/settings.json` with no tunnel.

When prompting, tell the assistant to generate unlabelled educational sketches natively from InkMind's `compiled_prompt`, attach them via `attach_illustration`, and export the notebook.

</details>

<details>
<summary><b>Cursor / Any MCP Client / Standalone Chat LLM (JSON → PDF)</b></summary>

For Cursor or any stdio MCP host, configure command `"/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp"` with `INKMIND_WORKSPACE_ROOTS` and `INKMIND_OUTPUT_DIR` pointing at your project folder.

**Using ChatGPT, Gemini Web, or Claude Web without MCP?** Have any LLM generate a structured JSON following [`examples/sample_notes.json`](examples/sample_notes.json) (see schema field guidance in [`references/`](references/)), save it as `notes.json`, and render locally:

```bash
inkmind build notes.json --from-json --theme illustrated_science_notebook --flow continuous
```

</details>

See [`docs/INSTALLATION.md`](docs/INSTALLATION.md) and [`docs/MCP_SETUP.md`](docs/MCP_SETUP.md) for all 16 MCP tools, Host-LLM image flow, and full connector guides.

---

## Architecture Overview

```mermaid
flowchart LR
    Inputs["PDF · PPTX · DOCX · MD · URL · Topic"] --> Extract["Extraction & Structure (extraction/)"]
    Extract --> Pedagogy["Pedagogy & Visual Planner (intelligence/)"]
    Skills["Agent Skill Layer (SKILL.md · 8 Slash Skills · inkmind-mcp)"] --> Pedagogy

    subgraph Engines["Three Visual Engines"]
        direction TB
        HW["Engine A: Handwriting Kinematics (fontTools SVG · Jitter · Arrows · 5 Profiles)"]
        IMG["Engine B: Visual Planner & Image Manager (None · Pregenerated · Local · API + SHA-256 Cache)"]
        CMP["Engine C: Paper Composer & Diagrams (Continuous Flow · 6 Themes · 8 SVG Generators · KaTeX)"]
    end

    Pedagogy --> HW
    Pedagogy --> IMG
    Pedagogy --> CMP

    HW --> Validate["Quality Validator & Exporter"]
    IMG --> Validate
    CMP --> Validate

    Validate --> Exports["PDF · PNG · Layered SVG · Searchable HTML · Markdown"]
```

For module boundaries and plugin hooks, see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) and [`docs/DEVELOPMENT.md`](docs/DEVELOPMENT.md).

---

## Contributing & Community

InkMind is built to grow with educators, students, designers, and engineers:

- **Starter tasks:** Pick up one of our curated tasks in [`docs/GOOD_FIRST_ISSUES.md`](docs/GOOD_FIRST_ISSUES.md).
- **Development guide:** Read [`CONTRIBUTING.md`](CONTRIBUTING.md) for local tooling (`ruff`, `mypy`, `pytest`), visual review checklists, and PR conventions.
- **Themes & visual feedback:** Share new paper palettes in [`docs/THEMES.md`](docs/THEMES.md) or file layout bugs using the `.github/ISSUE_TEMPLATE/` forms.
- **Project direction:** Follow completed milestones and upcoming priorities in [`ROADMAP.md`](ROADMAP.md).
- **Standards & Safety:** Guided by our [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md) and [`SECURITY.md`](SECURITY.md).

---

## License & Attributions

- **InkMind Source Code:** [MIT License](LICENSE) (`Copyright (c) 2026 InkMind Contributors`).
- **Bundled Handwriting Fonts:** `Caveat`, `Patrick Hand`, `Kalam`, `Architects Daughter`, `Inter`, and `JetBrains Mono` under the **SIL Open Font License 1.1** (`src/inkmind/rendering/fonts/`).
- **Bundled Math Typesetting:** **KaTeX** under the **MIT License**.

Full third-party attributions and package credits are documented in [`ACKNOWLEDGEMENTS.md`](ACKNOWLEDGEMENTS.md).
