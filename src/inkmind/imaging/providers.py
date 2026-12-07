"""Image provider adapters: OpenAI, Gemini/Imagen, Local SD/FLUX, Null, and Mock (tests only)."""

from __future__ import annotations

import base64
import io
import logging

import httpx
from PIL import Image, ImageDraw

from inkmind.config import InkMindSettings
from inkmind.exceptions import ImageGenerationError
from inkmind.imaging.base import (
    ImageProvider,
    ProviderImageOutput,
    ProviderMode,
    aspect_ratio_to_dimensions,
)
from inkmind.schemas.visual import ImagePrompt

logger = logging.getLogger("inkmind.imaging.providers")


class NullImageProvider(ImageProvider):
    """Explicit no-op provider when no image generation backend is configured."""

    name = "none"
    mode = ProviderMode.NONE
    model = ""

    @property
    def is_configured(self) -> bool:
        return False

    def generate_image(
        self,
        prompt: ImagePrompt,
        *,
        quality: str = "standard",
        transparent_background: bool = False,
    ) -> ProviderImageOutput:
        raise ImageGenerationError(
            "No AI image generation provider is configured (INKMIND_IMAGE_PROVIDER=none). "
            "Configure OpenAI, Gemini, or a local Stable Diffusion / FLUX endpoint to generate raster illustrations."
        )


class HostLLMImageProvider(ImageProvider):
    """Explicit delegation mode telling the calling LLM to generate illustrations natively."""

    name = "host_llm"
    mode = ProviderMode.NONE
    model = "host-native"

    @property
    def is_configured(self) -> bool:
        return False

    def generate_image(
        self,
        prompt: ImagePrompt,
        *,
        quality: str = "standard",
        transparent_background: bool = False,
    ) -> ProviderImageOutput:
        raise ImageGenerationError(
            "Host LLM delegation active (INKMIND_IMAGE_PROVIDER=host_llm). Generate the image using the "
            "calling LLM's native image tool and attach it via `attach_illustration` or "
            "`pregenerated_image_base64` / `pregenerated_asset_path`."
        )


class OpenAIImageProvider(ImageProvider):
    """Adapter for OpenAI Images API (`gpt-image-1` or `dall-e-3`)."""

    name = "openai"
    mode = ProviderMode.EXTERNAL_PAID

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gpt-image-1",
        base_url: str = "https://api.openai.com/v1",
        timeout: float = 90.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client = client

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    @staticmethod
    def _map_size(aspect_ratio: str, model: str) -> str:
        if "dall-e-3" in model:
            if aspect_ratio == "16:9":
                return "1792x1024"
            if aspect_ratio in {"3:4", "2:3"}:
                return "1024x1792"
            return "1024x1024"
        if aspect_ratio in {"16:9", "4:3", "3:2"}:
            return "1536x1024"
        if aspect_ratio in {"3:4", "2:3", "9:16"}:
            return "1024x1536"
        return "1024x1024"

    def generate_image(
        self,
        prompt: ImagePrompt,
        *,
        quality: str = "standard",
        transparent_background: bool = False,
    ) -> ProviderImageOutput:
        if not self.is_configured:
            raise ImageGenerationError("OpenAIImageProvider requires INKMIND_IMAGE_API_KEY.")

        payload: dict[str, object] = {
            "model": self.model,
            "prompt": prompt.to_provider_prompt(),
            "size": self._map_size(prompt.aspect_ratio, self.model),
            "n": 1,
        }
        if "gpt-image" in self.model:
            payload["quality"] = "high" if quality in {"high", "hd"} else "medium"
            if transparent_background:
                payload["background"] = "transparent"
        else:
            payload["response_format"] = "b64_json"
            payload["quality"] = "hd" if quality in {"high", "hd"} else "standard"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            if self._client is not None:
                resp = self._client.post(f"{self.base_url}/images/generations", headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(f"{self.base_url}/images/generations", headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()

            item = data["data"][0]
            if item.get("b64_json"):
                raw_bytes = base64.b64decode(item["b64_json"])
            elif item.get("url"):
                with httpx.Client(timeout=self.timeout) as dl:
                    img_resp = dl.get(item["url"])
                    img_resp.raise_for_status()
                    raw_bytes = img_resp.content
            else:
                raise ImageGenerationError("OpenAI image response contained neither b64_json nor url.")

            return ProviderImageOutput(
                image_bytes=raw_bytes,
                image_format="png",
                provider_name=self.name,
                provider_mode=self.mode,
                model=self.model,
                revised_prompt=item.get("revised_prompt"),
            )
        except ImageGenerationError:
            raise
        except Exception as exc:
            raise ImageGenerationError(f"OpenAI image generation failed: {exc}") from exc


class GeminiImageProvider(ImageProvider):
    """Adapter for Google Gemini / Imagen image generation REST API."""

    name = "gemini"
    mode = ProviderMode.EXTERNAL_PAID

    def __init__(
        self,
        *,
        api_key: str,
        model: str = "gemini-2.5-flash-image",
        base_url: str = "https://generativelanguage.googleapis.com/v1beta",
        timeout: float = 90.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._client = client

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key and self.model)

    def generate_image(
        self,
        prompt: ImagePrompt,
        *,
        quality: str = "standard",
        transparent_background: bool = False,
    ) -> ProviderImageOutput:
        if not self.is_configured:
            raise ImageGenerationError("GeminiImageProvider requires INKMIND_IMAGE_API_KEY.")

        headers = {"Content-Type": "application/json", "x-goog-api-key": self.api_key}
        is_imagen = "imagen" in self.model.lower()
        if is_imagen:
            url = f"{self.base_url}/models/{self.model}:predict"
            payload: dict[str, object] = {
                "instances": [{"prompt": prompt.to_provider_prompt()}],
                "parameters": {"sampleCount": 1, "aspectRatio": prompt.aspect_ratio or "4:3"},
            }
        else:
            url = f"{self.base_url}/models/{self.model}:generateContent"
            payload = {
                "contents": [{"role": "user", "parts": [{"text": prompt.to_provider_prompt()}]}],
                "generationConfig": {"responseModalities": ["IMAGE", "TEXT"]},
            }

        try:
            if self._client is not None:
                resp = self._client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(url, headers=headers, json=payload)
                    resp.raise_for_status()
                    data = resp.json()

            b64_data: str | None = None
            mime_fmt = "png"
            if is_imagen:
                preds = data.get("predictions", [])
                if preds and preds[0].get("bytesBase64Encoded"):
                    b64_data = preds[0]["bytesBase64Encoded"]
            else:
                for cand in data.get("candidates", []):
                    for part in cand.get("content", {}).get("parts", []):
                        inline = part.get("inlineData") or part.get("inline_data")
                        if inline and inline.get("data"):
                            b64_data = inline["data"]
                            mime = str(inline.get("mimeType", "image/png"))
                            mime_fmt = mime.split("/")[-1] if "/" in mime else "png"
                            break

            if not b64_data:
                raise ImageGenerationError("Gemini image response contained no inline image bytes.")

            return ProviderImageOutput(
                image_bytes=base64.b64decode(b64_data),
                image_format=mime_fmt,
                provider_name=self.name,
                provider_mode=self.mode,
                model=self.model,
            )
        except ImageGenerationError:
            raise
        except Exception as exc:
            raise ImageGenerationError(f"Gemini image generation failed: {exc}") from exc


class LocalDiffusionProvider(ImageProvider):
    """Adapter for locally hosted Stable Diffusion (Automatic1111) or FLUX OpenAI-compatible servers."""

    name = "local_diffusion"
    mode = ProviderMode.LOCAL

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:7860",
        model: str = "flux-schnell",
        api_mode: str = "a1111",  # a1111 | openai_compatible
        timeout: float = 120.0,
        client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_mode = api_mode
        self.timeout = timeout
        self._client = client

    @property
    def is_configured(self) -> bool:
        return bool(self.base_url)

    def generate_image(
        self,
        prompt: ImagePrompt,
        *,
        quality: str = "standard",
        transparent_background: bool = False,
    ) -> ProviderImageOutput:
        w, h = aspect_ratio_to_dimensions(prompt.aspect_ratio, quality)
        if self.api_mode == "openai_compatible":
            endpoint = f"{self.base_url}/images/generations"
            payload: dict[str, object] = {
                "model": self.model,
                "prompt": prompt.to_provider_prompt(),
                "size": f"{w}x{h}",
                "n": 1,
                "response_format": "b64_json",
            }
        else:
            endpoint = f"{self.base_url}/sdapi/v1/txt2img"
            payload = {
                "prompt": prompt.to_provider_prompt(),
                "negative_prompt": ", ".join(prompt.negative_constraints),
                "width": w,
                "height": h,
                "steps": 28 if quality in {"high", "hd"} else 20,
                "cfg_scale": 7.0,
            }

        try:
            if self._client is not None:
                resp = self._client.post(endpoint, json=payload)
                resp.raise_for_status()
                data = resp.json()
            else:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(endpoint, json=payload)
                    resp.raise_for_status()
                    data = resp.json()

            if "images" in data and data["images"]:
                b64_str = data["images"][0].split(",")[-1]
            elif "data" in data and data["data"] and data["data"][0].get("b64_json"):
                b64_str = data["data"][0]["b64_json"]
            else:
                raise ImageGenerationError("Local diffusion server returned no image payload.")

            return ProviderImageOutput(
                image_bytes=base64.b64decode(b64_str),
                image_format="png",
                provider_name=self.name,
                provider_mode=self.mode,
                model=self.model,
            )
        except ImageGenerationError:
            raise
        except Exception as exc:
            raise ImageGenerationError(f"Local diffusion generation failed: {exc}") from exc


class MockImageProvider(ImageProvider):
    """Deterministic raster test provider (for automated tests ONLY — never disguised as live AI)."""

    name = "mock"
    mode = ProviderMode.MOCK
    model = "mock-sketch-v1"

    def generate_image(
        self,
        prompt: ImagePrompt,
        *,
        quality: str = "standard",
        transparent_background: bool = False,
    ) -> ProviderImageOutput:
        w, h = aspect_ratio_to_dimensions(prompt.aspect_ratio, quality)
        mode_str = "RGBA" if transparent_background else "RGB"
        bg = (255, 255, 255, 0) if transparent_background else (252, 250, 244)
        img = Image.new(mode_str, (w, h), bg)
        draw = ImageDraw.Draw(img)

        # Draw a deterministic geometric sketch curve (not a fake AI masterpiece, marked is_mock=True)
        pad_x, pad_y = int(w * 0.1), int(h * 0.15)
        draw.line([(pad_x, h - pad_y), (w - pad_x, h - pad_y)], fill=(45, 55, 72), width=3)
        draw.line([(pad_x, h - pad_y), (pad_x, pad_y)], fill=(45, 55, 72), width=3)
        pts = [
            (
                pad_x + int((w - 2 * pad_x) * (i / 30)),
                pad_y + int((h - 2 * pad_y) * (0.15 + 0.72 * ((i / 30 - 0.62) ** 2) * 2.2)),
            )
            for i in range(31)
        ]
        draw.line(pts, fill=(37, 99, 235), width=5)
        draw.ellipse([pts[6][0] - 12, pts[6][1] - 12, pts[6][0] + 12, pts[6][1] + 12], fill=(220, 38, 38))
        draw.text((pad_x + 12, pad_y), f"[MOCK TEST ASSET] {prompt.subject[:42]}", fill=(100, 116, 139))

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return ProviderImageOutput(
            image_bytes=buf.getvalue(),
            image_format="png",
            provider_name=self.name,
            provider_mode=ProviderMode.MOCK,
            model=self.model,
            is_mock=True,
        )


def get_image_provider(
    settings: InkMindSettings | None = None,
    *,
    provider_override: str | None = None,
    model_override: str | None = None,
) -> ImageProvider:
    """Resolve the active `ImageProvider` safely without ever silently choosing a paid API."""
    cfg = settings or InkMindSettings()
    kind = (provider_override or cfg.image_provider or "none").strip().lower()

    if kind in {"", "none", "null", "off", "disabled"}:
        return NullImageProvider()
    if kind in {"host_llm", "host", "agent", "client_llm", "self"}:
        return HostLLMImageProvider()
    if kind == "openai":
        return OpenAIImageProvider(
            api_key=cfg.image_api_key,
            model=model_override or cfg.image_model or "gpt-image-1",
            base_url=cfg.image_base_url or "https://api.openai.com/v1",
        )
    if kind == "gemini":
        return GeminiImageProvider(
            api_key=cfg.image_api_key,
            model=model_override or cfg.image_model or "gemini-2.5-flash-image",
            base_url=cfg.image_base_url or "https://generativelanguage.googleapis.com/v1beta",
        )
    if kind in {"local_sd", "a1111", "stable_diffusion"}:
        return LocalDiffusionProvider(
            base_url=cfg.image_base_url or "http://127.0.0.1:7860",
            model=model_override or cfg.image_model or "sdxl",
            api_mode="a1111",
        )
    if kind in {"local_flux", "flux", "local_openai"}:
        return LocalDiffusionProvider(
            base_url=cfg.image_base_url or "http://127.0.0.1:8000/v1",
            model=model_override or cfg.image_model or "flux-schnell",
            api_mode="openai_compatible",
        )
    if kind == "mock":
        return MockImageProvider()

    raise ImageGenerationError(
        f"Unknown INKMIND_IMAGE_PROVIDER '{kind}'. "
        "Supported: none, host_llm, openai, gemini, local_sd, local_flux."
    )
