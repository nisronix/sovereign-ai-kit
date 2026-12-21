"""CLI for Nisronix Sovereign AI Kit."""

from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import sys
from pathlib import Path

from .doc_bridge import SovereignDocumentBridge
from .gateway import SovereignSecurityGateway

_HARNESS_DEFAULT_PATHS = {
    "claude": Path.home() / ".claude" / "skills",
    "codex": Path.home() / ".codex" / "skills",
    "gemini": Path.home() / ".gemini" / "skills",
    "antigravity": Path.home() / ".gemini" / "config" / "skills",
    "cursor": Path.home() / ".cursor" / "skills",
}


def _find_skills_dir() -> Path:
    # Support both source checkout and editable installs
    repo_root = Path(__file__).resolve().parents[2]
    candidate = repo_root / "skills"
    if candidate.is_dir():
        return candidate
    raise FileNotFoundError(f"Could not locate skills directory at {candidate}")


def _cmd_install_skills(target: str, dest: str | None) -> int:
    src_root = _find_skills_dir()
    out_dir = Path(dest) if dest else _HARNESS_DEFAULT_PATHS[target]
    out_dir.mkdir(parents=True, exist_ok=True)
    installed: list[str] = []
    for skill_dir in sorted(p for p in src_root.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
        target_dir = out_dir / skill_dir.name
        if target_dir.exists():
            shutil.rmtree(target_dir)
        shutil.copytree(skill_dir, target_dir)
        installed.append(skill_dir.name)
    print(json.dumps({"target_dir": str(out_dir), "installed_skills": installed}, indent=2))
    return 0


def _cmd_doctor() -> int:
    packages = [
        "ai_io_guard",
        "arabic_pdf_rag",
        "arabic_docx_healer",
        "prompt_shield_guard",
        "robovai_rbac",
        "llm_failover_router",
        "docling",
        "markitdown",
        "pypdf",
    ]
    status = {pkg: (importlib.util.find_spec(pkg) is not None) for pkg in packages}
    print(json.dumps({"installed_modules": status}, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="sovereign-ai-kit",
        description="Sovereign Air-Gapped Enterprise AI Starter CLI (Skills, Doc Bridge, SQL/PII Guard).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_inst = sub.add_parser("install-skills", help="Install Nisronix Agent Skills into a coding harness")
    p_inst.add_argument("--harness", choices=sorted(_HARNESS_DEFAULT_PATHS.keys()), default="claude")
    p_inst.add_argument("--dest", default=None, help="Explicit destination directory override")

    p_sql = sub.add_parser("check-sql", help="Authorize a Text-to-SQL query under RBAC policy")
    p_sql.add_argument("--role", default="analyst")
    p_sql.add_argument("sql")

    p_pii = sub.add_parser("redact", help="Redact secrets and Global + MENA PDPL PII offline")
    p_pii.add_argument("--role", default="analyst")
    p_pii.add_argument("text")

    p_doc = sub.add_parser("check-doc", help="Inspect and post-process a text/markdown file")
    p_doc.add_argument("path")

    sub.add_parser("doctor", help="Inspect which Sovereign AI and upstream document engines are installed")

    args = parser.parse_args(argv)

    if args.command == "install-skills":
        return _cmd_install_skills(args.harness, args.dest)

    if args.command == "doctor":
        return _cmd_doctor()

    if args.command == "check-sql":
        dec = SovereignSecurityGateway().authorize_sql(args.role, args.sql)
        print(json.dumps(dec.to_dict(), ensure_ascii=False, indent=2))
        return 0 if dec.allowed else 2

    if args.command == "redact":
        dec = SovereignSecurityGateway().sanitize_prompt(args.role, args.text)
        print(json.dumps(dec.to_dict(), ensure_ascii=False, indent=2))
        return 0 if dec.allowed else 2

    if args.command == "check-doc":
        res = SovereignDocumentBridge().process_file(args.path)
        print(json.dumps(res.to_dict(), ensure_ascii=False, indent=2))
        return 0 if res.is_safe else 2

    return 1


if __name__ == "__main__":
    sys.exit(main())
