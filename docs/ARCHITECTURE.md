# InkMind 2.0 Architecture

InkMind 2.0 separates visual notebook generation into **three independent engines** layered beneath the portable Agent Skill (`SKILL.md`), slash-command router (`skill_router.py`), and 15-tool MCP Server (`inkmind-mcp`).

```text
┌─────────────────────────────────────────────────────────────────────────┐
│ Layer A: Portable Agent Skill (SKILL.md + skill_router + 8 skills)      │
│ Layer B: FastMCP / MCPServer v2 (15 Tools in inkmind.mcp.server)        │
└──────┬──────────────────────┬───────────────────────┬───────────────────┘
       │                      │                       │
┌──────▼──────────┐ ┌─────────▼───────────┐ ┌─────────▼───────────────────┐
│ Engine A:       │ │ Engine B:           │ │ Engine C:                   │
│ Handwriting     │ │ AI Image Generation │ │ Paper Composition           │
│ (handwriting/)  │ │ (imaging/)          │ │ (rendering/paper_composer)  │
│                 │ │                     │ │                             │
│ • 5 Profiles    │ │ • Prompt Builder    │ │ • Compact (default 2-col)   │
│ • Kinematics    │ │ • OpenAI / Gemini   │ │ • Descriptive (rich guide)  │
│ • fontTools SVG │ │ • Local SD / FLUX   │ │ • Revision (cheat-sheet)    │
│ • Ext Backend   │ │ • Cache + Image QC  │ │ • Layered SVG / PDF / HTML  │
└─────────────────┴─┴─────────────────────┴─┴─────────────────────────────┘
```

## 1. Authentic Handwriting Engine (`src/inkmind/handwriting/`)
- **Text-preserving guarantee:** Never delegates exact prose to raster image generators.
- **Deterministic local kinematics (`kinematics.py` + `glyph_svg.py`):** Uses `fontTools` (`TTFont` + `SVGPathPen`) to emit perturbed glyph-outline SVG `<path>` elements for headings/callouts, and word-level baseline drift, rotation micro-jitter, varied spacing, hand-drawn SVG underlines, highlighter sweeps, and curved ink arrows for flowing prose—keeping PDF text selectable and spelling 100% accurate.
- **Pluggable synthesis interface (`synthesis_backend.py`):** Exposes `HandwritingBackend` and `HttpSynthesisBackend` so an external neural stroke-synthesis server can be added without modifying renderers. When no synthesis server is configured, InkMind explicitly reports `local_kinematic` and never claims ML synthesis.

## 2. AI Image Generation Engine (`src/inkmind/imaging/`)
- **Visual planning (`intelligence/visual_planner.py`):** Classifies each concept (`essential`, `helpful`, `optional`, `none`) and constructs concept-specific `ImagePrompt`s instructing generators to produce unlabelled hand-sketched/scientific art so InkMind overlays exact handwritten labels separately.
- **Provider adapters (`providers.py`):** Supports `OpenAIImageProvider`, `GeminiImageProvider`, `LocalDiffusionProvider` (Automatic1111 WebUI & OpenAI-compatible FLUX/SD), `NullImageProvider`, and test-only `MockImageProvider`.
- **Cost, cache & QC (`cache.py`, `qc.py`, `manager.py`):** Never silently invokes a paid provider (`INKMIND_IMAGE_PROVIDER=none` by default). Caches generated assets by prompt/style/provider SHA-256 hash, validates dimensions, format, aspect ratio, transparency, and duplicate hashes, and renders honest `PENDING AI ILLUSTRATION` plates when unconfigured.

## 3. Paper Composition & Layered Export (`src/inkmind/rendering/`)
- **Paper-savvy spreads (`paper_composer.py`):** Integrates `spread_pair` (`beside_explanation` visual plates linked by hand-drawn arrows) and `compact_grid_pair` side-by-side blocks directly onto ruled/grid/dot/sketch paper textures.
- **Layered SVG output (`svg_renderer.py`):** Organizes pages into explicit SVG groups (`#layer-background`, `#layer-images`, `#layer-diagrams`, `#layer-annotations`, `#layer-text`) supporting embedded raster `<image>` assets alongside editable text and vector strokes.
