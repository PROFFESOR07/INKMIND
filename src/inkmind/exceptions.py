"""Custom exception hierarchy for InkMind."""

from __future__ import annotations


class InkMindError(Exception):
    """Base exception for all InkMind errors."""


class PathSecurityError(InkMindError):
    """Raised when a requested path violates configured workspace/output sandboxing."""


class DocumentExtractionError(InkMindError):
    """Raised when extracting content from a source document fails."""


class ContentAnalysisError(InkMindError):
    """Raised when analyzing extracted content fails."""


class DiagramGenerationError(InkMindError):
    """Raised when generating or validating a diagram fails."""


class RenderError(InkMindError):
    """Raised when rendering a notebook to HTML, SVG, PDF, PNG, or Markdown fails."""


class ExportError(InkMindError):
    """Raised when exporting rendered notebook artifacts fails."""


class QualityValidationError(InkMindError):
    """Raised when quality validation encounters a fatal error."""


class LLMProviderError(InkMindError):
    """Raised when an optional LLM provider adapter encounters an error."""


class ImageGenerationError(InkMindError):
    """Raised when image prompt creation, provider execution, or image QC fails."""


class HandwritingError(InkMindError):
    """Raised when handwriting synthesis or stroke rendering fails."""
