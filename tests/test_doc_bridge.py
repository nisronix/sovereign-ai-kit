"""Tests for SovereignDocumentBridge (Docling / MarkItDown / pypdf post-processor)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from sovereign_ai_kit import BridgeConfig, SovereignDocumentBridge


class _FakeDoclingConverter:
    def convert(self, path: str) -> object:
        return SimpleNamespace(
            document=SimpleNamespace(
                export_to_markdown=lambda: (
                    "Contract Summary\x00\n\n"
                    "الـعـمـيـل: شركة النصر | الرقم القومي ٢٩٨٠٥١٥٠١٠١٢٣٤ | "
                    "Email: legal@company.org | IBAN SA0380000000608010167519"
                )
            )
        )


class _FakeMarkItDown:
    def convert(self, path: str) -> object:
        return SimpleNamespace(
            text_content="Invoice report for contact ops@example.com and token sk-proj-1234567890abcdefghij"
        )


class _FakePdfReader:
    def __init__(self, path: str) -> None:
        self.pages = [
            SimpleNamespace(extract_text=lambda: "Page 1 \u200fبيانات سرية 29805150101234"),
            SimpleNamespace(extract_text=lambda: "Page 2 clean summary"),
        ]


def test_blocks_malicious_executable_spoofed_as_pdf(tmp_path: Path) -> None:
    evil = tmp_path / "invoice.pdf"
    evil.write_bytes(b"MZ\x90\x00\x03\x00fake_pe_binary")
    bridge = SovereignDocumentBridge()
    res = bridge.process_with_docling(evil, _FakeDoclingConverter())
    assert res.is_safe is False
    assert res.markdown == ""


def test_docling_adapter_repairs_arabic_and_redacts_pii(tmp_path: Path) -> None:
    pdf = tmp_path / "contract.pdf"
    pdf.write_bytes(b"%PDF-1.7\n1 0 obj\n<<>>\nendobj\n%%EOF")
    bridge = SovereignDocumentBridge(BridgeConfig(redact_pii=True, pii_mode="indexed"))
    res = bridge.process_with_docling(pdf, _FakeDoclingConverter())

    assert res.is_safe is True
    assert res.detected_type == "pdf"
    assert res.has_arabic is True
    assert "\x00" not in res.markdown
    assert "ـ" not in res.markdown
    assert "٢٩٨٠٥١٥٠١٠١٢٣٤" not in res.markdown
    assert "SA0380000000608010167519" not in res.markdown
    assert "legal@company.org" not in res.markdown
    assert res.pii_entity_counts["EGYPT_NATIONAL_ID"] == 1
    assert res.pii_entity_counts["IBAN"] == 1
    assert res.pii_entity_counts["EMAIL"] == 1
    assert len(res.chunks) == 1


def test_markitdown_and_pypdf_adapters(tmp_path: Path) -> None:
    pdf = tmp_path / "brief.pdf"
    pdf.write_bytes(b"%PDF-1.7\n%%EOF")
    bridge = SovereignDocumentBridge()

    md_res = bridge.process_with_markitdown(pdf, _FakeMarkItDown())
    assert md_res.is_safe is True
    assert "sk-proj-" not in md_res.markdown
    assert md_res.pii_entity_counts["API_KEY"] == 1

    pypdf_res = bridge.process_with_pypdf(pdf, _FakePdfReader)
    assert pypdf_res.is_safe is True
    assert pypdf_res.has_arabic is True
    assert "29805150101234" not in pypdf_res.markdown
    assert "Page 2 clean summary" in pypdf_res.markdown
