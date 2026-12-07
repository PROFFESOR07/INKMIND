"""Tests for InkMind 2.0 AI Image Generation Engine (clearly separating mocked vs live tests)."""

from __future__ import annotations

import base64
import io
from pathlib import Path

import fitz
import httpx
from PIL import Image

from inkmind.config import InkMindSettings
from inkmind.exporters import export_notebook
from inkmind.imaging import (
    GeminiImageProvider,
    ImageGenerationManager,
    LocalDiffusionProvider,
    MockImageProvider,
    NullImageProvider,
    OpenAIImageProvider,
    ProviderMode,
    build_concept_image_prompt,
    get_image_provider,
    validate_image_bytes,
)
from inkmind.intelligence import validate_notebook
from inkmind.rendering import render_notebook
from inkmind.schemas import (
    Chapter,
    Concept,
    IllustrationPriority,
    ImagePrompt,
    Notebook,
    Section,
    ThemeName,
    VisualPlacement,
    VisualPlan,
    VisualType,
)


def _sample_png_bytes(w: int = 800, h: int = 600, transparent: bool = False) -> bytes:
    mode = "RGBA" if transparent else "RGB"
    bg = (255, 255, 255, 0) if transparent else (250, 248, 242)
    im = Image.new(mode, (w, h), bg)
    # Draw non-solid features so QC passes
    for x in range(100, w - 100):
        im.putpixel((x, int(h * 0.5)), (37, 99, 235, 255) if transparent else (37, 99, 235))
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    return buf.getvalue()


def test_null_provider_is_default_and_never_fakes_images(tmp_path: Path) -> None:
    settings = InkMindSettings(workspace_roots=[tmp_path], output_dir=tmp_path, image_provider="none")
    provider = get_image_provider(settings)
    assert isinstance(provider, NullImageProvider)
    assert provider.mode == ProviderMode.NONE

    concept = Concept(
        name="Gradient Descent",
        definition="Iterative optimization moving opposite the gradient.",
        explanation="Steps downhill toward a minimum.",
        visual_plan=VisualPlan(
            priority=IllustrationPriority.ESSENTIAL,
            visual_type=VisualType.GENERATED_ILLUSTRATION,
            subject="Ball rolling down a curved loss landscape",
            labels=["Loss", "Parameters", "Minimum"],
            annotations=["Direction of descent"],
        ),
    )
    mgr = ImageGenerationManager(provider=provider, settings=settings)
    asset = mgr.generate_for_concept(concept)
    assert asset.status == "pending_no_provider"
    assert asset.file_path is None
    assert asset.metadata.qc_passed is False
    assert "No AI image generation provider" in (asset.metadata.error or "")


def test_prompt_builder_creates_concept_specific_prompts() -> None:
    concept = Concept(
        name="Transformer",
        definition="Electromagnetic machine coupling two windings through core flux.",
        explanation="Alternating flux induces secondary voltage.",
    )
    plan = VisualPlan(
        priority=IllustrationPriority.ESSENTIAL,
        visual_type=VisualType.GENERATED_ILLUSTRATION,
        subject="Cutaway transformer core with primary and secondary windings",
        labels=["Np", "Ns", "Flux"],
    )
    prompt = build_concept_image_prompt(concept, plan, theme=ThemeName.ENGINEERING_JOURNAL, subject_domain="Electrical Engineering")
    text = prompt.to_provider_prompt()
    assert "ferromagnetic core" in text
    assert "unlabelled" in text.lower()
    assert "stock-photo" in text.lower()


def test_image_qc_detects_solid_blank_and_duplicates() -> None:
    solid_buf = io.BytesIO()
    Image.new("RGB", (512, 512), (255, 255, 255)).save(solid_buf, format="PNG")
    ok_solid, _, _, _, _, warns_solid, _ = validate_image_bytes(solid_buf.getvalue())
    assert not ok_solid
    assert any("solid" in w.lower() for w in warns_solid)

    good = _sample_png_bytes(800, 600, transparent=True)
    seen: set[str] = set()
    ok1, w, h, fmt, has_alpha, warns1, h1 = validate_image_bytes(good, expected_aspect_ratio="4:3", seen_hashes=seen)
    assert ok1 and w == 800 and h == 600 and fmt == "png" and has_alpha is True and not warns1
    seen.add(h1)

    _, _, _, _, _, warns2, _ = validate_image_bytes(good, expected_aspect_ratio="4:3", seen_hashes=seen)
    assert any("Duplicate" in w for w in warns2)


def test_mocked_http_provider_adapters_openai_gemini_local() -> None:
    sample_b64 = base64.b64encode(_sample_png_bytes(896, 672)).decode("ascii")
    prompt = ImagePrompt(
        subject="Ball rolling down a curved loss valley",
        educational_objective="Show iterative downhill steps",
        visual_elements=["curved valley", "ball", "arrows"],
    )

    # 1. Mocked OpenAI HTTP adapter
    oa_transport = httpx.MockTransport(
        lambda req: httpx.Response(200, json={"data": [{"b64_json": sample_b64}]})
    )
    oa_provider = OpenAIImageProvider(api_key="test-key", client=httpx.Client(transport=oa_transport))
    oa_out = oa_provider.generate_image(prompt, transparent_background=True)
    assert oa_out.provider_name == "openai" and oa_out.provider_mode == ProviderMode.EXTERNAL_PAID
    assert len(oa_out.image_bytes) > 100

    # 2. Mocked Gemini HTTP adapter
    gm_transport = httpx.MockTransport(
        lambda req: httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "image/png", "data": sample_b64}}]}}]},
        )
    )
    gm_provider = GeminiImageProvider(api_key="test-key", client=httpx.Client(transport=gm_transport))
    gm_out = gm_provider.generate_image(prompt)
    assert gm_out.provider_name == "gemini" and gm_out.provider_mode == ProviderMode.EXTERNAL_PAID

    # 3. Mocked Local Stable Diffusion (A1111) HTTP adapter
    sd_transport = httpx.MockTransport(
        lambda req: httpx.Response(200, json={"images": [sample_b64]})
    )
    sd_provider = LocalDiffusionProvider(base_url="http://127.0.0.1:7860", client=httpx.Client(transport=sd_transport))
    sd_out = sd_provider.generate_image(prompt)
    assert sd_out.provider_name == "local_diffusion" and sd_out.provider_mode == ProviderMode.LOCAL


def test_mock_provider_cache_and_full_raster_embedding_export(tmp_path: Path) -> None:
    """Tests caching + embedding actual raster PNGs + handwritten overlays across PDF/PNG/HTML/SVG/MD."""
    settings = InkMindSettings(
        workspace_roots=[tmp_path],
        output_dir=tmp_path / "out",
        image_cache_dir=tmp_path / "cache",
    )
    nb = Notebook(
        id="mock_raster_nb",
        title="Gradient Descent (Mock Raster Test)",
        subject="Machine Learning",
        theme=ThemeName.ACADEMIC_SKETCHBOOK,
        chapters=[
            Chapter(
                title="Descent Mechanics",
                sections=[
                    Section(
                        heading="Loss Valley",
                        concepts=[
                            Concept(
                                name="Gradient Descent",
                                definition="Iterative minimization stepping opposite the gradient.",
                                explanation="Steps downhill smoothly until slope vanishes.",
                                visual_plan=VisualPlan(
                                    priority=IllustrationPriority.ESSENTIAL,
                                    visual_type=VisualType.GENERATED_ILLUSTRATION,
                                    subject="Ball rolling down a curved loss valley",
                                    labels=["Loss J(θ)", "Parameters θ", "Minimum"],
                                    annotations=["Direction of descent"],
                                    placement=VisualPlacement.BESIDE_EXPLANATION,
                                ),
                            )
                        ],
                    )
                ],
            )
        ],
    )

    mgr = ImageGenerationManager(provider=MockImageProvider(), settings=settings)
    st1 = mgr.populate_notebook_illustrations(nb, enabled=True)
    assert st1["generated"] == 1
    c = nb.all_concepts()[0]
    assert c.generated_asset is not None
    assert c.generated_asset.status == "mocked"
    assert c.generated_asset.metadata.is_mock is True

    # Second run hits disk cache
    c2 = c.model_copy(update={"generated_asset": None})
    cached_asset = mgr.generate_for_concept(c2, notebook=nb)
    assert cached_asset.status == "cached"
    assert cached_asset.metadata.cached is True

    bundle = render_notebook(nb, embed_html_assets=True)
    exports = export_notebook(bundle, output_dir=tmp_path / "out", base_name="gd_mock", settings=settings)

    # Verify PDF contains embedded image and text
    pdf_doc = fitz.open(str(exports["pdf"]))
    assert pdf_doc.page_count >= 1
    assert any(len(pdf_doc.load_page(i).get_images()) >= 1 for i in range(pdf_doc.page_count))
    pdf_doc.close()

    # Verify SVG contains embedded raster <image> alongside editable <text>
    svg_text = Path(exports["svg"][0]).read_text(encoding="utf-8")
    assert "<image " in svg_text and "data:image/png;base64," in svg_text

    # Verify HTML & preserved original asset file in assets/
    assert "data:image/png;base64," in Path(exports["html"]).read_text(encoding="utf-8")
    assert (tmp_path / "out" / "assets").exists()

    report = validate_notebook(
        bundle.notebook,
        rendered_pages=bundle.pages,
        rendered_html=bundle.interactive_html,
        export_paths=exports,
    )
    assert report.passed, report.issues
    assert report.metrics.generated_asset_count == 1


def test_host_llm_provider_and_base64_pregenerated_image(tmp_path: Path) -> None:
    import base64

    settings = InkMindSettings(
        workspace_roots=[tmp_path],
        output_dir=tmp_path / "out",
        image_provider="host_llm",
        image_cache_dir=tmp_path / "cache",
    )
    provider = get_image_provider(settings)
    assert provider.name == "host_llm"
    assert provider.is_configured is False

    mgr = ImageGenerationManager(provider=provider, settings=settings)

    # Without attached image -> explicitly awaits host LLM native image
    concept_pending = Concept(
        name="Cellular Respiration",
        definition="Conversion of glucose into ATP.",
        explanation="Occurs in glycolysis and mitochondria.",
        visual_plan=VisualPlan(
            priority=IllustrationPriority.ESSENTIAL,
            visual_type=VisualType.GENERATED_ILLUSTRATION,
            subject="Mitochondrion inner cristae cross-section",
            labels=["Cristae", "Matrix"],
        ),
    )
    pending_asset = mgr.generate_for_concept(concept_pending)
    assert pending_asset.status == "awaiting_host_llm_image"
    assert pending_asset.file_path is None

    # With data URI generated natively by the host LLM -> QC validated & cached
    data_uri = f"data:image/png;base64,{base64.b64encode(_sample_png_bytes(480, 360)).decode('ascii')}"
    concept_attached = Concept(
        name="Cellular Respiration",
        definition="Conversion of glucose into ATP.",
        explanation="Occurs in glycolysis and mitochondria.",
        visual_plan=VisualPlan(
            priority=IllustrationPriority.ESSENTIAL,
            visual_type=VisualType.GENERATED_ILLUSTRATION,
            subject="Mitochondrion inner cristae cross-section",
            labels=["Cristae", "Matrix"],
            pregenerated_image_base64=data_uri,
        ),
    )
    attached = mgr.generate_for_concept(concept_attached)
    assert attached.status == "generated"
    assert attached.metadata.provider == "host_llm"
    assert attached.metadata.provider_mode == "pregenerated"
    assert attached.file_path is not None and Path(attached.file_path).exists()

