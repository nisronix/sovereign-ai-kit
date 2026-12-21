"""Post-processor bridge plugging cleanly on top of Docling, MarkItDown, and pypdf.

Instead of rebuilding a generic PDF-to-Markdown parser, this bridge enforces four
deterministic enterprise layers around any upstream extractor:
1. Pre-parse binary/OOXML/Zip-Bomb/XXE inspection (`ai_io_guard.FileInspector`)
2. Upstream extraction via caller-provided Docling, MarkItDown, pypdf, or raw text
3. Bilingual Arabic/RTL & OCR repair (uses `arabic-pdf-rag` when installed, with a
   clean deterministic stdlib fallback for BiDi/Presentation Forms/NUL cleanup)
4. Offline Global + MENA PDPL PII/secret redaction (`ai_io_guard.PIIRedactor`)
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ai_io_guard import (
    FileInspector,
    FileInspectorConfig,
    PIIConfig,
    PIIRedactor,
    RedactionMode,
    sanitize_null_bytes,
)

# Presentation Forms A/B & ligature normalization fallback when arabic-pdf-rag is optional
_BIDI_CONTROLS = re.compile(r"[\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff]")
_TATWEEL_AND_MULTI_WS = re.compile(r"\u0640+")
_MULTI_SPACES = re.compile(r"[ \t]{2,}")
_MULTI_NEWLINES = re.compile(r"\n{3,}")
_ARABIC_RANGE = re.compile(r"[\u0600-\u06FF\uFB50-\uFDFF\uFE70-\uFEFF]")


def _repair_bilingual_text(raw_text: str) -> tuple[str, bool, str]:
    """Repair NUL bytes, Arabic Presentation Forms, stray BiDi marks, and OCR noise.

    Delegates to ``arabic_pdf_rag`` when installed; otherwise applies a deterministic
    zero-dependency Unicode NFKC + BiDi hygiene pass.
    """
    cleaned_nul = str(sanitize_null_bytes(raw_text))
    has_arabic = bool(_ARABIC_RANGE.search(cleaned_nul))

    try:
        from arabic_pdf_rag import clean_arabic_ocr_text  # type: ignore[import-not-found]

        if has_arabic:
            repaired = str(clean_arabic_ocr_text(cleaned_nul))
            return repaired, True, "arabic-pdf-rag"
    except Exception:
        pass

    # Deterministic stdlib fallback (works offline with zero extra packages)
    text = unicodedata.normalize("NFKC", cleaned_nul)
    text = _BIDI_CONTROLS.sub("", text)
    if has_arabic:
        text = _TATWEEL_AND_MULTI_WS.sub("", text)
    text = _MULTI_SPACES.sub(" ", text)
    text = _MULTI_NEWLINES.sub("\n\n", text).strip()
    return text, has_arabic, "stdlib-nfkc"


def _chunk_markdown(text: str, max_chars: int, overlap: int) -> list[str]:
    if not text:
        return []
    if max_chars <= 0 or len(text) <= max_chars:
        return [text]
    step = max(1, max_chars - max(0, overlap))
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start += step
    return [c for c in chunks if c]


@dataclass(frozen=True)
class BridgeConfig:
    """Configuration for the Sovereign Document Bridge."""

    redact_pii: bool = True
    pii_mode: RedactionMode = "indexed"
    include_ipv4: bool = False
    repair_arabic_rtl: bool = True
    chunk_size: int = 1200
    chunk_overlap: int = 150
    allow_macros: bool = False


@dataclass(frozen=True)
class BridgeResult:
    """Structured output of a guarded document ingestion pass."""

    is_safe: bool
    reason: str | None
    detected_type: str | None
    markdown: str
    chunks: list[str] = field(default_factory=list)
    has_arabic: bool = False
    repair_engine: str = "none"
    pii_redactions: int = 0
    pii_entity_counts: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "is_safe": self.is_safe,
            "reason": self.reason,
            "detected_type": self.detected_type,
            "markdown": self.markdown,
            "chunk_count": len(self.chunks),
            "has_arabic": self.has_arabic,
            "repair_engine": self.repair_engine,
            "pii_redactions": self.pii_redactions,
            "pii_entity_counts": dict(self.pii_entity_counts),
        }


class SovereignDocumentBridge:
    """Wraps Docling, MarkItDown, pypdf, or custom extractors with I/O security + RTL repair."""

    def __init__(self, config: BridgeConfig | None = None) -> None:
        self.config = config or BridgeConfig()
        self._inspector = FileInspector(FileInspectorConfig(allow_macros=self.config.allow_macros))
        self._redactor = PIIRedactor(
            PIIConfig(mode=self.config.pii_mode, include_ipv4=self.config.include_ipv4)
        )

    def post_process_text(
        self,
        raw_text: str,
        *,
        detected_type: str = "text",
    ) -> BridgeResult:
        """Run RTL/OCR cleanup + PII/PDPL redaction + chunking on extracted Markdown/text."""
        if self.config.repair_arabic_rtl:
            repaired, has_arabic, engine = _repair_bilingual_text(raw_text)
        else:
            repaired = str(sanitize_null_bytes(raw_text))
            has_arabic = bool(_ARABIC_RANGE.search(repaired))
            engine = "disabled"

        pii_count = 0
        pii_counts: dict[str, int] = {}
        final_text = repaired
        if self.config.redact_pii:
            pii_res = self._redactor.redact(repaired)
            final_text = pii_res.redacted_text
            pii_count = pii_res.redaction_count
            pii_counts = dict(pii_res.entity_counts)

        chunks = _chunk_markdown(final_text, self.config.chunk_size, self.config.chunk_overlap)
        return BridgeResult(
            is_safe=True,
            reason=None,
            detected_type=detected_type,
            markdown=final_text,
            chunks=chunks,
            has_arabic=has_arabic,
            repair_engine=engine,
            pii_redactions=pii_count,
            pii_entity_counts=pii_counts,
        )

    def process_file(
        self,
        file_path: str | Path,
        *,
        extractor: Callable[[Path], str] | None = None,
    ) -> BridgeResult:
        """Inspect file bytes first, then extract and post-process."""
        path = Path(file_path)
        verdict = self._inspector.inspect_file(path)
        if not verdict.is_safe:
            return BridgeResult(
                is_safe=False,
                reason=verdict.reason,
                detected_type=verdict.detected_type,
                markdown="",
            )

        if extractor is not None:
            raw = extractor(path)
        elif verdict.detected_type in ("txt", "text", "md", "markdown", "json", "csv"):
            raw = path.read_text(encoding="utf-8", errors="replace")
        else:
            raise ValueError(
                f"No extractor provided for binary type {verdict.detected_type!r}. "
                "Pass a Docling/MarkItDown/pypdf adapter or use process_with_docling / process_with_markitdown."
            )

        return self.post_process_text(raw, detected_type=verdict.detected_type or "unknown")

    def process_with_docling(self, file_path: str | Path, converter: Any) -> BridgeResult:
        """Guard a file then run an IBM Docling `DocumentConverter` instance."""

        def _extract(p: Path) -> str:
            res = converter.convert(str(p))
            return str(res.document.export_to_markdown())

        return self.process_file(file_path, extractor=_extract)

    def process_with_markitdown(self, file_path: str | Path, markitdown: Any) -> BridgeResult:
        """Guard a file then run a Microsoft `MarkItDown` instance."""

        def _extract(p: Path) -> str:
            res = markitdown.convert(str(p))
            return str(res.text_content)

        return self.process_file(file_path, extractor=_extract)

    def process_with_pypdf(self, file_path: str | Path, reader_cls: Any) -> BridgeResult:
        """Guard a PDF then extract text using `pypdf.PdfReader`."""

        def _extract(p: Path) -> str:
            reader = reader_cls(str(p))
            pages = [page.extract_text() or "" for page in reader.pages]
            return "\n\n".join(pages)

        return self.process_file(file_path, extractor=_extract)
