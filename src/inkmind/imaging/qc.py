"""Image generation quality control: dimensions, format, aspect ratio, transparency, and duplicate detection."""

from __future__ import annotations

import hashlib
import io
from pathlib import Path

from PIL import Image

from inkmind.schemas.visual import AssetMetadata


def _parse_aspect_ratio(ar: str) -> float:
    parts = ar.strip().split(":")
    if len(parts) == 2:
        try:
            w, h = float(parts[0]), float(parts[1])
            if w > 0 and h > 0:
                return w / h
        except ValueError:
            pass
    return 4.0 / 3.0


def validate_image_bytes(
    image_bytes: bytes,
    *,
    expected_aspect_ratio: str = "4:3",
    min_width: int = 256,
    min_height: int = 256,
    seen_hashes: set[str] | None = None,
) -> tuple[bool, int, int, str, bool, list[str], str]:
    """Validate raw image bytes and return `(ok, width, height, fmt, has_alpha, warnings, content_hash)`."""
    warnings: list[str] = []
    if not image_bytes:
        return False, 0, 0, "unknown", False, ["Image payload is empty."], ""

    content_hash = hashlib.md5(image_bytes).hexdigest()
    if seen_hashes is not None and content_hash in seen_hashes:
        warnings.append("Duplicate image bytes detected across concepts.")

    try:
        with Image.open(io.BytesIO(image_bytes)) as im:
            im.verify()
        with Image.open(io.BytesIO(image_bytes)) as im:
            w, h = im.size
            fmt = (im.format or "PNG").lower()
            has_alpha = im.mode in {"RGBA", "LA"} or "transparency" in im.info
            extrema = im.convert("RGB").getextrema()
            is_solid = all(isinstance(pair, tuple) and pair[0] == pair[1] for pair in extrema)
    except Exception as exc:
        return False, 0, 0, "unknown", False, [f"Invalid or corrupt image format: {exc}"], content_hash

    if is_solid:
        warnings.append("Image is a single solid color (blank output).")

    if w < min_width or h < min_height:
        warnings.append(f"Image resolution ({w}x{h}) is below minimum ({min_width}x{min_height}).")

    target_ar = _parse_aspect_ratio(expected_aspect_ratio)
    actual_ar = w / max(1, h)
    if abs(actual_ar - target_ar) / target_ar > 0.35:
        warnings.append(
            f"Image aspect ratio {actual_ar:.2f} deviates significantly from requested '{expected_aspect_ratio}' ({target_ar:.2f})."
        )

    fatal = is_solid or w < 64 or h < 64
    return (not fatal), w, h, fmt, has_alpha, warnings, content_hash


def validate_image_file(
    file_path: Path,
    metadata: AssetMetadata,
    *,
    seen_hashes: set[str] | None = None,
) -> tuple[bool, list[str], str]:
    """Validate an on-disk raster illustration file."""
    if not file_path.exists() or file_path.stat().st_size == 0:
        return False, [f"Asset file missing or empty: {file_path}"], ""
    raw = file_path.read_bytes()
    ok, w, h, fmt, has_alpha, warnings, content_hash = validate_image_bytes(
        raw,
        expected_aspect_ratio=metadata.aspect_ratio,
        seen_hashes=seen_hashes,
    )
    metadata.width = w
    metadata.height = h
    metadata.format = fmt
    metadata.has_transparency = has_alpha
    metadata.qc_passed = ok
    metadata.qc_warnings = warnings
    return ok, warnings, content_hash
