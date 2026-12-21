---
name: bilingual-doc-pipeline
description: Plug a deterministic security and Arabic/RTL post-processor layer on top of IBM Docling, Microsoft MarkItDown, or pypdf for bilingual enterprise documents (PDF, DOCX, scanned OCR). Use whenever upstream parsers produce broken Arabic ligatures, reversed RTL tables, OCR NUL bytes, or unredacted PII in Markdown RAG pipelines.
---

# Bilingual Document Post-Processor Skill (Docling / MarkItDown / pypdf)

Do not build a generic file-to-Markdown parser from scratch. Keep `Docling`, `MarkItDown`, or `pypdf` for broad format extraction, and wrap them with `SovereignDocumentBridge` from `sovereign-ai-kit`.

## Four-Stage Pipeline

```text
Untrusted File -> FileInspector (Magic/OOXML/XXE) -> Docling/MarkItDown/pypdf -> Arabic RTL/OCR Repair -> PII/PDPL Redactor -> RAG Chunks
```

## Drop-In Integration

```python
from sovereign_ai_kit import BridgeConfig, SovereignDocumentBridge

bridge = SovereignDocumentBridge(
    BridgeConfig(redact_pii=True, pii_mode="indexed", repair_arabic_rtl=True, chunk_size=1200)
)

# With Microsoft MarkItDown:
# result = bridge.process_with_markitdown("contract.pdf", MarkItDown())

# With IBM Docling:
# result = bridge.process_with_docling("contract.pdf", DocumentConverter())

# With pypdf:
# result = bridge.process_with_pypdf("contract.pdf", PdfReader)
```

## DOCX ECMA-376 Repair Rule

When generating or fixing Arabic/bilingual `.docx` deliverables for enterprise clients, use `arabic-docx-healer` so `<w:bidi/>`, `<w:rtl/>`, `<w:bidiVisual/>` (tables), and `<w:cs/>` complex-script font attributes are written cleanly in OOXML instead of relying on fragile visual text reversal.
