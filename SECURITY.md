# Security Policy

## Supported Versions

Security fixes are applied to the latest state of the `main` branch (`v0.2.x`).

| Version | Supported |
| :--- | :--- |
| `0.2.x` (`main`) | Yes |
| `< 0.2.0` | No (upgrade to `0.2.x`) |

---

## Reporting a Vulnerability

**Please do not open a public GitHub issue for suspected security vulnerabilities.**

Instead, report vulnerabilities privately through GitHub's Private Vulnerability Reporting:

- Go to **[Security Advisories on GitHub](https://github.com/PROFFESOR07/INKMIND/security/advisories/new)** (or reach out directly via [@PROFFESOR07](https://github.com/PROFFESOR07) if private advisories are unavailable).

Include as much detail as possible:
1. Affected module or MCP tool (e.g., `extraction`, `mcp/server.py`, `rendering`, `imaging/providers`).
2. Step-by-step reproduction instructions or minimal proof-of-concept input.
3. Potential impact (e.g., arbitrary local file read outside `workspace_roots`, SSRF, script injection in HTML/SVG export, or credential leakage).

We aim to acknowledge reports promptly, investigate root causes, and coordinate a fix before public disclosure.

---

## InkMind Security Model & Threat Surface

InkMind processes untrusted educational inputs (PDFs, Office files, Markdown, URLs) and exposes an MCP server. Key areas contributors and operators should understand:

### 1. Filesystem Path Sandboxing
- `validate_path_within_roots()` enforces that MCP tools only read from `allowed_read_roots()` (`workspace_roots`) and only write outputs inside `allowed_write_roots()` (`output_dir` / explicitly allowed paths).
- Path traversal attempts (`../`, symlink escapes outside permitted roots) raise `PathSecurityError`.

### 2. HTML / SVG / Playwright Rendering
- InkMind executes Playwright Chromium headless renders of Jinja2 HTML templates for PDF and PNG exports.
- User-supplied source text, URLs, labels, and SVG diagram text must always be escaped before insertion into templates or SVG strings. Never inject raw unescaped `<script>` or external `file://` payloads from untrusted inputs.

### 3. URL Ingestion (`url` source mode)
- Fetching external URLs can carry SSRF and untrusted-content risks. Only fetch user-intended public URLs in trusted environments; avoid exposing `inkmind-mcp` unauthenticated on public networks.

### 4. API Keys & Secrets
- External providers read API keys solely from environment variables (`INKMIND_IMAGE_API_KEY`, `INKMIND_LLM_API_KEY`, `INKMIND_VISION_API_KEY`).
- Keys must never be logged, echoed into generated notebooks/metadata, cached inside manifests, or committed to git (`.env` is gitignored).
