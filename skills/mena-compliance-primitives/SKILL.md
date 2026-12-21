---
name: mena-compliance-primitives
description: Apply deterministic MENA enterprise data hygiene, PDPL PII redaction (Egypt, Saudi Arabia, UAE national IDs, IBANs, Arabic-Indic numerals), bilingual entity normalization, and compliance readiness checks before indexing or routing enterprise AI data.
---

# MENA Enterprise & PDPL Compliance Primitives Skill

Use deterministic, zero-LLM validators when processing regulated records across Egypt, Saudi Arabia, UAE, and GCC enterprise deployments.

## Mandatory Hygiene Rules

1. **PDPL PII Redaction Before Any LLM Call:**
   - Redact Egyptian 14-digit National IDs (validated by century, birth date, and CAPMAS governorate code), Saudi 10-digit National ID / Iqama (Luhn), UAE 15-digit Emirates ID (`784-...` Luhn), ISO 13616 mod-97 IBANs, and MENA mobile numbers (including Arabic-Indic digits `٠-٩`) using `ai_io_guard.redact_pii`.
2. **Deterministic Normalization & Deduplication:**
   - Normalize Arabic/English entity names, currency units (EGP/SAR/AED), and E.164 phone formats using `mena-domain-primitives` (TypeScript/MCP) before joining ERP or CRM tables.
3. **Strict Evidence Integrity:**
   - Never fabricate or silently guess missing tax identifiers, invoice hashes, or regulatory fields (`ZATCA Phase 2` / `Egypt ETA`). Fail closed with an explicit machine-readable validation error when required fields are absent or malformed.
