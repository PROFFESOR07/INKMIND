"""Configuration, logging, and path sandboxing for InkMind 2.0."""

from __future__ import annotations

import logging
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

from inkmind.exceptions import PathSecurityError


class InkMindSettings(BaseSettings):
    """Application settings loaded from environment variables (prefixed with INKMIND_)."""

    model_config = SettingsConfigDict(
        env_prefix="INKMIND_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    workspace_roots: Annotated[list[Path], NoDecode] = Field(default_factory=lambda: [Path.cwd()])
    output_dir: Path = Field(default_factory=lambda: Path.cwd() / "output")
    log_level: str = "INFO"

    # InkMind 2.0 Visual & Layout defaults
    default_theme: str = "academic_sketchbook"
    default_content_density: str = "compact"
    default_page_flow: str = "continuous"
    minimize_blank_space: bool = True
    default_page_size: str = "A4_portrait"
    default_dpi: int = 200

    # Authentic Handwriting Engine
    handwriting_backend: str = "local_kinematic"
    handwriting_synthesis_url: str = ""

    # Image Generation Engine (strictly opt-in; never silently bills a paid API)
    image_provider: str = "none"
    image_model: str = ""
    image_api_key: str = ""
    image_base_url: str = ""
    image_quality: str = "standard"
    image_cache_dir: Path = Field(default_factory=lambda: Path.cwd() / "output" / ".inkmind_cache" / "images")
    image_max_per_notebook: int = 6
    image_max_retries: int = 2
    image_reuse_existing: bool = True

    # Optional OCR
    ocr_enabled: bool = False
    tesseract_cmd: str = "tesseract"

    # Optional LLM adapter
    llm_provider: str = "none"
    llm_model: str = ""
    llm_base_url: str = ""
    llm_api_key: str = ""

    # Optional Vision QA Reviewer
    vision_provider: str = "none"
    vision_model: str = ""
    vision_api_key: str = ""

    # Remote / HTTP MCP Transport Security (for web connectors such as ChatGPT, Claude, Gemini)
    mcp_allowed_hosts: str = ""
    mcp_allow_remote_hosts: bool = False

    def parsed_mcp_allowed_hosts(self) -> list[str]:
        """Parse comma-separated host headers allowed on HTTP/SSE MCP transports."""
        return [h.strip() for h in self.mcp_allowed_hosts.split(",") if h.strip()]

    @field_validator("workspace_roots", mode="before")
    @classmethod
    def _parse_workspace_roots(cls, value: object) -> list[Path]:
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                import json

                loaded = json.loads(stripped)
                return [Path(p).expanduser().resolve() for p in loaded] or [Path.cwd().resolve()]
            parts = [p.strip() for p in stripped.split(",") if p.strip()]
            return [Path(p).expanduser().resolve() for p in parts] or [Path.cwd().resolve()]
        if isinstance(value, (list, tuple)):
            return [Path(p).expanduser().resolve() for p in value]
        return [Path.cwd().resolve()]

    @field_validator("output_dir", "image_cache_dir", mode="before")
    @classmethod
    def _parse_dir_path(cls, value: object) -> Path:
        if isinstance(value, (str, Path)):
            return Path(value).expanduser().resolve()
        return (Path.cwd() / "output").resolve()

    def allowed_read_roots(self) -> list[Path]:
        """Return all directories permitted for safe reading."""
        roots = [r.resolve() for r in self.workspace_roots]
        for extra in (self.output_dir.resolve(), self.image_cache_dir.resolve()):
            if extra not in roots:
                roots.append(extra)
        return roots

    def allowed_write_roots(self) -> list[Path]:
        """Return directories permitted for writing outputs."""
        return [
            self.output_dir.resolve(),
            self.image_cache_dir.resolve(),
            *[r.resolve() for r in self.workspace_roots],
        ]


def configure_logging(level: str = "INFO") -> logging.Logger:
    """Configure InkMind logger to write strictly to stderr (safe for stdio MCP servers)."""
    logger = logging.getLogger("inkmind")
    numeric_level = getattr(logging, level.upper(), logging.INFO)
    logger.setLevel(numeric_level)

    if not logger.handlers:
        handler = logging.StreamHandler(sys.stderr)
        handler.setLevel(numeric_level)
        formatter = logging.Formatter(
            fmt="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    else:
        for existing_handler in logger.handlers:
            existing_handler.setLevel(numeric_level)

    logger.propagate = False
    return logger


def validate_path_within_roots(
    target: str | Path,
    allowed_roots: Iterable[Path],
    *,
    must_exist: bool = False,
) -> Path:
    """Resolve `target` safely and assert it lives inside one of `allowed_roots`.

    Prevents directory traversal (`../`) and symlink escapes outside configured roots.
    """
    if not str(target).strip():
        raise PathSecurityError("Path must not be empty.")

    candidate = Path(target).expanduser()
    if not candidate.is_absolute():
        roots_list = [Path(r).resolve() for r in allowed_roots]
        if not roots_list:
            raise PathSecurityError("No allowed root directories are configured.")
        candidate = roots_list[0] / candidate

    try:
        resolved = candidate.resolve()
    except OSError as exc:
        raise PathSecurityError(f"Failed to resolve path '{target}': {exc}") from exc

    resolved_roots = [Path(r).resolve() for r in allowed_roots]
    if not any(resolved == root or resolved.is_relative_to(root) for root in resolved_roots):
        roots_str = ", ".join(str(r) for r in resolved_roots)
        raise PathSecurityError(
            f"Access denied for path '{resolved}'. Must stay within configured roots: [{roots_str}]."
        )

    if must_exist and not resolved.exists():
        raise PathSecurityError(f"Path does not exist: '{resolved}'.")

    return resolved
