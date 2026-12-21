---
name: airgapped-rag-architecture
description: Design and deploy air-gapped, on-premise enterprise AI and RAG infrastructure using Ollama/vLLM, Qdrant/PostgreSQL pgvector, RBAC authorization, deterministic I/O guardrails, and zero outbound cloud calls. Use for banking, government, defense, healthcare, legal, and industrial on-premise AI deployments.
---

# Air-Gapped Enterprise RAG Architecture Skill

Follow this blueprint when deploying sovereign AI systems where zero bytes of customer or institutional data may leave the local network.

## Core Sovereign Stack

1. **Inference Plane (Offline):**
   - `Ollama` for single-node / workstation / edge servers (4-bit/8-bit quantized models).
   - `vLLM` for multi-user enterprise GPU clusters requiring continuous batching and high throughput.
   - Wrap inference routing with `llm-failover-router` so local replicas fail over cleanly without touching public cloud endpoints.
2. **Storage & Hybrid Retrieval Plane:**
   - `PostgreSQL + pgvector` (or `Qdrant` + Postgres metadata) for hybrid BM25 + dense vector retrieval.
   - Always sanitize OCR strings with `sanitize_null_bytes` before Postgres writes (`\x00` crashes `UTF8` columns).
3. **Security & Governance Plane:**
   - Network isolation: attach database, vector store, and LLM containers to a Docker `internal: true` network with no default internet route.
   - Enforce per-role table/document allowlists (`SovereignSecurityGateway` + `robovai-rbac`) before every query and retrieval call.
   - Log every `PolicyDecision` (role, decision, table list, redaction counts — never raw PII or secrets) to an immutable local audit table.

## Quick Verification Checklist

- Confirm `docker compose -f stack/docker-compose.yml config` validates cleanly.
- Confirm outbound internet access is blocked on the `sovereign_internal` network (`internal: true`).
- Pre-pull model weights on a staging host and transfer via internal registry/volume before disconnecting.
