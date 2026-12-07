"""InkMind 2.0 Quality Assurance, Visual QA, and Optional Vision Review."""

from __future__ import annotations

import base64
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

import httpx
import pymupdf as fitz
from PIL import Image

from inkmind.config import InkMindSettings
from inkmind.imaging.qc import validate_image_file
from inkmind.schemas.notebook import ExtractedDocument, Notebook
from inkmind.schemas.quality import (
    IssueCategory,
    IssueSeverity,
    QualityIssue,
    QualityMetrics,
    QualityReport,
)
from inkmind.schemas.visual import ContentDensity


def _check_latex_balance(expr: str) -> bool:
    """Verify balanced curly braces in a LaTeX expression."""
    depth = 0
    escaped = False
    for ch in expr:
        if escaped:
            escaped = False
            continue
        if ch == "\\":
            escaped = True
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth < 0:
                return False
    return depth == 0


_SVG_GEOM_ATTRS = {"x", "y", "x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "width", "height", "d", "points", "viewBox"}
_BAD_FLOAT_RE = re.compile(r"\b(?:NaN|Infinity)\b")
_SCRIPT_STYLE_RE = re.compile(r"<(?:script|style)[^>]*>.*?</(?:script|style)>", re.IGNORECASE | re.DOTALL)
_JINJA_TAG_RE = re.compile(r"\{\{\s*[A-Za-z_][A-Za-z0-9_.| ]*\s*\}\}|\{%\s*(?:if|for|elif|else|endif|endfor|include|set|block)\b")


def _check_svg_xml(svg_text: str) -> tuple[bool, str | None]:
    """Validate SVG well-formedness and ensure non-degenerate numeric geometry."""
    if not svg_text or not svg_text.strip():
        return False, "SVG content is empty."
    try:
        root = ET.fromstring(svg_text.strip())
    except ET.ParseError as exc:
        return False, f"Malformed SVG XML: {exc}"
    if not root.tag.endswith("svg"):
        return False, f"Root element is '{root.tag}', expected <svg>."
    for elem in root.iter():
        for attr, val in elem.attrib.items():
            if attr in _SVG_GEOM_ATTRS and _BAD_FLOAT_RE.search(val):
                return False, f"SVG attribute '{attr}' contains invalid numeric coordinate ({val})."
    if len(list(root)) == 0:
        return False, "SVG has no child graphic elements."
    return True, None


def review_pages_with_vision(
    preview_png_paths: Sequence[Path],
    *,
    settings: InkMindSettings | None = None,
) -> tuple[str, list[str]]:
    """Optional multimodal vision-model QA stage reviewing rendered PNG notebook pages.

    Returns `(status, notes)`. Never fabricates a vision review when no provider is set.
    """
    cfg = settings or InkMindSettings()
    vp = (cfg.vision_provider or "none").strip().lower()
    if vp in {"", "none"} or not cfg.vision_api_key:
        return "skipped_no_vision_provider", [
            "Optional vision-model review skipped: INKMIND_VISION_PROVIDER / INKMIND_VISION_API_KEY not configured."
        ]

    if not preview_png_paths:
        return "skipped_no_previews", ["No rendered PNG previews supplied for vision review."]

    sample_png = Path(preview_png_paths[0])
    if not sample_png.exists():
        return "failed", [f"Preview image missing: {sample_png}"]

    b64 = base64.b64encode(sample_png.read_bytes()).decode("ascii")
    prompt_text = (
        "Critique this handwritten educational notebook page briefly for: text legibility, "
        "clipping or overlapping labels, wasted blank space, and alignment of illustrations with text."
    )
    try:
        if vp == "openai":
            model = cfg.vision_model or "gpt-4o-mini"
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    "https://api.openai.com/v1/chat/completions",
                    headers={"Authorization": f"Bearer {cfg.vision_api_key}", "Content-Type": "application/json"},
                    json={
                        "model": model,
                        "messages": [
                            {
                                "role": "user",
                                "content": [
                                    {"type": "text", "text": prompt_text},
                                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                                ],
                            }
                        ],
                    },
                )
                resp.raise_for_status()
                text = str(resp.json()["choices"][0]["message"]["content"]).strip()
            return "completed", [text]

        if vp == "gemini":
            model = cfg.vision_model or "gemini-2.5-flash"
            with httpx.Client(timeout=45.0) as client:
                resp = client.post(
                    f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": cfg.vision_api_key, "Content-Type": "application/json"},
                    json={
                        "contents": [
                            {
                                "role": "user",
                                "parts": [
                                    {"text": prompt_text},
                                    {"inlineData": {"mimeType": "image/png", "data": b64}},
                                ],
                            }
                        ]
                    },
                )
                resp.raise_for_status()
                parts = resp.json()["candidates"][0]["content"]["parts"]
                text = "".join(p.get("text", "") for p in parts).strip()
            return "completed", [text]

        return "skipped_unsupported_provider", [f"Unsupported vision provider '{vp}'."]
    except Exception as exc:
        return "failed", [f"Vision review request failed: {exc}"]


def validate_notebook(
    notebook: Notebook,
    *,
    source_documents: Sequence[ExtractedDocument] | None = None,
    rendered_pages: Sequence[Any] | None = None,
    rendered_html: str | None = None,
    export_paths: dict[str, Path | list[Path]] | None = None,
    run_vision_review: bool = False,
    settings: InkMindSettings | None = None,
) -> QualityReport:
    """Run comprehensive educational, completeness, visual 2.0 QA, and export integrity checks."""
    issues: list[QualityIssue] = []
    checks_run: list[str] = [
        "educational_accuracy",
        "completeness",
        "visual_quality",
        "visual_qa_v2",
    ]

    concepts = notebook.all_concepts()
    diagrams = notebook.all_diagrams()
    section_count = sum(len(ch.sections) for ch in notebook.chapters)
    formula_count = sum(len(c.formulas) for c in concepts)
    example_count = sum(len(c.examples) for c in concepts)
    source_ref_count = len(notebook.sources) + sum(len(c.source_references) for c in concepts)

    # ------------------------------------------------------------------
    # 1. Educational accuracy checks
    # ------------------------------------------------------------------
    if not notebook.chapters or section_count == 0 or not concepts:
        issues.append(
            QualityIssue(
                severity=IssueSeverity.ERROR,
                category=IssueCategory.COMPLETENESS,
                code="EMPTY_NOTEBOOK",
                message="Notebook contains no chapters, sections, or concepts.",
                suggestion="Add at least one chapter with sections and concepts.",
            )
        )

    overlong_text_blocks: list[str] = []
    for c in concepts:
        if c.name.lower() == c.definition.strip().lower().rstrip("."):
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.WARNING,
                    category=IssueCategory.EDUCATIONAL_ACCURACY,
                    code="CIRCULAR_DEFINITION",
                    message=f"Definition for '{c.name}' merely repeats the concept name.",
                    location=c.name,
                )
            )
        expl_len = len(c.explanation_text())
        if expl_len < 20:
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.WARNING,
                    category=IssueCategory.EDUCATIONAL_ACCURACY,
                    code="THIN_EXPLANATION",
                    message=f"Explanation for '{c.name}' is very short ({expl_len} chars); may not teach independently.",
                    location=c.name,
                )
            )
        elif notebook.content_density == ContentDensity.COMPACT and expl_len > 650:
            overlong_text_blocks.append(c.id)
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.WARNING,
                    category=IssueCategory.VISUAL_QUALITY,
                    code="OVERLONG_COMPACT_TEXT_BLOCK",
                    message=f"Explanation for '{c.name}' ({expl_len} chars) is dense for compact mode.",
                    location=c.name,
                    suggestion="Break into shorter handwritten paragraphs or switch to descriptive density.",
                )
            )

        if c.analogy and not c.analogy.limitations:
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.INFO,
                    category=IssueCategory.EDUCATIONAL_ACCURACY,
                    code="ANALOGY_NO_LIMITATIONS",
                    message=f"Analogy for '{c.name}' has no stated limitations.",
                    location=c.name,
                    suggestion="Note where the analogy diverges from the exact technical mechanism.",
                )
            )
        for f in c.formulas:
            if not _check_latex_balance(f.latex):
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.ERROR,
                        category=IssueCategory.EDUCATIONAL_ACCURACY,
                        code="BROKEN_LATEX_FORMULA",
                        message=f"Unbalanced braces in formula '{f.latex}' under '{c.name}'.",
                        location=c.name,
                    )
                )

    # ------------------------------------------------------------------
    # 2. Completeness & source fidelity checks
    # ------------------------------------------------------------------
    coverage = 1.0
    if source_documents:
        checks_run.append("source_fidelity")
        source_headings: list[str] = []
        for doc in source_documents:
            source_headings.extend(h for h in doc.headings if len(h.strip()) > 3)

        if source_headings:
            nb_text_blob = " ".join(
                [
                    notebook.title,
                    *(c.name + " " + c.definition + " " + c.explanation_text() for c in concepts),
                    *(s.heading for ch in notebook.chapters for s in ch.sections),
                ]
            ).lower()
            matched = 0
            missing_headings: list[str] = []
            for sh in source_headings:
                tokens = [t for t in re.findall(r"[a-z0-9]{3,}", sh.lower()) if t not in {"the", "and", "for", "with", "into"}]
                if not tokens or any(tok in nb_text_blob for tok in tokens):
                    matched += 1
                else:
                    missing_headings.append(sh)
            coverage = matched / len(source_headings)
            if coverage < 0.65:
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.WARNING,
                        category=IssueCategory.COMPLETENESS,
                        code="MISSING_SOURCE_CONCEPTS",
                        message=f"Only {coverage:.0%} of source headings are reflected in the notebook. Missing: {', '.join(missing_headings[:5])}.",
                        suggestion="Ensure important source topics were not omitted.",
                    )
                )

        if source_ref_count == 0:
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.WARNING,
                    category=IssueCategory.COMPLETENESS,
                    code="MISSING_SOURCE_REFERENCES",
                    message="Source documents were supplied, but no source references are attached.",
                    suggestion="Attach page/slide/section citations to concepts and notebook sources.",
                )
            )

    # ------------------------------------------------------------------
    # 3. Visual QA 2.0: Asset relevance, duplicates, resolution, labels, diagrams, pagination
    # ------------------------------------------------------------------
    if notebook.custom_theme and len(notebook.custom_theme.accent_colors) > 3:
        issues.append(
            QualityIssue(
                severity=IssueSeverity.ERROR,
                category=IssueCategory.VISUAL_QUALITY,
                code="TOO_MANY_COLORS",
                message="Custom theme exceeds the maximum of 4 primary ink/accent colors per page.",
            )
        )

    generated_asset_count = 0
    pending_illustration_count = 0
    duplicate_assets: list[str] = []
    seen_hashes: set[str] = set()

    for c in concepts:
        asset = c.generated_asset
        if asset is None:
            continue
        if asset.status in {"generated", "cached", "mocked"}:
            generated_asset_count += 1
            if asset.concept_id and asset.concept_id != c.id:
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.WARNING,
                        category=IssueCategory.VISUAL_QUALITY,
                        code="ASSET_CONCEPT_MISMATCH",
                        message=f"Generated asset '{asset.id}' concept_id '{asset.concept_id}' does not match '{c.id}'.",
                        location=c.name,
                    )
                )
            if asset.file_path:
                ap = Path(asset.file_path)
                ok, qc_warns, chash = validate_image_file(ap, asset.metadata, seen_hashes=seen_hashes)
                if chash and chash in seen_hashes:
                    duplicate_assets.append(asset.id)
                    issues.append(
                        QualityIssue(
                            severity=IssueSeverity.WARNING,
                            category=IssueCategory.VISUAL_QUALITY,
                            code="DUPLICATE_ILLUSTRATION",
                            message=f"Illustration '{asset.id}' duplicates another asset in this notebook.",
                            location=c.name,
                        )
                    )
                if chash:
                    seen_hashes.add(chash)
                if not ok:
                    issues.append(
                        QualityIssue(
                            severity=IssueSeverity.ERROR,
                            category=IssueCategory.VISUAL_QUALITY,
                            code="CORRUPT_GENERATED_ASSET",
                            message=f"Generated illustration for '{c.name}' failed image QC: {'; '.join(qc_warns)}",
                            location=c.name,
                        )
                    )
                elif qc_warns:
                    issues.append(
                        QualityIssue(
                            severity=IssueSeverity.WARNING,
                            category=IssueCategory.VISUAL_QUALITY,
                            code="IMAGE_QC_WARNING",
                            message=f"Illustration QC note for '{c.name}': {'; '.join(qc_warns)}",
                            location=c.name,
                        )
                    )
        elif asset.status in {"pending_no_provider", "awaiting_host_llm_image"}:
            pending_illustration_count += 1
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.INFO,
                    category=IssueCategory.VISUAL_QUALITY,
                    code="PENDING_AI_ILLUSTRATION",
                    message=f"Concept '{c.name}' has a pending AI illustration slot (no server image provider configured).",
                    location=c.name,
                    suggestion=(
                        "Generate an image with the host LLM and attach via `attach_illustration` / "
                        "`pregenerated_image_base64`, or configure INKMIND_IMAGE_PROVIDER."
                    ),
                )
            )

        for lbl in (asset.overlay_labels if asset else []):
            if len(lbl) > 48:
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.WARNING,
                        category=IssueCategory.VISUAL_QUALITY,
                        code="OVERLONG_OVERLAY_LABEL",
                        message=f"Handwritten overlay label '{lbl[:30]}...' on '{c.name}' exceeds 48 chars and risks crowding.",
                        location=c.name,
                    )
                )

    broken_diagrams: list[str] = []
    for diag in diagrams:
        if not diag.svg_content:
            broken_diagrams.append(diag.id)
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.ERROR,
                    category=IssueCategory.VISUAL_QUALITY,
                    code="MISSING_DIAGRAM_SVG",
                    message=f"Diagram '{diag.title}' ({diag.id}) has no rendered SVG content.",
                    location=diag.id,
                )
            )
            continue
        ok, err = _check_svg_xml(diag.svg_content)
        if not ok:
            broken_diagrams.append(diag.id)
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.ERROR,
                    category=IssueCategory.VISUAL_QUALITY,
                    code="BROKEN_DIAGRAM_SVG",
                    message=f"Diagram '{diag.title}' ({diag.id}) is invalid: {err}",
                    location=diag.id,
                )
            )

    overflow_pages: list[int] = []
    empty_pages: list[int] = []
    underutilized_pages: list[int] = []
    disconnected_illustrations: list[str] = []
    rendered_page_count = 0

    if rendered_pages is not None:
        rendered_page_count = len(rendered_pages)
        concept_pages: dict[str, set[int]] = {}
        visual_pages: dict[str, set[int]] = {}

        for p in rendered_pages:
            if isinstance(p, dict):
                pnum = int(p.get("page_number", 0))
                fill_ratio = float(p.get("fill_ratio", 0.5))
                block_count = int(p.get("block_count", 0))
                blocks_list = []
            else:
                pnum = int(getattr(p, "page_number", 0))
                fill_ratio = float(getattr(p, "fill_ratio", 0.5))
                blocks_list = list(getattr(p, "blocks", []))
                block_count = len(blocks_list)

            for blk in blocks_list:
                cid = getattr(blk, "concept_id", None)
                if cid:
                    if blk.kind in {"concept_core", "spread_pair"}:
                        concept_pages.setdefault(cid, set()).add(pnum)
                    if blk.kind in {"visual_plate", "spread_pair"}:
                        visual_pages.setdefault(cid, set()).add(pnum)

            if block_count == 0:
                empty_pages.append(pnum)
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.ERROR,
                        category=IssueCategory.VISUAL_QUALITY,
                        code="EMPTY_RENDERED_PAGE",
                        message=f"Rendered page {pnum} is empty.",
                        location=f"page_{pnum}",
                    )
                )
            if fill_ratio > 1.05:
                overflow_pages.append(pnum)
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.WARNING,
                        category=IssueCategory.VISUAL_QUALITY,
                        code="PAGE_OVERFLOW_RISK",
                        message=f"Page {pnum} estimated fill ratio is {fill_ratio:.2f} (>1.00), risking overflow or crowding.",
                        location=f"page_{pnum}",
                        suggestion="Adjust pagination budget or split dense concepts across pages.",
                    )
                )
            elif (
                notebook.content_density == ContentDensity.COMPACT
                and pnum < rendered_page_count
                and fill_ratio < 0.30
            ):
                underutilized_pages.append(pnum)
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.WARNING,
                        category=IssueCategory.VISUAL_QUALITY,
                        code="UNDERUTILIZED_COMPACT_PAGE",
                        message=f"Compact page {pnum} is only {fill_ratio:.0%} full.",
                        location=f"page_{pnum}",
                    )
                )

        for cid, v_pages in visual_pages.items():
            c_pages = concept_pages.get(cid, set())
            if c_pages and not (v_pages & c_pages):
                disconnected_illustrations.append(cid)
                issues.append(
                    QualityIssue(
                        severity=IssueSeverity.WARNING,
                        category=IssueCategory.VISUAL_QUALITY,
                        code="DISCONNECTED_ILLUSTRATION",
                        message=f"Illustration for '{cid}' sits on page {sorted(v_pages)} while explanation is on {sorted(c_pages)}.",
                        location=cid,
                    )
                )

    if rendered_html is not None:
        html_markup_only = _SCRIPT_STYLE_RE.sub("", rendered_html)
        if _JINJA_TAG_RE.search(html_markup_only):
            issues.append(
                QualityIssue(
                    severity=IssueSeverity.ERROR,
                    category=IssueCategory.VISUAL_QUALITY,
                    code="UNRESOLVED_TEMPLATE_TAG",
                    message="Rendered HTML contains unresolved Jinja template placeholders.",
                )
            )

    # ------------------------------------------------------------------
    # 4. Export integrity checks
    # ------------------------------------------------------------------
    verified_exports: dict[str, bool] = {}
    png_preview_paths: list[Path] = []
    if export_paths:
        checks_run.append("export_integrity")
        for fmt, raw_target in export_paths.items():
            paths: list[Path] = (
                list(raw_target) if isinstance(raw_target, Iterable) and not isinstance(raw_target, (str, Path))
                else [Path(raw_target)]
            )
            fmt_lower = fmt.lower()
            fmt_ok = bool(paths)
            for exp_path in paths:
                if not exp_path.exists() or exp_path.stat().st_size == 0:
                    fmt_ok = False
                    issues.append(
                        QualityIssue(
                            severity=IssueSeverity.ERROR,
                            category=IssueCategory.EXPORT_INTEGRITY,
                            code="MISSING_OR_EMPTY_EXPORT",
                            message=f"Exported {fmt_lower.upper()} file missing or empty: {exp_path}",
                            location=str(exp_path),
                        )
                    )
                    continue

                if fmt_lower == "pdf":
                    try:
                        pdf_doc = fitz.open(str(exp_path))
                        if pdf_doc.page_count == 0:
                            fmt_ok = False
                            issues.append(
                                QualityIssue(
                                    severity=IssueSeverity.ERROR,
                                    category=IssueCategory.EXPORT_INTEGRITY,
                                    code="EMPTY_PDF",
                                    message=f"PDF '{exp_path.name}' has 0 pages.",
                                    location=str(exp_path),
                                )
                            )
                        else:
                            extracted_chars = sum(len(pdf_doc.load_page(i).get_text("text").strip()) for i in range(pdf_doc.page_count))
                            if extracted_chars < 15:
                                fmt_ok = False
                                issues.append(
                                    QualityIssue(
                                        severity=IssueSeverity.ERROR,
                                        category=IssueCategory.EXPORT_INTEGRITY,
                                        code="PDF_NO_EXTRACTABLE_TEXT",
                                        message=f"PDF '{exp_path.name}' yielded almost no extractable text ({extracted_chars} chars).",
                                        location=str(exp_path),
                                    )
                                )
                        pdf_doc.close()
                    except Exception as exc:
                        fmt_ok = False
                        issues.append(
                            QualityIssue(
                                severity=IssueSeverity.ERROR,
                                category=IssueCategory.EXPORT_INTEGRITY,
                                code="CORRUPT_PDF",
                                message=f"Failed to open exported PDF '{exp_path.name}': {exc}",
                                location=str(exp_path),
                            )
                        )

                elif fmt_lower == "png":
                    png_preview_paths.append(exp_path)
                    try:
                        with Image.open(exp_path) as im:
                            im.verify()
                        with Image.open(exp_path) as im:
                            if im.width < 100 or im.height < 100:
                                fmt_ok = False
                                issues.append(
                                    QualityIssue(
                                        severity=IssueSeverity.ERROR,
                                        category=IssueCategory.EXPORT_INTEGRITY,
                                        code="PNG_TOO_SMALL",
                                        message=f"PNG '{exp_path.name}' dimensions look invalid ({im.width}x{im.height}).",
                                        location=str(exp_path),
                                    )
                                )
                            extrema = im.convert("RGB").getextrema()
                            if all(isinstance(pair, tuple) and pair[0] == pair[1] for pair in extrema):
                                fmt_ok = False
                                issues.append(
                                    QualityIssue(
                                        severity=IssueSeverity.ERROR,
                                        category=IssueCategory.EXPORT_INTEGRITY,
                                        code="BLANK_PNG",
                                        message=f"PNG '{exp_path.name}' appears to be a single solid color (blank page).",
                                        location=str(exp_path),
                                    )
                                )
                    except Exception as exc:
                        fmt_ok = False
                        issues.append(
                            QualityIssue(
                                severity=IssueSeverity.ERROR,
                                category=IssueCategory.EXPORT_INTEGRITY,
                                code="CORRUPT_PNG",
                                message=f"Failed to verify PNG '{exp_path.name}': {exc}",
                                location=str(exp_path),
                            )
                        )

                elif fmt_lower == "svg":
                    svg_txt = exp_path.read_text(encoding="utf-8", errors="replace")
                    ok, err = _check_svg_xml(svg_txt)
                    if not ok:
                        fmt_ok = False
                        issues.append(
                            QualityIssue(
                                severity=IssueSeverity.ERROR,
                                category=IssueCategory.EXPORT_INTEGRITY,
                                code="INVALID_SVG_FILE",
                                message=f"SVG file '{exp_path.name}' failed XML validation: {err}",
                                location=str(exp_path),
                            )
                        )

                elif fmt_lower == "html":
                    html_txt = exp_path.read_text(encoding="utf-8", errors="replace")
                    if "<html" not in html_txt.lower() or notebook.title[:20] not in html_txt:
                        fmt_ok = False
                        issues.append(
                            QualityIssue(
                                severity=IssueSeverity.ERROR,
                                category=IssueCategory.EXPORT_INTEGRITY,
                                code="INVALID_HTML",
                                message=f"HTML file '{exp_path.name}' appears incomplete or missing notebook title.",
                                location=str(exp_path),
                            )
                        )

                elif fmt_lower == "markdown":
                    md_txt = exp_path.read_text(encoding="utf-8", errors="replace")
                    if not md_txt.lstrip().startswith("#") or len(md_txt) < 40:
                        fmt_ok = False
                        issues.append(
                            QualityIssue(
                                severity=IssueSeverity.ERROR,
                                category=IssueCategory.EXPORT_INTEGRITY,
                                code="INVALID_MARKDOWN",
                                message=f"Markdown file '{exp_path.name}' is missing expected top-level heading or content.",
                                location=str(exp_path),
                            )
                        )

            verified_exports[fmt_lower] = fmt_ok

    vision_status = "not_run"
    vision_notes: list[str] = []
    if run_vision_review:
        checks_run.append("vision_review")
        vision_status, vision_notes = review_pages_with_vision(png_preview_paths, settings=settings)

    error_count = sum(1 for i in issues if i.severity == IssueSeverity.ERROR)
    warning_count = sum(1 for i in issues if i.severity == IssueSeverity.WARNING)
    score = max(0.0, 100.0 - error_count * 25.0 - warning_count * 6.0)
    passed = error_count == 0

    summary = (
        f"Validation {'PASSED' if passed else 'FAILED'} (score {score:.0f}/100): "
        f"{len(concepts)} concepts, {formula_count} formulas, {len(diagrams)} diagrams, "
        f"{generated_asset_count} raster asset(s), {pending_illustration_count} pending illustration(s); "
        f"{error_count} error(s), {warning_count} warning(s)."
    )

    return QualityReport(
        passed=passed,
        score=score,
        summary=summary,
        checks_run=checks_run,
        metrics=QualityMetrics(
            chapter_count=len(notebook.chapters),
            section_count=section_count,
            concept_count=len(concepts),
            formula_count=formula_count,
            diagram_count=len(diagrams),
            example_count=example_count,
            source_reference_count=source_ref_count,
            source_concept_coverage=round(coverage, 3),
            rendered_page_count=rendered_page_count,
            overflow_pages=overflow_pages,
            empty_pages=empty_pages,
            underutilized_pages=underutilized_pages,
            broken_diagrams=broken_diagrams,
            generated_asset_count=generated_asset_count,
            pending_illustration_count=pending_illustration_count,
            duplicate_assets=duplicate_assets,
            disconnected_illustrations=disconnected_illustrations,
            overlong_text_blocks=overlong_text_blocks,
            vision_review_status=vision_status,
            vision_review_notes=vision_notes,
            verified_exports=verified_exports,
        ),
        issues=issues,
    )
