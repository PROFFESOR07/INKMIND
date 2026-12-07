# MCP & Image Provider Setup Guide (InkMind 2.0)

InkMind 2.0 exposes **16 MCP tools** over `stdio`, `sse`, or `streamable-http` via `inkmind-mcp` (or `inkmind serve`).

---

## Image Generation Without Any Server API Key (Host-LLM Native Mode)

If you use InkMind from **ChatGPT (`chatgpt.com`)**, **Claude (`claude.ai` / Claude Desktop)**, **Gemini**, or **Google Antigravity**, you do **not** need `INKMIND_IMAGE_API_KEY`. The connected LLM can generate unlabelled sketches with **its own built-in image generator** and hand them directly to InkMind:

```bash
export INKMIND_IMAGE_PROVIDER=host_llm   # or leave default "none"
```

### How Host-LLM Image Flow Works
1. Call **`create_visual_plan`** (or **`generate_illustration`**) — InkMind returns `compiled_prompt` (already instructed to produce clean, text-free notebook sketches) plus `host_llm_instructions`.
2. The connected LLM uses **its own native image tool** (e.g., ChatGPT image generation or Gemini image generation) using `compiled_prompt`.
3. Pass the generated image to **`attach_illustration`** (`image_base64="..."` / `data:image/png;base64,...` for cloud/web LLMs, or `image_path="..."` for local agents). InkMind validates & caches it in `output/.inkmind_cache/images` and returns a compact `pregenerated_asset_path` + `visual_plan_snippet`.
   *(Alternatively, set `visual_plan.pregenerated_image_base64` directly inside `structured_notes`.)*
4. Call **`create_notebook`** or **`compose_page` -> `export_notes`** — InkMind embeds the sketch cleanly onto ruled/dot/grid notebook paper with separate handwritten label chips.

---

## Optional Server-Side Image Backends (`INKMIND_IMAGE_PROVIDER`)

By default (`INKMIND_IMAGE_PROVIDER=none`), InkMind **never** calls a paid external image API silently.

### Option A — Host-LLM Delegation (Free / Zero Server API Key)
```bash
export INKMIND_IMAGE_PROVIDER=host_llm
```

### Option B — OpenAI Images (`gpt-image-1` / `dall-e-3`, Paid External API)
```bash
export INKMIND_IMAGE_PROVIDER=openai
export INKMIND_IMAGE_MODEL=gpt-image-1
export INKMIND_IMAGE_API_KEY="sk-..."
export INKMIND_IMAGE_QUALITY=standard   # standard | high
```

### Option C — Google Gemini / Imagen (`gemini-2.5-flash-image` / `imagen-3.0-generate-002`, Paid External API)
```bash
export INKMIND_IMAGE_PROVIDER=gemini
export INKMIND_IMAGE_MODEL=gemini-2.5-flash-image
export INKMIND_IMAGE_API_KEY="AIza..."
```

### Option D — Local Stable Diffusion (Automatic1111 WebUI)
Start Automatic1111 with `--api` enabled (default port `7860`):
```bash
export INKMIND_IMAGE_PROVIDER=local_sd
export INKMIND_IMAGE_BASE_URL=http://127.0.0.1:7860
export INKMIND_IMAGE_MODEL=sdxl
```

### Option E — Local FLUX / OpenAI-Compatible Diffusion Server
Point InkMind at any local `/v1/images/generations` server:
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

---

## Web & Cloud AI Clients (`chatgpt.com`, `claude.ai`, `gemini.google.com`)

Web browsers run in OpenAI/Anthropic/Google clouds and **cannot spawn a local `stdio` process directly**. They connect over **HTTPS** (`streamable-http` on `/mcp` or `sse` on `/sse`).

### Step 1: Start InkMind as a Remote-Ready Streamable HTTP MCP Server
```bash
cd INKMIND
source .venv/bin/activate

export INKMIND_WORKSPACE_ROOTS="$(pwd)"
export INKMIND_OUTPUT_DIR="$(pwd)/output"
export INKMIND_IMAGE_PROVIDER=host_llm

inkmind-mcp \
  --transport streamable-http \
  --host 127.0.0.1 \
  --port 8000 \
  --stateless-http \
  --allow-remote-hosts
```
*(Or pass `--allowed-hosts your-tunnel-domain.ngrok-free.app` instead of `--allow-remote-hosts` to restrict accepted `Host` headers strictly.)*

### Step 2: Expose Your Local Server Over HTTPS
Use **ngrok** or **Cloudflare Tunnel** in a second terminal (or deploy the command above to a cloud VM behind HTTPS):

```bash
# Option 1: ngrok
ngrok http 8000

# Option 2: Cloudflare Quick Tunnel (no account needed)
cloudflared tunnel --url http://127.0.0.1:8000
```
Copy the generated `https://...` forwarding URL and append **`/mcp`** (for example: `https://abc123.ngrok-free.app/mcp`).

> [!IMPORTANT]
> Exported `.pdf`, `.png`, `.svg`, and `.html` files are written directly into `INKMIND_OUTPUT_DIR` (`./output`) on the machine running `inkmind-mcp`. Ask `preview_notebook(return_base64=True)` if you want the cloud LLM to visually inspect pages in chat. For public cloud deployments, put OAuth or reverse-proxy authentication in front of `/mcp`.

---

### Connect on ChatGPT (`chatgpt.com` / ChatGPT Desktop)

Requires a ChatGPT account with **Developer mode** access under **Connectors** (e.g., Plus / Pro / supported Workspace tiers):

1. Open **[chatgpt.com](https://chatgpt.com)** → click your profile → **Settings**.
2. Go to **Connectors** *(or **Apps & Connectors**)* → **Advanced settings** → toggle **Developer mode** **On**.
3. Click **Create** *(or **Add custom MCP server**)*:
   - **Name:** `InkMind`
   - **Description:** `Generate handwritten-style illustrated PDF/PNG/HTML study notebooks`
   - **MCP Server URL:** `https://<your-tunnel-domain>/mcp`
   - **Authentication:** `No authentication` *(for a personal private tunnel; use OAuth for shared deployments)*
4. Check **"I understand and want to continue"** and click **Create**.
5. Start a new chat → click **`+`** in the message box → enable **Developer mode / InkMind**.
6. Prompt example:
   > *"Teach me the Working Principle of a Transformer as an InkMind handwritten PDF. Use InkMind `create_visual_plan`, generate clean unlabelled sketches yourself for the essential visuals, attach them with `attach_illustration`, and export PDF + PNG with continuous compact layout."*

---

### Connect on Claude Web (`claude.ai` Custom Connectors)

1. Open **[claude.ai](https://claude.ai)** → **Customize → Connectors** (`claude.ai/customize/connectors`).
2. Click **`+` → Add custom connector** (for Team/Enterprise, an admin adds it first under **Organization Settings → Connectors**).
3. Enter Name `InkMind` and your public HTTPS URL `https://<your-tunnel-domain>/mcp`, choose auth (`No sign-in` for private test tunnels or OAuth), and click **Add**.
4. In any chat, click **`+`** in the composer to toggle **InkMind** on.

---

### Connect on Gemini (`gemini.google.com` & Gemini CLI)

- **Gemini Web (`gemini.google.com/devmode` / Connected Apps Platform):** Google supports HTTPS remote MCP endpoints through **Gemini Apps Developer Mode** (`gemini.google.com/devmode`) and the **Connected Apps Platform / Gemini Enterprise** (Google Cloud Console). Open `gemini.google.com` → **Settings → Gemini Apps Developer Mode** (or visit `gemini.google.com/devmode`) → **+ Create new** → enter your `https://<your-tunnel-domain>/mcp` URL. *(Note: Consumer `gemini.google.com` accounts without Developer Mode or Workspace Connected Apps enabled cannot add arbitrary custom MCP servers directly in standard consumer chat settings.)*
- **Gemini CLI (`~/.gemini/settings.json`):** Supports local `stdio` directly with zero tunnel needed:
  ```json
  {
    "mcpServers": {
      "inkmind": {
        "command": "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp",
        "args": ["--transport", "stdio"],
        "env": {
          "INKMIND_WORKSPACE_ROOTS": "/ABSOLUTE/PATH/TO/WORKSPACE",
          "INKMIND_OUTPUT_DIR": "/ABSOLUTE/PATH/TO/WORKSPACE/output",
          "INKMIND_IMAGE_PROVIDER": "host_llm"
        }
      }
    }
  }
  ```

---

## Local Desktop & Coding Agent MCP Configs (`stdio`, No Tunnel Needed)

### Google Antigravity (`~/.gemini/config/mcp_config.json`)
```json
{
  "mcpServers": {
    "inkmind": {
      "command": "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp",
      "args": ["--transport", "stdio"],
      "env": {
        "INKMIND_WORKSPACE_ROOTS": "/ABSOLUTE/PATH/TO/WORKSPACE",
        "INKMIND_OUTPUT_DIR": "/ABSOLUTE/PATH/TO/WORKSPACE/output",
        "INKMIND_IMAGE_PROVIDER": "host_llm"
      }
    }
  }
}
```

### Claude Code / Claude Desktop (`.mcp.json` or `claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "inkmind": {
      "command": "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp",
      "args": [],
      "env": {
        "INKMIND_WORKSPACE_ROOTS": ".",
        "INKMIND_OUTPUT_DIR": "./output",
        "INKMIND_IMAGE_PROVIDER": "host_llm"
      }
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.inkmind]
command = "/ABSOLUTE/PATH/TO/INKMIND/.venv/bin/inkmind-mcp"
args = ["--transport", "stdio"]

[mcp_servers.inkmind.env]
INKMIND_WORKSPACE_ROOTS = "/ABSOLUTE/PATH/TO/WORKSPACE"
INKMIND_OUTPUT_DIR = "/ABSOLUTE/PATH/TO/WORKSPACE/output"
INKMIND_IMAGE_PROVIDER = "host_llm"
```
