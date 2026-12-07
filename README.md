# InkMind 2.0 (`INKMIND`)

**Understand deeply. Remember naturally.**

InkMind is a modular, model-agnostic AI learning notebook engine that transforms PDFs, PowerPoint decks, Word documents, Markdown, plain text, URLs, or direct topics into authentic, handwritten-style illustrated study notebooks exported across **PDF, PNG, SVG, HTML, and Markdown**.

---

## Core Capabilities

1. **Authentic Handwriting Engine (`src/inkmind/handwriting/`):** Exact-spelling handwriting kinematics across 5 consistent writer profiles (`academic_ink`, `colourful_marker`, `engineering_draft`, `science_pen`, `casual_journal`), `fontTools` SVG glyph-outline paths, hand-drawn underlines, highlighter sweeps, curved ink arrows, and an optional external handwriting-synthesis HTTP interface.
2. **AI Image Generation & Visual Planning (`src/inkmind/imaging/`):** Pedgogical classifier (`essential` / `helpful` / `optional` / `none`), concept-specific unlabelled `ImagePrompt` builder, provider adapters (`OpenAIImageProvider`, `GeminiImageProvider`, `LocalDiffusionProvider` for Stable Diffusion & FLUX, `NullImageProvider`), `pregenerated_asset_path` support, SHA-256 disk caching, and image QC.
3. **Paper Composition & Continuous Page Flow (`src/inkmind/rendering/paper_composer.py`):**
   - **Densities:** `compact` *(default — 2-column spreads)*, `descriptive` *(expanded deep study guide)*, and `revision` *(dense recall sheet)*.
   - **Continuous Flow (`page_flow="continuous"`, default):** Minimizes wasted blank gaps at the bottom of pages by starting the next topic right below the previous one in available space (`↳ continued on next page`) and continuing smoothly on the next page (`(cont.)`). Use `--topic-per-page` / `page_flow="topic_aligned"` if you prefer whole-topic page breaks.

---

## 1. Installation & Setup

### Prerequisites
- **Python 3.11+** (tested on Python 3.12)
- **[uv](https://docs.astral.sh/uv/)** (recommended) or `pip`
- **Chromium or Google Chrome** (used by Playwright for PDF & PNG export)
- **Optional OCR:** `tesseract` binary + `pip install -e ".[ocr]"` for scanned PDFs

### Install From Source

```bash
git clone https://github.com/PROFFESOR07/INKMIND.git
cd INKMIND

uv venv --python 3.12
source .venv/bin/activate
uv pip install -e ".[dev]"

# Install Playwright Chromium browser if Chrome/Chromium isn't already available
playwright install chromium
```

Or using `pip`:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Verify installation:

```bash
inkmind help
inkmind themes
pytest
```

---

## 2. Slash Commands & Help Command

InkMind exposes **one unified slash command** (`/inkmind`) with feature flags and keywords, plus **7 shortcut backslash commands** including `/inkmind-help`.

### Help Commands
- **In any AI client with skills installed:** type `/inkmind-help`, `/inkmind help`, or `/inkmind --help`
- **From your terminal:** run `inkmind help` or `inkmind command "/inkmind --help"`
- **From MCP:** call `parse_skill_command(raw_command="/inkmind-help")`

### Unified Command (`/inkmind`)

```text
/inkmind [features/flags/keywords] <topic or file path or URL>
```

| Subfeature | Flags or Keywords | Resulting Behavior |
| :--- | :--- | :--- |
| **Help** | `/inkmind-help`, `--help`, `help` | Prints full command, flag, keyword, theme, and CLI help |
| **Illustration-heavy** | `--illustrated`, `illustrated`, `illustration-heavy`, `pictures` | `theme="illustrated_science_notebook"`, `content_density="descriptive"`, `include_optional_illustrations=True`, `image_quality="high"` |
| **Minimize blank space** *(default)* | `--flow`, `--continuous`, `--pack`, `continuous`, `pack pages` | `page_flow="continuous"`, `minimize_blank_space=True` |
| **Separate topic pages** | `--topic-per-page`, `--topic-aligned`, `--atomic-pages` | `page_flow="topic_aligned"`, `minimize_blank_space=False` |
| **Density modes** | `--compact` *(default)*, `--descriptive` (`detailed`), `--revision` (`cheatsheet`, `cram`) | Tunes 2-column spreads vs. deep teaching layout vs. exam sheet |
| **Structural diagrams** | `--diagrams`, `--diagrams-only`, `flowchart`, `timeline`, `concept map`, `mind map` | Prioritizes deterministic `generate_diagram` SVG visuals |
| **Themes** | `--theme <name>`, `--sketchbook`, `--whiteboard`, `--engineering`, `--blueprint`, `--science`, `--journal` | Switches paper grid/lines, ink colors, and handwriting profile |
| **Learner depth** | `--beginner` (`eli5`), `--intermediate`, `--advanced` (`rigorous`), `--revision` | Adapts terminology, equations, analogies, and traps |
| **Image backend & quality** | `--provider <openai\|gemini\|local_sd\|local_flux\|none>`, `--quality <standard\|high>`, `--no-images` | Never calls a paid API unless explicitly configured |
| **Sheet layout & exports** | `--landscape`, `--portrait`, `--a4`, `--letter`, `--formats pdf,png`, `--pdf-only`, `--preview` | Controls paper orientation, dimensions, and output files |
| **Restyle existing JSON** | `--restyle <notebook.json>` | Updates style/density/flow without regenerating prose |

### Dedicated Shortcut Slash Commands

| Slash Command | Preset Equivalent |
| :--- | :--- |
| `/inkmind-help` | Shows all commands, flags, keywords, themes, and setup help |
| `/inkmind-pdf` | `/inkmind --compact --flow --formats pdf,png,html,markdown,svg` |
| `/inkmind-illustrated` | `/inkmind --theme illustrated_science_notebook --descriptive --illustrated` |
| `/inkmind-compact` | `/inkmind --compact --flow --minimize-blank-space` |
| `/inkmind-revision` | `/inkmind --revision --level exam_revision --flow` |
| `/inkmind-diagrams` | `/inkmind --diagrams --diagrams-only` |
| `/inkmind-restyle` | `/inkmind --restyle <notebook.json>` |

---

## 3. Using InkMind on Different LLMs & AI Clients

InkMind is completely **model-independent**:
- **Via MCP + Agent Skill (`SKILL.md`):** The host LLM (Claude, GPT/Codex, Gemini/Antigravity, Cursor, Windsurf, Cline, etc.) provides all pedagogical intelligence and invokes InkMind's **15 MCP tools**. No `INKMIND_LLM_API_KEY` is needed.
- **Via Standalone CLI / Python:** Configure `INKMIND_LLM_PROVIDER` (`openai`, `anthropic`, `gemini`, or `local_openai` for Ollama/vLLM/LM Studio) when you want InkMind itself to call an LLM API directly.

### Install All `/inkmind*` Skills Automatically

```bash
# Default: installs to workspace (.agents/skills/) and Antigravity (~/.gemini/config/skills/)
inkmind install-skills

# Or target Claude Code / OpenAI Codex explicitly
inkmind install-skills --targets antigravity_global codex_global claude_global claude_workspace
```

> **Note:** `SKILL.md` links to `./references/*.md`. `inkmind install-skills` copies `SKILL.md`, all shortcut skills, and `references/` automatically.

---

### Option A — Google Antigravity

1. Install skills globally:
   ```bash
   inkmind install-skills --targets antigravity_global workspace_agents
   ```
2. Add the MCP server to `~/.gemini/config/mcp_config.json`:
   ```json
   {
     "mcpServers": {
       "inkmind": {
         "command": "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp",
         "args": ["--transport", "stdio"],
         "env": {
           "INKMIND_WORKSPACE_ROOTS": "/ABSOLUTE/PATH/TO/YOUR_WORKSPACE",
           "INKMIND_OUTPUT_DIR": "/ABSOLUTE/PATH/TO/YOUR_WORKSPACE/output",
           "INKMIND_IMAGE_PROVIDER": "none"
         }
       }
     }
   }
   ```
3. In chat, run `/inkmind-help`, `/inkmind --flow battle of panipat`, or `/inkmind-illustrated lecture.pdf`.

---

### Option B — Claude Code (Anthropic)

1. Install skills globally or per project:
   ```bash
   inkmind install-skills --targets claude_global
   # or: inkmind install-skills --targets claude_workspace
   ```
2. Register the MCP server in `.mcp.json` (project root) or run `claude mcp add`:
   ```json
   {
     "mcpServers": {
       "inkmind": {
         "command": "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp",
         "args": ["--transport", "stdio"],
         "env": {
           "INKMIND_WORKSPACE_ROOTS": ".",
           "INKMIND_OUTPUT_DIR": "./output",
           "INKMIND_IMAGE_PROVIDER": "none"
         }
       }
     }
   }
   ```
3. Invoke `/inkmind`, `/inkmind-help`, `/inkmind-illustrated`, etc. inside Claude Code.

---

### Option C — OpenAI Codex

1. Install skills to `~/.agents/skills/`:
   ```bash
   inkmind install-skills --targets codex_global
   ```
2. Add the MCP server to `~/.codex/config.toml`:
   ```toml
   [mcp_servers.inkmind]
   command = "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp"
   args = ["--transport", "stdio"]

   [mcp_servers.inkmind.env]
   INKMIND_WORKSPACE_ROOTS = "/ABSOLUTE/PATH/TO/YOUR_WORKSPACE"
   INKMIND_OUTPUT_DIR = "/ABSOLUTE/PATH/TO/YOUR_WORKSPACE/output"
   INKMIND_IMAGE_PROVIDER = "none"
   ```

---

### Option D — Cursor, Windsurf, Cline, Zed & Any Other MCP Client

For any client supporting MCP over `stdio`, `sse`, or `streamable-http`:
- **Command (`stdio`):** `/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp --transport stdio`
- **Network transports:**
  ```bash
  inkmind-mcp --transport sse
  # or
  inkmind-mcp --transport streamable-http
  ```
- **Path sandboxing:** Set `INKMIND_WORKSPACE_ROOTS` (comma-separated directories or JSON list) and `INKMIND_OUTPUT_DIR` so every file read/write remains safely scoped inside your project folders.
- **Prompt Portability:** If a client does not load `.agents/skills/` or `~/.claude/skills/`, attach `SKILL.md` + `references/` in its system instructions or rules so that LLM follows InkMind's pedagogy and `parse_skill_command` / `create_notebook` workflow.

---

### Option E — Standalone CLI With Any External LLM API (No MCP Host Needed)

Copy `.env.example` to `.env` and configure one optional LLM adapter (`INKMIND_LLM_PROVIDER`) plus optional image generation (`INKMIND_IMAGE_PROVIDER`):

```bash
# OpenAI
export INKMIND_LLM_PROVIDER=openai
export INKMIND_LLM_MODEL=gpt-4o-mini
export INKMIND_LLM_API_KEY="sk-..."

# Anthropic
export INKMIND_LLM_PROVIDER=anthropic
export INKMIND_LLM_MODEL=claude-3-5-sonnet-latest
export INKMIND_LLM_API_KEY="sk-ant-..."

# Google Gemini
export INKMIND_LLM_PROVIDER=gemini
export INKMIND_LLM_MODEL=gemini-2.5-flash
export INKMIND_LLM_API_KEY="AIza..."

# Local Ollama / vLLM / LM Studio (OpenAI-compatible, no API key needed)
export INKMIND_LLM_PROVIDER=local_openai
export INKMIND_LLM_BASE_URL=http://localhost:11434/v1
export INKMIND_LLM_MODEL=llama3.1
```

Then build directly from CLI:

```bash
inkmind build examples/sample_input.md \
  --theme academic_sketchbook \
  --density compact \
  --flow continuous \
  --formats pdf png html markdown svg \
  --output-dir ./output/my_notes
```

---

## 4. Configuring AI Image Generation & Pre-Generated Illustrations

InkMind defaults to `INKMIND_IMAGE_PROVIDER=none` so it never triggers paid APIs silently. Enable illustrations anytime via:

- **OpenAI Images (`gpt-image-1` / `dall-e-3`):**
  ```bash
  export INKMIND_IMAGE_PROVIDER=openai
  export INKMIND_IMAGE_MODEL=gpt-image-1
  export INKMIND_IMAGE_API_KEY="sk-..."
  ```
- **Google Gemini / Imagen (`gemini-2.5-flash-image` / `imagen-3.0-generate-002`):**
  ```bash
  export INKMIND_IMAGE_PROVIDER=gemini
  export INKMIND_IMAGE_MODEL=gemini-2.5-flash-image
  export INKMIND_IMAGE_API_KEY="AIza..."
  ```
- **Local Stable Diffusion (Automatic1111 `--api` on port `7860`):**
  ```bash
  export INKMIND_IMAGE_PROVIDER=local_sd
  export INKMIND_IMAGE_BASE_URL=http://127.0.0.1:7860
  export INKMIND_IMAGE_MODEL=sdxl
  ```
- **Local FLUX / OpenAI-Compatible Image Server:**
  ```bash
  export INKMIND_IMAGE_PROVIDER=local_flux
  export INKMIND_IMAGE_BASE_URL=http://127.0.0.1:8000/v1
  export INKMIND_IMAGE_MODEL=flux-schnell
  ```
- **Pre-generated Assets (`pregenerated_asset_path`):** Any agent or user with existing PNGs inside `INKMIND_WORKSPACE_ROOTS` can set `visual_plan.pregenerated_asset_path`; InkMind runs QC and embeds them automatically into PDF/PNG/SVG/HTML/assets.

---

## 5. Built-In Themes

| Theme ID | Paper Pattern | Handwriting Profile | Illustration Style |
| :--- | :--- | :--- | :--- |
| `academic_sketchbook` *(default)* | Ivory lined paper | `academic_ink` (`Caveat` + `Patrick Hand`) | `pencil_sketch` |
| `colourful_whiteboard` | Crisp whiteboard | `colourful_marker` (`Kalam` + `Patrick Hand`) | `marker_diagram` |
| `engineering_journal` | Blueprint grid paper | `engineering_draft` (`Architects Daughter`) | `technical_cross_section` |
| `illustrated_science_notebook` | Warm archival sketch paper | `science_pen` (`Caveat` + `Kalam`) | `colored_pencil` |
| `personal_study_journal` | Cozy ruled sheets | `casual_journal` (`Caveat` + `Patrick Hand`) | `ink_and_wash` |
| `custom` | User-specified | Resolved / custom `HandwritingStyle` | User-specified |

*(Legacy aliases `minimal_notebook`, `whiteboard_classroom`, `engineering_notes`, and `visual_mind_map` remain supported.)*

---

## 6. MCP Server Tools (15 Tools)

`parse_skill_command` · `extract_document` · `analyse_content` · `generate_notes` · `create_visual_plan` · `generate_illustration` · `generate_diagram` · `render_handwriting` · `compose_page` · `render_notes` · `preview_notebook` · `update_notebook_style` · `export_notes` · `create_notebook` · `validate_notebook`.

See [references/mcp-usage.md](references/mcp-usage.md) and [docs/MCP_SETUP.md](docs/MCP_SETUP.md) for complete parameter and schema details.

---

## 7. Verification & Demos

```bash
# Static type checking & full test suite
mypy src
pytest -v

# Generate v1 baseline & v2 compact/descriptive demos
python examples/demos/generate_demos.py
python examples/demos/generate_v2_comparison.py
```

## Documentation

- [Architecture & Engines](docs/ARCHITECTURE.md)
- [Installation & Multi-Client Skill Setup](docs/INSTALLATION.md)
- [MCP & Image Provider Setup](docs/MCP_SETUP.md)
- [Themes & Font Licenses](docs/THEMES.md)
- [Development Guide](docs/DEVELOPMENT.md)
- [Roadmap](docs/ROADMAP.md)
