"""Testes da comparacao estrutural entre snapshots."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Adiciona a raiz do projeto ao import path para permitir execucao simples via pytest.
sys.path.insert(0, str(ROOT))

from backend.app.models.domain import DeviceSnapshot
from backend.app.services.comparison_service import ComparisonService


def load_fixture(name: str) -> DeviceSnapshot:
    """Carrega um snapshot demo diretamente do disco."""
    path = ROOT / "data" / "demo" / f"{name}.json"
    return DeviceSnapshot.model_validate(json.loads(path.read_text(encoding="utf-8")))


def test_comparison_detects_structural_changes_between_broken_and_healthy() -> None:
    """Valida se a comparacao percebe diferencas relevantes entre antes e depois."""
    base = load_fixture("broken_office")
    target = load_fixture("healthy_after_fix")

    comparison = ComparisonService().compare(base, target)
    categories = {change.category for change in comparison.changes}

    assert comparison.changes
    assert {"routes", "nat_rules", "bridge_ports", "firewall_rules", "dhcp_servers"} <= categories
