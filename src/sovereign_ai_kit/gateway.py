"""Sovereign Security Gateway enforcing deterministic RBAC + I/O + PII guardrails offline."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ai_io_guard import PIIConfig, PIIRedactor, RedactionMode, SQLGuard


@dataclass(frozen=True)
class SovereignPolicy:
    """Zero-trust policy for an air-gapped enterprise AI deployment."""

    role_table_allowlist: dict[str, frozenset[str]] = field(
        default_factory=lambda: {
            "analyst": frozenset({"orders", "invoices", "products"}),
            "finance": frozenset({"orders", "invoices", "ledger"}),
            "admin": frozenset({"orders", "invoices", "products", "ledger", "audit_logs"}),
        }
    )
    protected_tables: frozenset[str] = frozenset({"users", "credentials", "api_keys", "salaries"})
    max_sql_limit: int = 500
    pii_mode: RedactionMode = "indexed"
    include_ipv4: bool = False


@dataclass(frozen=True)
class PolicyDecision:
    """Deterministic audit verdict emitted by the Sovereign Gateway."""

    allowed: bool
    role: str
    reason: str | None = None
    sanitized_output: str = ""
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed": self.allowed,
            "role": self.role,
            "reason": self.reason,
            "sanitized_output": self.sanitized_output,
            "metadata": dict(self.metadata),
        }


class SovereignSecurityGateway:
    """Deterministic air-gapped policy engine combining RBAC table scope, SQLGuard, and PIIRedactor."""

    def __init__(self, policy: SovereignPolicy | None = None) -> None:
        self.policy = policy or SovereignPolicy()
        self._redactor = PIIRedactor(
            PIIConfig(mode=self.policy.pii_mode, include_ipv4=self.policy.include_ipv4)
        )

    def authorize_sql(self, role: str, sql: str) -> PolicyDecision:
        allowed_tables = self.policy.role_table_allowlist.get(role)
        if not allowed_tables:
            return PolicyDecision(
                allowed=False,
                role=role,
                reason=f"Unknown or unauthorized role: {role!r}",
            )

        guard = SQLGuard(
            allowed_tables=allowed_tables,
            protected_tables=self.policy.protected_tables,
            max_limit=self.policy.max_sql_limit,
        )
        verdict = guard.validate(sql)
        if not verdict.is_safe:
            return PolicyDecision(
                allowed=False,
                role=role,
                reason=verdict.reason,
                metadata={"referenced_tables": list(verdict.referenced_tables)},
            )
        return PolicyDecision(
            allowed=True,
            role=role,
            sanitized_output=verdict.sanitized_sql,
            metadata={"referenced_tables": list(verdict.referenced_tables)},
        )

    def sanitize_prompt(self, role: str, prompt_text: str) -> PolicyDecision:
        if role not in self.policy.role_table_allowlist:
            return PolicyDecision(
                allowed=False,
                role=role,
                reason=f"Unknown or unauthorized role: {role!r}",
            )
        res = self._redactor.redact(prompt_text)
        return PolicyDecision(
            allowed=True,
            role=role,
            sanitized_output=res.redacted_text,
            metadata={
                "has_pii": res.has_pii,
                "redaction_count": res.redaction_count,
                "entity_counts": dict(res.entity_counts),
            },
        )


def create_fastapi_app(policy: SovereignPolicy | None = None) -> Any:
    """Build an optional FastAPI HTTP gateway for Docker / Air-Gapped deployments."""
    from fastapi import FastAPI, HTTPException  # type: ignore[import-not-found]
    from pydantic import BaseModel  # type: ignore[import-not-found]

    gateway = SovereignSecurityGateway(policy)
    app = FastAPI(title="Nisronix Sovereign AI Gateway", version="0.1.0")

    class SQLRequest(BaseModel):
        role: str
        sql: str

    class PromptRequest(BaseModel):
        role: str
        text: str

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok", "mode": "air-gapped-sovereign"}

    @app.post("/v1/guard/sql")
    def guard_sql(req: SQLRequest) -> dict[str, Any]:
        decision = gateway.authorize_sql(req.role, req.sql)
        if not decision.allowed:
            raise HTTPException(status_code=403, detail=decision.to_dict())
        return decision.to_dict()

    @app.post("/v1/guard/pii")
    def guard_pii(req: PromptRequest) -> dict[str, Any]:
        decision = gateway.sanitize_prompt(req.role, req.text)
        if not decision.allowed:
            raise HTTPException(status_code=403, detail=decision.to_dict())
        return decision.to_dict()

    return app
