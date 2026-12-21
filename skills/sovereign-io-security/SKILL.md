---
name: sovereign-io-security
description: Enforce deterministic, zero-dependency I/O security guardrails for enterprise AI agents and RAG systems (Text-to-SQL RBAC firewall, magic-byte/OOXML/Zip-Bomb/XXE upload inspection, offline Global + MENA PDPL PII/secret redaction, path containment, and ReDoS defense). Use whenever an AI app executes LLM-generated SQL, accepts user documents, or processes sensitive enterprise records.
---

# Sovereign I/O Security Skill

Never trust system prompts to enforce data access boundaries. Enforce deterministic, offline code-level guards at every I/O edge using `ai-io-guard` and `sovereign-ai-kit`.

## 1. Text-to-SQL Read-Only Firewall (RBAC + Anti-Shadowing)

```python
from sovereign_ai_kit import SovereignSecurityGateway

gw = SovereignSecurityGateway()
decision = gw.authorize_sql("analyst", llm_generated_sql)
if not decision.allowed:
    raise PermissionError(decision.reason)
# Execute decision.sanitized_output only
```

- Blocks stacked queries, DDL/DML, `UNION`, `RECURSIVE` CTEs, system schemas (`pg_catalog`, `information_schema`), CTE shadowing of protected tables, and scientific/expression `LIMIT` bypasses (`LIMIT 1e6`, `LIMIT 1+99999`).

## 2. Pre-Parse Upload Inspection (Before Docling / MarkItDown / OCR)

```python
from ai_io_guard import FileInspector

verdict = FileInspector().inspect_file(upload_path)
if not verdict.is_safe:
    raise ValueError(f"Blocked untrusted upload: {verdict.reason}")
```

- Verifies binary magic headers, streams archive decompression for Zip-Bomb ratio checks, blocks `../` Zip-Slip, blocks OOXML VBA macros (`vbaProject.bin`), blocks external `.rels` links (`TargetMode="External"`), and blocks XML `DOCTYPE`/`ENTITY` (XXE).

## 3. Offline Secret & PII / PDPL Redaction

```python
from ai_io_guard import redact_pii

clean = redact_pii(raw_text, mode="indexed")
```

- Deterministically masks API keys, JWTs, ISO/IEC 7812 Luhn payment cards, ISO 13616 mod-97 IBANs, US SSNs, emails, phones, and MENA PDPL IDs (Egypt 14-digit, Saudi 10-digit ID/Iqama, UAE 784 Emirates ID, including Arabic-Indic digits `٠-٩`).
