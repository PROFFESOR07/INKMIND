"""Optional, model-agnostic LLM provider abstraction for InkMind.

InkMind does NOT require any LLM API key for document extraction, validation,
diagram generation, rendering, exporting, or MCP serving. When an external
agent (Claude Code, Codex, Antigravity, etc.) drives InkMind via MCP, that agent
supplies the reasoning directly. These optional adapters are only for standalone
CLI/library usage where the caller explicitly configures a provider.
"""

from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from typing import TypeVar

import httpx
from pydantic import BaseModel

from inkmind.config import InkMindSettings
from inkmind.exceptions import LLMProviderError

logger = logging.getLogger("inkmind.intelligence.llm")

TModel = TypeVar("TModel", bound=BaseModel)


class LLMProvider(ABC):
    """Abstract interface for optional LLM text/JSON generation."""

    name: str = "base"

    @property
    def is_configured(self) -> bool:
        return True

    @abstractmethod
    def generate_text(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.3) -> str:
        """Return a raw text completion."""

    def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[TModel],
        *,
        temperature: float = 0.2,
    ) -> TModel:
        """Generate structured JSON validated against `schema_model`."""
        schema_json = json.dumps(schema_model.model_json_schema(), indent=2)
        enriched_system = (
            f"{system_prompt}\n\n"
            "Respond ONLY with valid JSON matching this JSON Schema (no markdown fences):\n"
            f"{schema_json}"
        )
        raw = self.generate_text(enriched_system, user_prompt, temperature=temperature).strip()
        if raw.startswith("```"):
            lines = raw.splitlines()
            lines = [ln for ln in lines if not ln.strip().startswith("```")]
            raw = "\n".join(lines).strip()
        try:
            return schema_model.model_validate_json(raw)
        except Exception as exc:
            raise LLMProviderError(
                f"Provider '{self.name}' returned JSON that failed schema validation: {exc}"
            ) from exc


class NullLLMProvider(LLMProvider):
    """No-op provider used when InkMind operates offline or via an external MCP agent."""

    name = "none"

    @property
    def is_configured(self) -> bool:
        return False

    def generate_text(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.3) -> str:
        raise LLMProviderError(
            "No LLM provider is configured. Supply structured notes directly via an MCP agent "
            "or set INKMIND_LLM_PROVIDER and INKMIND_LLM_API_KEY."
        )


class OpenAICompatibleProvider(LLMProvider):
    """Adapter for OpenAI API and local OpenAI-compatible servers (Ollama, vLLM, LM Studio)."""

    def __init__(
        self,
        *,
        api_key: str = "",
        model: str = "gpt-4o-mini",
        base_url: str = "https://api.openai.com/v1",
        require_api_key: bool = True,
        timeout: float = 60.0,
    ) -> None:
        self.name = "openai_compatible"
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.require_api_key = require_api_key
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        if self.require_api_key and not self.api_key:
            return False
        return bool(self.model and self.base_url)

    def generate_text(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.3) -> str:
        if not self.is_configured:
            raise LLMProviderError("OpenAI-compatible provider requires model, base_url, and api_key.")
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {
            "model": self.model,
            "temperature": temperature,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/chat/completions", headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            return str(data["choices"][0]["message"]["content"])
        except Exception as exc:
            raise LLMProviderError(f"OpenAI-compatible request failed: {exc}") from exc


class AnthropicProvider(LLMProvider):
    """Adapter for Anthropic Messages API."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "claude-3-5-sonnet-latest",
        base_url: str = "https://api.anthropic.com",
        timeout: float = 60.0,
    ) -> None:
        self.name = "anthropic"
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def generate_text(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.3) -> str:
        if not self.is_configured:
            raise LLMProviderError("Anthropic provider requires INKMIND_LLM_API_KEY and model.")
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.base_url}/v1/messages", headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            parts = [blk.get("text", "") for blk in data.get("content", []) if blk.get("type") == "text"]
            return "\n".join(parts)
        except Exception as exc:
            raise LLMProviderError(f"Anthropic request failed: {exc}") from exc


class GeminiProvider(LLMProvider):
    """Adapter for Google Gemini REST API."""

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-2.5-flash",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout: float = 60.0,
    ) -> None:
        self.name = "gemini"
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def generate_text(self, system_prompt: str, user_prompt: str, *, temperature: float = 0.3) -> str:
        if not self.is_configured:
            raise LLMProviderError("Gemini provider requires INKMIND_LLM_API_KEY and model.")
        url = f"{self.base_url}/models/{self.model}:generateContent"
        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": temperature},
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            candidates = data.get("candidates", [])
            parts = candidates[0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except Exception as exc:
            raise LLMProviderError(f"Gemini request failed: {exc}") from exc


def get_llm_provider(settings: InkMindSettings | None = None) -> LLMProvider:
    """Instantiate the configured optional LLM provider, or NullLLMProvider by default."""
    cfg = settings or InkMindSettings()
    kind = cfg.llm_provider.strip().lower()
    if kind in {"", "none", "null"}:
        return NullLLMProvider()
    if kind == "openai":
        return OpenAICompatibleProvider(
            api_key=cfg.llm_api_key,
            model=cfg.llm_model or "gpt-4o-mini",
            base_url=cfg.llm_base_url or "https://api.openai.com/v1",
            require_api_key=True,
        )
    if kind in {"local_openai", "local", "ollama"}:
        return OpenAICompatibleProvider(
            api_key=cfg.llm_api_key,
            model=cfg.llm_model or "llama3.1",
            base_url=cfg.llm_base_url or "http://localhost:11434/v1",
            require_api_key=False,
        )
    if kind == "anthropic":
        return AnthropicProvider(
            api_key=cfg.llm_api_key,
            model=cfg.llm_model or "claude-3-5-sonnet-latest",
            base_url=cfg.llm_base_url or "https://api.anthropic.com",
        )
    if kind == "gemini":
        return GeminiProvider(
            api_key=cfg.llm_api_key,
            model=cfg.llm_model or "gemini-2.5-flash",
            base_url=cfg.llm_base_url or "https://generativelanguage.googleapis.com/v1beta",
        )
    raise LLMProviderError(
        f"Unknown INKMIND_LLM_PROVIDER '{cfg.llm_provider}'. "
        "Supported values: none, openai, anthropic, gemini, local_openai."
    )
