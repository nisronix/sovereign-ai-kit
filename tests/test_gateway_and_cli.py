"""Tests for SovereignSecurityGateway and CLI commands."""

from __future__ import annotations

from pathlib import Path

from sovereign_ai_kit import SovereignSecurityGateway
from sovereign_ai_kit.cli import main


def test_gateway_rbac_sql_and_pii() -> None:
    gw = SovereignSecurityGateway()

    ok = gw.authorize_sql("analyst", "SELECT id, total FROM orders LIMIT 50")
    assert ok.allowed is True
    assert "LIMIT 50" in ok.sanitized_output

    denied_table = gw.authorize_sql("analyst", "SELECT * FROM ledger")
    assert denied_table.allowed is False

    denied_shadow = gw.authorize_sql("admin", "WITH orders AS (SELECT * FROM users) SELECT * FROM orders")
    assert denied_shadow.allowed is False

    denied_role = gw.authorize_sql("guest", "SELECT id FROM orders")
    assert denied_role.allowed is False

    pii = gw.sanitize_prompt("finance", "Wire to IBAN SA0380000000608010167519 for eng@company.com")
    assert pii.allowed is True
    assert pii.metadata["has_pii"] is True
    assert "SA0380000000608010167519" not in pii.sanitized_output


def test_cli_commands_and_skill_installer(tmp_path: Path) -> None:
    dest = tmp_path / "skills_out"
    assert main(["install-skills", "--dest", str(dest)]) == 0
    installed = sorted(p.name for p in dest.iterdir() if p.is_dir())
    assert installed == [
        "airgapped-rag-architecture",
        "bilingual-doc-pipeline",
        "mena-compliance-primitives",
        "sovereign-io-security",
    ]

    assert main(["check-sql", "--role", "analyst", "SELECT id FROM orders"]) == 0
    assert main(["check-sql", "--role", "analyst", "DROP TABLE orders"]) == 2
    assert main(["redact", "--role", "analyst", "Email a@b.com"]) == 0
    assert main(["doctor"]) == 0

    note = tmp_path / "note.txt"
    note.write_text("Clean note for admin@example.com", encoding="utf-8")
    assert main(["check-doc", str(note)]) == 0
