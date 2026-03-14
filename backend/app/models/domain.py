"""Modelos centrais do dominio do assistente.

Este arquivo descreve a lingua franca interna do projeto:

- como um snapshot de MikroTik e representado
- como um diagnostico e estruturado
- como sessoes, comparacoes e relatorios sao armazenados
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from uuid import uuid4

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    """Retorna a data/hora atual em UTC para padronizar persistencia."""
    return datetime.now(timezone.utc)


def new_id() -> str:
    """Gera um identificador unico para entidades persistidas localmente."""
    return str(uuid4())


class ConnectionMode(str, Enum):
    """Define se a origem dos dados vem de demo local ou dispositivo real."""

    DEMO = "demo"
    DEVICE = "device"


class SessionStatus(str, Enum):
    """Estados resumidos da sessao de troubleshooting."""

    READY = "ready"
    ERROR = "error"
    NEEDS_RECONNECT = "needs_reconnect"


class Severity(str, Enum):
    """Niveis de severidade usados nos diagnosticos encontrados."""

    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ChangeRisk(str, Enum):
    """Nivel de risco percebido em uma mudanca entre snapshots."""

    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# Informacoes basicas sobre datasets demo disponiveis no modo offline.
class DemoDatasetInfo(BaseModel):
    """Metadados usados pelo frontend para apresentar datasets demo."""

    name: str
    label: str
    description: str
    recommended_for: str | None = None


# Informacoes gerais do equipamento e do sistema operacional RouterOS.
class SystemInfo(BaseModel):
    """Identificacao e saude basica do equipamento."""

    identity: str = "MikroTik"
    board_name: str | None = None
    model: str | None = None
    serial_number: str | None = None
    version: str | None = None
    uptime: str | None = None
    architecture_name: str | None = None
    cpu_load: int | None = None
    free_memory: int | None = None
    total_memory: int | None = None
    platform: str | None = None


# Estado de uma interface logica ou fisica.
class InterfaceState(BaseModel):
    """Representa uma interface retornada pelo RouterOS."""

    id: str | None = None
    name: str
    type: str | None = None
    running: bool = False
    disabled: bool = False
    default_name: str | None = None
    mac_address: str | None = None
    mtu: int | None = None
    actual_mtu: int | None = None
    comment: str | None = None


class InterfaceListMembership(BaseModel):
    """Relaciona uma interface a uma interface list do RouterOS."""

    list_name: str
    interface: str


class BridgeState(BaseModel):
    """Estado de uma bridge do RouterOS."""

    name: str
    protocol_mode: str | None = None
    vlan_filtering: bool = False
    disabled: bool = False
    comment: str | None = None


class BridgePort(BaseModel):
    """Relaciona uma interface fisica/logica a uma bridge."""

    bridge: str
    interface: str
    pvid: int | None = None
    disabled: bool = False


class BridgeVlanEntry(BaseModel):
    """Representa uma linha de /interface bridge vlan."""

    bridge: str
    vlan_ids: list[int] = Field(default_factory=list)
    tagged: list[str] = Field(default_factory=list)
    untagged: list[str] = Field(default_factory=list)
    disabled: bool = False


class VlanState(BaseModel):
    """Representa uma interface VLAN logica."""

    name: str
    vlan_id: int
    interface: str
    disabled: bool = False
    comment: str | None = None


class IpAddressState(BaseModel):
    """Representa um endereco IP atribuido a uma interface."""

    address: str
    interface: str
    network: str | None = None
    disabled: bool = False


class RouteEntry(BaseModel):
    """Representa uma rota da tabela do roteador."""

    dst_address: str
    gateway: str | None = None
    active: bool = False
    disabled: bool = False
    dynamic: bool = False
    distance: int | None = None
    routing_table: str | None = None
    comment: str | None = None


class DhcpServerState(BaseModel):
    """Estado do servidor DHCP local do MikroTik."""

    name: str
    interface: str
    address_pool: str | None = None
    lease_time: str | None = None
    authoritative: str | None = None
    disabled: bool = False


class DhcpNetworkState(BaseModel):
    """Configuracao de gateway e DNS anunciada por um DHCP server."""

    address: str
    gateway: str | None = None
    dns_servers: list[str] = Field(default_factory=list)
    comment: str | None = None


class DhcpPoolState(BaseModel):
    """Faixa de enderecos distribuida por DHCP."""

    name: str
    ranges: list[str] = Field(default_factory=list)
    next_pool: str | None = None
    disabled: bool = False


class DhcpClientState(BaseModel):
    """Cliente DHCP usado tipicamente na borda WAN."""

    interface: str
    status: str | None = None
    address: str | None = None
    gateway: str | None = None
    use_peer_dns: bool = False
    disabled: bool = False


class PppoeClientState(BaseModel):
    """Cliente PPPoE presente no roteador."""

    name: str
    interface: str
    running: bool = False
    connected: bool = False
    disabled: bool = False
    service_name: str | None = None


class DnsState(BaseModel):
    """Configuracao e saude do resolvedor DNS do roteador."""

    servers: list[str] = Field(default_factory=list)
    dynamic_servers: list[str] = Field(default_factory=list)
    allow_remote_requests: bool = False
    cache_size: str | None = None
    health: str | None = None
    last_error: str | None = None


class NatRuleState(BaseModel):
    """Regra de NAT relevante para o troubleshooting."""

    chain: str
    action: str
    out_interface: str | None = None
    out_interface_list: str | None = None
    in_interface: str | None = None
    src_address: str | None = None
    dst_address: str | None = None
    comment: str | None = None
    disabled: bool = False


class FirewallRuleState(BaseModel):
    """Regra de firewall relevante para o troubleshooting."""

    chain: str
    action: str
    protocol: str | None = None
    src_address: str | None = None
    dst_address: str | None = None
    src_port: str | None = None
    dst_port: str | None = None
    in_interface: str | None = None
    out_interface: str | None = None
    in_interface_list: str | None = None
    out_interface_list: str | None = None
    connection_state: str | None = None
    comment: str | None = None
    disabled: bool = False


class ConnectivityCheck(BaseModel):
    """Resultado de um teste basico de conectividade feito pelo conector."""

    check_type: str
    target: str
    success: bool
    detail: str | None = None
    latency_ms: float | None = None


# Snapshot completo de um roteador em um instante especifico.
class DeviceSnapshot(BaseModel):
    """Fotografia logica do estado do roteador em um momento do atendimento."""

    snapshot_id: str = Field(default_factory=new_id)
    captured_at: datetime = Field(default_factory=utc_now)
    source_mode: ConnectionMode
    source_name: str | None = None
    system: SystemInfo
    interfaces: list[InterfaceState] = Field(default_factory=list)
    interface_lists: list[InterfaceListMembership] = Field(default_factory=list)
    bridges: list[BridgeState] = Field(default_factory=list)
    bridge_ports: list[BridgePort] = Field(default_factory=list)
    bridge_vlans: list[BridgeVlanEntry] = Field(default_factory=list)
    vlans: list[VlanState] = Field(default_factory=list)
    ip_addresses: list[IpAddressState] = Field(default_factory=list)
    routes: list[RouteEntry] = Field(default_factory=list)
    dhcp_servers: list[DhcpServerState] = Field(default_factory=list)
    dhcp_networks: list[DhcpNetworkState] = Field(default_factory=list)
    dhcp_pools: list[DhcpPoolState] = Field(default_factory=list)
    dhcp_clients: list[DhcpClientState] = Field(default_factory=list)
    pppoe_clients: list[PppoeClientState] = Field(default_factory=list)
    dns: DnsState = Field(default_factory=DnsState)
    nat_rules: list[NatRuleState] = Field(default_factory=list)
    firewall_rules: list[FirewallRuleState] = Field(default_factory=list)
    connectivity_checks: list[ConnectivityCheck] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class DiagnosticIssue(BaseModel):
    """Diagnostico explicavel produzido pelo motor de analise."""

    issue_id: str = Field(default_factory=new_id)
    code: str
    title: str
    severity: Severity
    technical_explanation: str
    simple_explanation: str
    probable_impact: str
    suggested_steps: list[str] = Field(default_factory=list)
    evidence: list[str] = Field(default_factory=list)
    affected_items: list[str] = Field(default_factory=list)


class AnalysisStats(BaseModel):
    """Contadores agregados para facilitar leitura rapida da analise."""

    total: int = 0
    critical: int = 0
    high: int = 0
    medium: int = 0
    low: int = 0
    info: int = 0


class AnalysisResult(BaseModel):
    """Resultado completo do motor de diagnostico para um snapshot."""

    analysis_id: str = Field(default_factory=new_id)
    generated_at: datetime = Field(default_factory=utc_now)
    diagnostics: list[DiagnosticIssue] = Field(default_factory=list)
    human_summary: list[str] = Field(default_factory=list)
    functional_assessment: list[str] = Field(default_factory=list)
    positive_observations: list[str] = Field(default_factory=list)
    stats: AnalysisStats = Field(default_factory=AnalysisStats)


class SnapshotChange(BaseModel):
    """Mudanca detectada entre dois snapshots do mesmo equipamento."""

    category: str
    item_key: str
    change_type: str
    description: str
    probable_impact: str
    risk: ChangeRisk
    before: Any = None
    after: Any = None


class ComparisonResult(BaseModel):
    """Colecao de mudancas e sumario do antes/depois."""

    comparison_id: str = Field(default_factory=new_id)
    generated_at: datetime = Field(default_factory=utc_now)
    base_snapshot_id: str
    target_snapshot_id: str
    changes: list[SnapshotChange] = Field(default_factory=list)
    summary: list[str] = Field(default_factory=list)


class ReportFile(BaseModel):
    """Arquivo individual gerado na exportacao de relatorio."""

    format: str
    path: str
    public_url: str | None = None


class GeneratedReport(BaseModel):
    """Metadados do conjunto de arquivos gerados para uma sessao."""

    report_id: str = Field(default_factory=new_id)
    session_id: str
    created_at: datetime = Field(default_factory=utc_now)
    files: list[ReportFile] = Field(default_factory=list)
    preview_markdown: str | None = None


class SessionRecord(BaseModel):
    """Cabecalho persistido de uma sessao de troubleshooting."""

    session_id: str = Field(default_factory=new_id)
    mode: ConnectionMode
    device_label: str
    host: str | None = None
    username: str | None = None
    dataset_name: str | None = None
    port: int | None = None
    use_ssl: bool = False
    verify_ssl: bool = False
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
    status: SessionStatus = SessionStatus.READY
    last_error: str | None = None
    latest_snapshot_id: str | None = None
    previous_snapshot_id: str | None = None
    latest_analysis_id: str | None = None
    latest_report_id: str | None = None


class SessionBundle(BaseModel):
    """Objeto agregado devolvido ao frontend para renderizar a tela atual."""

    session: SessionRecord
    snapshot: DeviceSnapshot | None = None
    analysis: AnalysisResult | None = None
    comparison: ComparisonResult | None = None
    latest_report: GeneratedReport | None = None
