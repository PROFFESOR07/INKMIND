"""Pluggable handwriting synthesis backend abstraction.

Allows optional external handwriting-synthesis models (e.g., RNN/stroke servers)
to be plugged in, while clearly distinguishing deterministic local glyph/kinematic
rendering from ML synthesis.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass

import httpx

from inkmind.exceptions import HandwritingError
from inkmind.schemas.visual import HandwritingBackendType, HandwritingStyle

logger = logging.getLogger("inkmind.handwriting.backend")


@dataclass
class SynthesisResult:
    """Result returned by a handwriting synthesis backend."""

    text: str
    backend_used: str
    is_ml_synthesized: bool
    svg_snippet: str | None = None
    html_snippet: str | None = None
    warning: str | None = None


class HandwritingBackend(ABC):
    """Interface for pluggable handwriting rendering or synthesis backends."""

    name: str = "base"

    @property
    def is_available(self) -> bool:
        return True

    @abstractmethod
    def synthesize_line(self, text: str, style: HandwritingStyle, *, role: str = "body") -> SynthesisResult:
        """Render or synthesize a single line/phrase of handwriting."""


class HttpSynthesisBackend(HandwritingBackend):
    """Optional adapter for a remote/local text-to-handwriting SVG synthesis microservice."""

    name = "external_synthesis"

    def __init__(self, endpoint_url: str, timeout: float = 15.0) -> None:
        self.endpoint_url = endpoint_url.strip().rstrip("/")
        self.timeout = timeout

    @property
    def is_available(self) -> bool:
        return bool(self.endpoint_url)

    def synthesize_line(self, text: str, style: HandwritingStyle, *, role: str = "body") -> SynthesisResult:
        if not self.is_available:
            raise HandwritingError("External handwriting synthesis endpoint URL is not configured.")
        payload = {
            "text": text,
            "role": role,
            "pen_color": style.pen_color if role != "annotation" else style.secondary_pen_color,
            "thickness": style.pen_thickness_px,
            "style_profile": style.profile,
        }
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(f"{self.endpoint_url}/synthesize", json=payload)
                resp.raise_for_status()
                data = resp.json()
            svg = str(data.get("svg", "")).strip()
            if not svg.startswith("<svg") and not svg.startswith("<path"):
                raise HandwritingError("External handwriting synthesis response did not return valid SVG.")
            return SynthesisResult(
                text=text,
                backend_used="external_synthesis",
                is_ml_synthesized=True,
                svg_snippet=svg,
            )
        except Exception as exc:
            raise HandwritingError(f"External handwriting synthesis failed: {exc}") from exc


def select_handwriting_backend(style: HandwritingStyle) -> str:
    """Return active backend mode without silently faking ML synthesis."""
    if style.backend == HandwritingBackendType.EXTERNAL_SYNTHESIS and style.synthesis_endpoint:
        return "external_synthesis"
    if style.backend == HandwritingBackendType.FONT_ONLY:
        return "font_only"
    return "local_kinematic"
