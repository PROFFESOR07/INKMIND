"""Provider abstraction and configuration for InkMind 2.0 image generation."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from inkmind.schemas.visual import ImagePrompt


class ProviderMode(str, Enum):
    EXTERNAL_PAID = "external_paid"
    LOCAL = "local"
    NONE = "none"
    MOCK = "mock"


@dataclass
class ProviderImageOutput:
    """Raw image payload returned by an `ImageProvider` adapter."""

    image_bytes: bytes
    image_format: str = "png"
    provider_name: str = "none"
    provider_mode: ProviderMode = ProviderMode.NONE
    model: str = ""
    revised_prompt: str | None = None
    is_mock: bool = False


class ImageProvider(ABC):
    """Abstract interface for external and local AI image generation providers."""

    name: str = "base"
    mode: ProviderMode = ProviderMode.NONE
    model: str = ""

    @property
    def is_configured(self) -> bool:
        return True

    @abstractmethod
    def generate_image(
        self,
        prompt: ImagePrompt,
        *,
        quality: str = "standard",
        transparent_background: bool = False,
    ) -> ProviderImageOutput:
        """Generate raster illustration bytes from a structured `ImagePrompt`."""


def aspect_ratio_to_dimensions(aspect_ratio: str, quality: str = "standard") -> tuple[int, int]:
    """Map logical aspect ratio and quality tier to crisp pixel dimensions."""
    high = quality.lower() in {"high", "hd", "large"}
    ar = aspect_ratio.strip()
    if ar == "16:9":
        return (1408, 792) if high else (1024, 576)
    if ar == "1:1":
        return (1024, 1024) if high else (768, 768)
    if ar == "3:2":
        return (1344, 896) if high else (960, 640)
    # Default 4:3 (ideal for notebook explanation + beside-text plates)
    return (1200, 900) if high else (896, 672)
