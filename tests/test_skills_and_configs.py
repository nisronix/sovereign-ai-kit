"""Validate Agent Skills frontmatter, unified MCP config, and air-gapped Docker Compose."""

from __future__ import annotations

import json
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_all_skills_have_valid_yaml_frontmatter() -> None:
    skills_dir = REPO_ROOT / "skills"
    skill_files = sorted(skills_dir.glob("*/SKILL.md"))
    assert len(skill_files) == 4
    for skill_file in skill_files:
        content = skill_file.read_text(encoding="utf-8")
        assert content.startswith("---\n"), f"Missing frontmatter in {skill_file}"
        parts = content.split("---", 2)
        assert len(parts) == 3
        meta = yaml.safe_load(parts[1])
        assert isinstance(meta, dict)
        assert meta.get("name") == skill_file.parent.name
        assert isinstance(meta.get("description"), str) and len(meta["description"]) > 30


def test_mcp_servers_config_valid() -> None:
    cfg_path = REPO_ROOT / "mcp" / "mcp-servers.json"
    data = json.loads(cfg_path.read_text(encoding="utf-8"))
    servers = data["mcpServers"]
    assert "ai-io-guard" in servers
    assert "arabic-pdf-rag" in servers
    assert "mena-domain-primitives" in servers
    assert len(servers) == 7


def test_docker_compose_enforces_internal_airgapped_network() -> None:
    compose_path = REPO_ROOT / "stack" / "docker-compose.yml"
    data = yaml.safe_load(compose_path.read_text(encoding="utf-8"))
    assert data["networks"]["sovereign_internal"]["internal"] is True
    for svc in ("ollama", "qdrant", "postgres"):
        assert data["services"][svc]["networks"] == ["sovereign_internal"]
