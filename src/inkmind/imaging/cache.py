"""Content-addressed disk cache for generated educational illustrations."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from inkmind.schemas.visual import AssetMetadata, ImagePrompt


class ImageAssetCache:
    """Deterministic local disk cache preventing duplicate image generation API calls."""

    def __init__(self, cache_dir: Path) -> None:
        self.cache_dir = cache_dir.resolve()

    @staticmethod
    def compute_key(
        prompt: ImagePrompt,
        *,
        provider: str,
        model: str,
        quality: str,
    ) -> str:
        payload = json.dumps(
            {
                "prompt": prompt.to_provider_prompt(),
                "style": prompt.style,
                "aspect_ratio": prompt.aspect_ratio,
                "provider": provider,
                "model": model,
                "quality": quality,
            },
            sort_keys=True,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:24]

    def lookup(self, key: str) -> tuple[Path, AssetMetadata] | None:
        img_path = self.cache_dir / f"{key}.png"
        meta_path = self.cache_dir / f"{key}.json"
        if img_path.exists() and img_path.stat().st_size > 0 and meta_path.exists():
            try:
                meta = AssetMetadata.model_validate_json(meta_path.read_text(encoding="utf-8"))
                meta.cached = True
                return img_path, meta
            except Exception:
                return None
        return None

    def store(self, key: str, image_bytes: bytes, metadata: AssetMetadata, ext: str = "png") -> Path:
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        img_path = self.cache_dir / f"{key}.{ext.lower()}"
        meta_path = self.cache_dir / f"{key}.json"
        img_path.write_bytes(image_bytes)
        meta_path.write_text(metadata.model_dump_json(indent=2), encoding="utf-8")
        return img_path
