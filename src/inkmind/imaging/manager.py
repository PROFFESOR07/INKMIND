"""High-level ImageGenerationManager: caching, retries, QC, limits, and transparent status reporting."""

from __future__ import annotations

import base64
import binascii
import hashlib
import logging
import time
from typing import Any

from inkmind.config import InkMindSettings, validate_path_within_roots
from inkmind.exceptions import ImageGenerationError
from inkmind.imaging.base import ImageProvider, ProviderMode
from inkmind.imaging.cache import ImageAssetCache
from inkmind.imaging.prompt_builder import build_concept_image_prompt
from inkmind.imaging.providers import HostLLMImageProvider, NullImageProvider, get_image_provider
from inkmind.imaging.qc import validate_image_bytes, validate_image_file
from inkmind.schemas.concept import Concept
from inkmind.schemas.notebook import Notebook
from inkmind.schemas.visual import (
    AssetMetadata,
    GeneratedAsset,
    IllustrationPriority,
    ImagePrompt,
    VisualPlan,
    VisualType,
)

logger = logging.getLogger("inkmind.imaging.manager")


_MAX_HOST_IMAGE_BYTES = 12 * 1024 * 1024


def decode_base64_image_payload(raw_payload: str) -> bytes:
    """Decode raw base64 or a `data:image/...;base64,...` URI with strict size bounds."""
    text = raw_payload.strip()
    if text.lower().startswith("data:"):
        header, _, b64_part = text.partition(",")
        if ";base64" not in header.lower() or not b64_part:
            raise ImageGenerationError("Invalid data URI for pregenerated image; expected `;base64,<payload>`.")
        text = b64_part.strip()

    try:
        decoded = base64.b64decode(text, validate=True)
    except (binascii.Error, ValueError) as exc:
        raise ImageGenerationError(f"Invalid base64 image payload: {exc}") from exc

    if not decoded:
        raise ImageGenerationError("Decoded base64 image payload is empty.")
    if len(decoded) > _MAX_HOST_IMAGE_BYTES:
        raise ImageGenerationError(
            f"Decoded host image exceeds {_MAX_HOST_IMAGE_BYTES // (1024 * 1024)} MiB safety limit."
        )
    return decoded


class ImageGenerationManager:
    """Coordinates concept-specific illustration generation, caching, validation, and status reporting."""

    def __init__(
        self,
        *,
        provider: ImageProvider | None = None,
        settings: InkMindSettings | None = None,
    ) -> None:
        self.settings = settings or InkMindSettings()
        self.provider = provider or get_image_provider(self.settings)
        self.cache = ImageAssetCache(self.settings.image_cache_dir)

    def generate_for_concept(
        self,
        concept: Concept,
        *,
        notebook: Notebook | None = None,
        quality: str | None = None,
        transparent_background: bool = False,
        seen_hashes: set[str] | None = None,
    ) -> GeneratedAsset:
        """Generate or resolve a raster illustration for a single `Concept`."""
        plan = concept.visual_plan
        if plan is None or plan.visual_type != VisualType.GENERATED_ILLUSTRATION:
            raise ImageGenerationError(
                f"Concept '{concept.name}' does not have a `generated_illustration` visual_plan."
            )

        theme = notebook.theme if notebook else self.settings.default_theme
        from inkmind.schemas.notebook import ThemeName

        theme_enum = theme if isinstance(theme, ThemeName) else ThemeName(str(theme))
        subject_domain = notebook.subject if notebook else ""

        prompt = build_concept_image_prompt(
            concept,
            plan,
            theme=theme_enum,
            subject_domain=subject_domain,
        )
        plan.image_prompt = prompt
        eff_quality = quality or self.settings.image_quality

        # 1. Support explicitly supplied pre-generated raster illustration
        if plan.pregenerated_asset_path:
            safe_asset = validate_path_within_roots(
                plan.pregenerated_asset_path,
                self.settings.allowed_read_roots(),
                must_exist=True,
            )
            meta = AssetMetadata(
                provider="pregenerated",
                provider_mode="pregenerated",
                aspect_ratio=plan.aspect_ratio,
            )
            ok, qc_warnings, content_hash = validate_image_file(safe_asset, meta, seen_hashes=seen_hashes)
            if seen_hashes is not None and content_hash:
                seen_hashes.add(content_hash)
            return GeneratedAsset(
                id=f"asset_{concept.id}",
                concept_id=concept.id,
                concept_name=concept.name,
                file_path=str(safe_asset),
                prompt_used=prompt.to_provider_prompt(),
                status="generated" if ok else "failed",
                metadata=meta,
                overlay_labels=list(plan.labels),
                overlay_annotations=list(plan.annotations),
                placement=plan.placement,
                aspect_ratio=plan.aspect_ratio,
            )

        # 1b. Support host-LLM supplied base64 / data-URI raster illustration (remote MCP without API key)
        if plan.pregenerated_image_base64:
            raw_bytes = decode_base64_image_payload(plan.pregenerated_image_base64)
            return self.store_host_image_bytes(
                raw_bytes,
                concept=concept,
                plan=plan,
                prompt=prompt,
                seen_hashes=seen_hashes,
            )

        # 2. Check disk cache if enabled and a provider (or reuse) is active
        cache_key = self.cache.compute_key(
            prompt,
            provider=self.provider.name,
            model=self.provider.model,
            quality=eff_quality,
        )
        if self.settings.image_reuse_existing:
            cached = self.cache.lookup(cache_key)
            if cached is not None:
                cached_path, cached_meta = cached
                ok, qc_warnings, content_hash = validate_image_file(
                    cached_path, cached_meta, seen_hashes=seen_hashes
                )
                if ok:
                    if seen_hashes is not None and content_hash:
                        seen_hashes.add(content_hash)
                    return GeneratedAsset(
                        id=f"asset_{concept.id}",
                        concept_id=concept.id,
                        concept_name=concept.name,
                        file_path=str(cached_path),
                        prompt_used=prompt.to_provider_prompt(),
                        status="cached",
                        metadata=cached_meta,
                        overlay_labels=list(plan.labels),
                        overlay_annotations=list(plan.annotations),
                        placement=plan.placement,
                        aspect_ratio=plan.aspect_ratio,
                    )

        # 3. Handle unconfigured / host-LLM delegated provider cleanly (NEVER pretend an image was generated!)
        if isinstance(self.provider, (NullImageProvider, HostLLMImageProvider)) or not self.provider.is_configured:
            if isinstance(self.provider, HostLLMImageProvider):
                status = "awaiting_host_llm_image"
                reason = (
                    "Host LLM image delegation active (INKMIND_IMAGE_PROVIDER=host_llm). "
                    "Generate an unlabelled illustration using your own native image tool for the compiled prompt, "
                    "then attach it via `attach_illustration` or `pregenerated_image_base64` / `pregenerated_asset_path`."
                )
            elif isinstance(self.provider, NullImageProvider):
                status = "pending_no_provider"
                reason = (
                    "No AI image generation provider is configured (INKMIND_IMAGE_PROVIDER=none). "
                    "Either ask your host LLM (ChatGPT/Claude/Gemini) to generate and attach an illustration via "
                    "`attach_illustration`, or configure INKMIND_IMAGE_PROVIDER (openai/gemini/local_sd/local_flux)."
                )
            else:
                status = "pending_no_provider"
                reason = f"Provider '{self.provider.name}' is missing required credentials or endpoint configuration."
            return GeneratedAsset(
                id=f"asset_{concept.id}",
                concept_id=concept.id,
                concept_name=concept.name,
                file_path=None,
                prompt_used=prompt.to_provider_prompt(),
                status=status,
                metadata=AssetMetadata(
                    provider=self.provider.name,
                    provider_mode=self.provider.mode.value,
                    model=self.provider.model,
                    prompt_hash=cache_key,
                    aspect_ratio=plan.aspect_ratio,
                    qc_passed=False,
                    error=reason,
                ),
                overlay_labels=list(plan.labels),
                overlay_annotations=list(plan.annotations),
                placement=plan.placement,
                aspect_ratio=plan.aspect_ratio,
            )

        # 4. Call configured provider with retry budget + QC validation
        last_err: str | None = None
        attempts = max(1, 1 + self.settings.image_max_retries)
        for attempt in range(1, attempts + 1):
            t0 = time.monotonic()
            try:
                out = self.provider.generate_image(
                    prompt,
                    quality=eff_quality,
                    transparent_background=transparent_background,
                )
                elapsed_ms = int((time.monotonic() - t0) * 1000)
                ok, w, h, fmt, has_alpha, qc_warnings, content_hash = validate_image_bytes(
                    out.image_bytes,
                    expected_aspect_ratio=plan.aspect_ratio,
                    seen_hashes=seen_hashes,
                )
                meta = AssetMetadata(
                    provider=out.provider_name,
                    provider_mode=out.provider_mode.value,
                    model=out.model,
                    prompt_hash=cache_key,
                    width=w,
                    height=h,
                    format=fmt,
                    aspect_ratio=plan.aspect_ratio,
                    has_transparency=has_alpha,
                    cached=False,
                    generation_time_ms=elapsed_ms,
                    is_mock=out.is_mock,
                    qc_passed=ok,
                    qc_warnings=qc_warnings,
                )
                if not ok:
                    last_err = "; ".join(qc_warnings)
                    logger.warning("Image QC failed on attempt %s/%s: %s", attempt, attempts, last_err)
                    continue

                if seen_hashes is not None and content_hash:
                    seen_hashes.add(content_hash)

                stored_path = self.cache.store(cache_key, out.image_bytes, meta, ext=fmt)
                return GeneratedAsset(
                    id=f"asset_{concept.id}",
                    concept_id=concept.id,
                    concept_name=concept.name,
                    file_path=str(stored_path),
                    prompt_used=prompt.to_provider_prompt(),
                    status="mocked" if out.is_mock else "generated",
                    metadata=meta,
                    overlay_labels=list(plan.labels),
                    overlay_annotations=list(plan.annotations),
                    placement=plan.placement,
                    aspect_ratio=plan.aspect_ratio,
                )
            except Exception as exc:
                last_err = str(exc)
                logger.warning("Image generation attempt %s/%s failed: %s", attempt, attempts, last_err)

        return GeneratedAsset(
            id=f"asset_{concept.id}",
            concept_id=concept.id,
            concept_name=concept.name,
            file_path=None,
            prompt_used=prompt.to_provider_prompt(),
            status="failed",
            metadata=AssetMetadata(
                provider=self.provider.name,
                provider_mode=self.provider.mode.value,
                model=self.provider.model,
                prompt_hash=cache_key,
                aspect_ratio=plan.aspect_ratio,
                qc_passed=False,
                error=last_err or "Image generation failed after retries.",
            ),
            overlay_labels=list(plan.labels),
            overlay_annotations=list(plan.annotations),
            placement=plan.placement,
            aspect_ratio=plan.aspect_ratio,
        )

    def store_host_image_bytes(
        self,
        raw_bytes: bytes,
        *,
        concept: Concept,
        plan: VisualPlan,
        prompt: ImagePrompt,
        seen_hashes: set[str] | None = None,
    ) -> GeneratedAsset:
        """Validate, cache, and return a `GeneratedAsset` for a host-LLM supplied image."""
        ok, w, h, fmt, has_alpha, qc_warnings, content_hash = validate_image_bytes(
            raw_bytes,
            expected_aspect_ratio=plan.aspect_ratio,
            seen_hashes=seen_hashes,
        )
        img_hash = hashlib.sha256(raw_bytes).hexdigest()[:24]
        meta = AssetMetadata(
            provider="host_llm",
            provider_mode="pregenerated",
            model="host-native",
            prompt_hash=img_hash,
            width=w,
            height=h,
            format=fmt,
            aspect_ratio=plan.aspect_ratio,
            has_transparency=has_alpha,
            cached=False,
            is_mock=False,
            qc_passed=ok,
            qc_warnings=qc_warnings,
            error=None if ok else "; ".join(qc_warnings),
        )
        if not ok:
            return GeneratedAsset(
                id=f"asset_{concept.id}",
                concept_id=concept.id,
                concept_name=concept.name,
                file_path=None,
                prompt_used=prompt.to_provider_prompt(),
                status="failed",
                metadata=meta,
                overlay_labels=list(plan.labels),
                overlay_annotations=list(plan.annotations),
                placement=plan.placement,
                aspect_ratio=plan.aspect_ratio,
            )

        if seen_hashes is not None and content_hash:
            seen_hashes.add(content_hash)

        stored_path = self.cache.store(f"host_{img_hash[:18]}", raw_bytes, meta, ext=fmt)
        return GeneratedAsset(
            id=f"asset_{concept.id}",
            concept_id=concept.id,
            concept_name=concept.name,
            file_path=str(stored_path),
            prompt_used=prompt.to_provider_prompt(),
            status="generated",
            metadata=meta,
            overlay_labels=list(plan.labels),
            overlay_annotations=list(plan.annotations),
            placement=plan.placement,
            aspect_ratio=plan.aspect_ratio,
        )

    def populate_notebook_illustrations(
        self,
        notebook: Notebook,
        *,
        enabled: bool = True,
        quality: str | None = None,
    ) -> dict[str, Any]:
        """Process visual plans across a notebook, honoring priority order and cost caps."""
        if not enabled:
            status_report = {
                "enabled": False,
                "provider": "none",
                "provider_mode": ProviderMode.NONE.value,
                "generated": 0,
                "pending": 0,
                "failed": 0,
                "warnings": ["Image generation disabled by caller."],
            }
            notebook.image_generation_status = status_report
            return status_report

        concepts = notebook.all_concepts()
        # Prioritize essential before helpful before optional
        priority_rank = {
            IllustrationPriority.ESSENTIAL: 0,
            IllustrationPriority.HELPFUL: 1,
            IllustrationPriority.OPTIONAL: 2,
            IllustrationPriority.NONE: 3,
        }
        candidates = [
            c
            for c in concepts
            if c.visual_plan is not None
            and c.visual_plan.visual_type == VisualType.GENERATED_ILLUSTRATION
            and c.visual_plan.priority != IllustrationPriority.NONE
        ]
        candidates.sort(key=lambda c: priority_rank.get(c.visual_plan.priority, 3) if c.visual_plan else 3)

        seen_hashes: set[str] = set()
        generated_count = 0
        pending_count = 0
        failed_count = 0
        warnings: list[str] = []

        for idx, concept in enumerate(candidates):
            if idx >= self.settings.image_max_per_notebook and not (
                concept.visual_plan
                and (concept.visual_plan.pregenerated_asset_path or concept.visual_plan.pregenerated_image_base64)
            ):
                warnings.append(
                    f"Skipped image generation for '{concept.name}' due to max_per_notebook={self.settings.image_max_per_notebook} limit."
                )
                pending_count += 1
                continue

            asset = self.generate_for_concept(
                concept,
                notebook=notebook,
                quality=quality,
                seen_hashes=seen_hashes,
            )
            concept.generated_asset = asset
            if asset.status in {"generated", "cached", "mocked"}:
                generated_count += 1
            elif asset.status in {"pending_no_provider", "awaiting_host_llm_image"}:
                pending_count += 1
                if asset.metadata.error and asset.metadata.error not in warnings:
                    warnings.append(asset.metadata.error)
            else:
                failed_count += 1
                if asset.metadata.error:
                    warnings.append(f"[{concept.name}] {asset.metadata.error}")

        status_report = {
            "enabled": True,
            "provider": self.provider.name,
            "provider_mode": self.provider.mode.value,
            "model": self.provider.model,
            "generated": generated_count,
            "pending": pending_count,
            "failed": failed_count,
            "warnings": warnings,
        }
        notebook.image_generation_status = status_report
        return status_report
