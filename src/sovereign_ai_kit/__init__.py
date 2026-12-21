"""Nisronix Sovereign AI Kit: Air-Gapped I/O Security, Docling/MarkItDown Bridge, and Governance."""

from __future__ import annotations

from .doc_bridge import BridgeConfig, BridgeResult, SovereignDocumentBridge
from .gateway import PolicyDecision, SovereignPolicy, SovereignSecurityGateway

__version__ = "0.1.0"

__all__ = [
    "__version__",
    "BridgeConfig",
    "BridgeResult",
    "PolicyDecision",
    "SovereignDocumentBridge",
    "SovereignPolicy",
    "SovereignSecurityGateway",
]
