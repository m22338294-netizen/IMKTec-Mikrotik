"""Testes do motor de diagnostico usando datasets demo locais."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
# Adiciona a raiz do projeto ao import path para permitir execucao simples via pytest.
sys.path.insert(0, str(ROOT))

from backend.app.analyzers.diagnosis_engine import DiagnosisEngine
from backend.app.models.domain import DeviceSnapshot


def load_fixture(name: str) -> DeviceSnapshot:
    """Carrega um snapshot demo diretamente do disco."""
    path = ROOT / "data" / "demo" / f"{name}.json"
    return DeviceSnapshot.model_validate(json.loads(path.read_text(encoding="utf-8")))


def test_broken_office_detects_required_diagnostics() -> None:
    """Valida se o cenario quebrado dispara os diagnosticos minimos do MVP."""
    analysis = DiagnosisEngine().analyze(load_fixture("broken_office"))
    codes = {issue.code for issue in analysis.diagnostics}

    expected = {
        "WAN_NO_IP",
        "DEFAULT_ROUTE_MISSING",
        "DNS_NO_RESPONSE",
        "NAT_MISSING",
        "DHCP_GATEWAY_INCOHERENT",
        "DHCP_POOL_INCONSISTENT",
        "BRIDGE_WITHOUT_PORTS",
        "VLAN_NOT_ASSOCIATED",
        "WAN_LAN_INVERTED",
        "FIREWALL_BLOCKING_TRAFFIC",
    }

    assert expected.issubset(codes)


def test_no_dns_branch_flags_missing_dns() -> None:
    """Valida o caso em que ha conectividade IP, mas nao existe DNS configurado."""
    analysis = DiagnosisEngine().analyze(load_fixture("no_dns_branch"))
    codes = {issue.code for issue in analysis.diagnostics}

    assert "DNS_MISSING" in codes
    assert "DNS_NO_RESPONSE" not in codes


def test_healthy_after_fix_has_no_critical_diagnostics() -> None:
    """Valida se o cenario saudavel nao gera alarmes de alta severidade."""
    analysis = DiagnosisEngine().analyze(load_fixture("healthy_after_fix"))

    assert analysis.stats.critical == 0
    assert analysis.stats.high == 0
