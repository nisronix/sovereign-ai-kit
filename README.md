# Sovereign AI Kit

[![CI](https://github.com/nisronix/sovereign-ai-kit/actions/workflows/ci.yml/badge.svg)](https://github.com/nisronix/sovereign-ai-kit/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Air-Gapped Ready](https://img.shields.io/badge/deploy-air--gapped-0a7ea4.svg)](#3-air-gapped-docker-starter)

Production open-source starter kit for **sovereign, air-gapped enterprise AI deployments**. Combines deterministic I/O security guardrails, a drop-in post-processor bridge for **IBM Docling**, **Microsoft MarkItDown**, and **pypdf**, an offline Docker Compose stack (`Ollama` + `Qdrant` + `PostgreSQL pgvector`), ready-to-install **Agent Skills (`SKILL.md`)**, and a unified **MCP** configuration.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="./assets/architecture-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="./assets/architecture-light.svg">
  <img alt="Nisronix Sovereign AI Kit Architecture" src="./assets/architecture-light.svg" width="100%">
</picture>

## Why this kit exists

Regulated organizations (banks, government agencies, healthcare providers, legal teams, and industrial plants) cannot send sensitive databases or contracts to public LLM APIs, and cannot rely on system prompts for security. `sovereign-ai-kit` gives engineering teams four building blocks that run 100% offline:

1. **Deterministic Data-Boundary Firewall (`ai-io-guard`)**
   - **Text-to-SQL RBAC Guard:** Stateful SQL tokenizer enforcing per-role table allowlists, protected-table anti-shadowing, and strict `LIMIT` clamping (`41.5 µs` median latency).
   - **Upload Inspection:** Magic-byte verification, streaming Zip-Bomb ratio checks, Zip-Slip blocking, OOXML macro blocking, external `.rels` link blocking, and XML XXE/DOCTYPE blocking.
   - **Offline Global + MENA PDPL PII Redactor:** Redacts API keys, JWTs, Luhn-valid payment cards, ISO 13616 mod-97 IBANs, US SSNs, emails, phones, and Egyptian/Saudi/UAE national IDs (including Arabic-Indic digits `٠-٩`) without calling an LLM.
2. **Drop-In Document Bridge for `Docling`, `MarkItDown`, and `pypdf`**
   - Keeps upstream parsers for broad format coverage while adding pre-parse security inspection, Arabic/RTL & OCR hygiene (`arabic-pdf-rag`), NUL-byte stripping for PostgreSQL, and offline PII redaction before RAG chunking.
3. **Air-Gapped Docker Starter (`stack/docker-compose.yml`)**
   - Isolated `sovereign_internal` network (`internal: true`, zero internet egress) running `Ollama`, `Qdrant`, `pgvector/pgvector:pg16`, and the FastAPI Sovereign Gateway.
4. **4 Production Agent Skills (`skills/`) + Unified MCP (`mcp/mcp-servers.json`)**
   - Install directly into Claude Code, Codex, Gemini CLI, DeepSeek Harness, Cursor, or Antigravity with one command.

---

## 1. Quick start (Python & CLI)

```bash
git clone https://github.com/nisronix/sovereign-ai-kit.git
cd sovereign-ai-kit
pip install -e ".[dev]"

# Verify installed components
sovereign-ai-kit doctor

# Authorize an LLM-generated SQL query under RBAC
sovereign-ai-kit check-sql --role analyst "SELECT id, total FROM orders LIMIT 50"

# Redact secrets & Global/MENA PDPL PII offline
sovereign-ai-kit redact --role finance "Wire to SA0380000000608010167519 for legal@company.org"
```

### Drop-in post-processor on top of Docling, MarkItDown, or pypdf

```python
from sovereign_ai_kit import BridgeConfig, SovereignDocumentBridge

bridge = SovereignDocumentBridge(BridgeConfig(redact_pii=True, pii_mode="indexed"))

# Plug in IBM Docling:
# result = bridge.process_with_docling("contract.pdf", DocumentConverter())

# Plug in Microsoft MarkItDown:
# result = bridge.process_with_markitdown("contract.pdf", MarkItDown())

# Plug in pypdf:
# result = bridge.process_with_pypdf("contract.pdf", PdfReader)
```

---

## 2. Install Agent Skills & MCP Servers

Install all 4 `SKILL.md` playbooks into your coding agent harness:

```bash
sovereign-ai-kit install-skills --harness claude       # or: codex | gemini | cursor | antigravity
```

| Skill | Purpose |
|---|---|
| `sovereign-io-security` | Deterministic Text-to-SQL, OOXML/XXE upload inspection, and offline PII/PDPL redaction |
| `airgapped-rag-architecture` | Zero-egress Ollama/vLLM + Qdrant/pgvector + RBAC deployment checklist |
| `bilingual-doc-pipeline` | Wrapping Docling/MarkItDown/pypdf with RTL, OCR, and ECMA-376 DOCX repair |
| `mena-compliance-primitives` | MENA national ID validation, PDPL hygiene, and fail-closed compliance rules |

For MCP clients, copy [`mcp/mcp-servers.json`](mcp/mcp-servers.json) into your client configuration to connect all 7 published Nisronix MCP servers (`ai-io-guard`, `arabic-pdf-rag`, `arabic-docx-healer`, `prompt-shield-guard`, `robovai-rbac`, `llm-failover-router`, and `mena-domain-primitives`).

---

## 3. Air-Gapped Docker Starter

```bash
cp stack/.env.example stack/.env
# Edit stack/.env and set a strong POSTGRES_PASSWORD
docker compose -f stack/docker-compose.yml up -d
```

`ollama`, `qdrant`, and `postgres` attach only to `sovereign_internal` (`internal: true`), preventing outbound cloud traffic. Only `sovereign-gateway` listens on `127.0.0.1:8080`.

---

## Ecosystem packages wrapped by this kit

| Package | Registry | Role |
|---|---|---|
| [`ai-io-guard`](https://pypi.org/project/ai-io-guard/) | PyPI | Deterministic SQL, file/OOXML/XXE, PII/PDPL, path, and ReDoS firewall |
| [`prompt-shield-guard`](https://pypi.org/project/prompt-shield-guard/) | PyPI | Prompt-injection screening middleware |
| [`robovai-rbac`](https://pypi.org/project/robovai-rbac/) | PyPI | Dynamic role-based access control |
| [`llm-failover-router`](https://pypi.org/project/llm-failover-router/) | PyPI | Resilient local/multi-provider LLM fallback routing |
| [`arabic-pdf-rag`](https://pypi.org/project/arabic-pdf-rag/) | PyPI | Arabic RTL normalization, OCR cleaning, and table chunking |
| [`arabic-docx-healer`](https://pypi.org/project/arabic-docx-healer/) | PyPI | ECMA-376 OOXML RTL/BiDi table and font repair |
| [`mena-domain-primitives`](https://www.npmjs.com/package/mena-domain-primitives) | npm | TypeScript/MCP MENA entity dedup, currency, and phone primitives |

---

## Enterprise edition & support

Maintained by **Nisronix** ([nisronix.com](https://nisronix.com)) · Lead author: [Mohamed Shaban](https://github.com/m0shaban).
For compiled air-gapped enterprise deployments (**Nisronix Core**), custom RBAC/RLS hardening, or on-premise RAG engineering, contact `m.shaban@nisronix.com`.
