# MCP & Image Provider Setup Guide (InkMind 2.0)

InkMind 2.0 exposes **15 MCP tools** over `stdio`, `sse`, or `streamable-http` via `inkmind-mcp`.

## Image Generation Provider Configuration

By default (`INKMIND_IMAGE_PROVIDER=none`), InkMind **never** calls a paid external image API silently. Instead, it compiles concept-specific `ImagePrompt`s and renders clear pending illustration frames with handwritten overlay labels.

### Option A — OpenAI Images (`gpt-image-1` / `dall-e-3`, Paid External API)
```bash
export INKMIND_IMAGE_PROVIDER=openai
export INKMIND_IMAGE_MODEL=gpt-image-1
export INKMIND_IMAGE_API_KEY="sk-..."
export INKMIND_IMAGE_QUALITY=standard   # standard | high
```

### Option B — Google Gemini / Imagen (`gemini-2.5-flash-image` / `imagen-3.0-generate-002`, Paid External API)
```bash
export INKMIND_IMAGE_PROVIDER=gemini
export INKMIND_IMAGE_MODEL=gemini-2.5-flash-image
export INKMIND_IMAGE_API_KEY="AIza..."
```

### Option C — Local Stable Diffusion (Automatic1111 WebUI)
Start Automatic1111 with `--api` enabled (default port `7860`):
```bash
export INKMIND_IMAGE_PROVIDER=local_sd
export INKMIND_IMAGE_BASE_URL=http://127.0.0.1:7860
export INKMIND_IMAGE_MODEL=sdxl
```

### Option D — Local FLUX / OpenAI-Compatible Diffusion Server
Point InkMind at any local `/v1/images/generations` server (e.g., ComfyUI/Diffusers OpenAI wrapper):
```bash
export INKMIND_IMAGE_PROVIDER=local_flux
export INKMIND_IMAGE_BASE_URL=http://127.0.0.1:8000/v1
export INKMIND_IMAGE_MODEL=flux-schnell
```

### Cost, Cache & Privacy Controls
- `INKMIND_IMAGE_CACHE_DIR=./output/.inkmind_cache/images` — Content-addressed SHA-256 disk cache.
- `INKMIND_IMAGE_REUSE_EXISTING=true` — Reuses cached illustrations across repeated builds.
- `INKMIND_IMAGE_MAX_PER_NOTEBOOK=6` — Caps image API calls per notebook.
- `INKMIND_IMAGE_MAX_RETRIES=2` — Retries transient provider or QC failures.

## Client MCP Configuration Examples

### Google Antigravity (`~/.gemini/config/mcp_config.json`)
```json
{
  "mcpServers": {
    "inkmind": {
      "command": "/ABSOLUTE/PATH/TO/inkmind/.venv/bin/inkmind-mcp",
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

### Claude Code (`.mcp.json`)
```json
{
  "mcpServers": {
    "inkmind": {
      "command": "/ABSOLUTE/PATH/TO/inkmind/.venv/bin/inkmind-mcp",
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

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.inkmind]
command = "/ABSOLUTE/PATH/TO/inkmind/.venv/bin/inkmind-mcp"
args = ["--transport", "stdio"]

[mcp_servers.inkmind.env]
INKMIND_WORKSPACE_ROOTS = "/ABSOLUTE/PATH/TO/WORKSPACE"
INKMIND_OUTPUT_DIR = "/ABSOLUTE/PATH/TO/WORKSPACE/output"
INKMIND_IMAGE_PROVIDER = "none"
```
