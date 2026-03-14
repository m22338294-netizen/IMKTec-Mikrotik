"""Conector para MikroTik real via RouterOS API."""

from __future__ import annotations

from contextlib import suppress
from datetime import datetime, timezone
from typing import Any

from backend.app.models.domain import (
    BridgePort,
    BridgeState,
    BridgeVlanEntry,
    ConnectionMode,
    ConnectivityCheck,
    DeviceSnapshot,
    DhcpClientState,
    DhcpNetworkState,
    DhcpPoolState,
    DhcpServerState,
    DnsState,
    FirewallRuleState,
    InterfaceListMembership,
    InterfaceState,
    IpAddressState,
    NatRuleState,
    PppoeClientState,
    RouteEntry,
    SystemInfo,
    VlanState,
)
from backend.app.services.connectors.base import BaseConnector, ConnectionContext
from backend.app.utils.networking import parse_vlan_ids, routeros_bool, sanitize_value, split_csv


class MikroTikConnector(BaseConnector):
    """Consulta um equipamento real e traduz a resposta para o modelo do projeto."""

    mode = ConnectionMode.DEVICE

    def load_snapshot(self, context: ConnectionContext) -> DeviceSnapshot:
        """Coleta um snapshot completo do equipamento via API local do RouterOS."""
        if not context.host or not context.username or context.password is None:
            raise ValueError("Host, usuario e senha sao obrigatorios para conectar ao MikroTik.")

        api, pool = self._connect(context)
        try:
            # Primeiro lemos blocos globais de identidade e hardware.
            identity = self._first(api, "/system/identity")
            resource = self._first(api, "/system/resource")
            routerboard = self._first(api, "/system/routerboard")

            # Depois coletamos cada dominio tecnico do RouterOS separadamente.
            interfaces = self._get(api, "/interface")
            interface_lists = self._get(api, "/interface/list/member")
            bridges = self._get(api, "/interface/bridge")
            bridge_ports = self._get(api, "/interface/bridge/port")
            bridge_vlans = self._get(api, "/interface/bridge/vlan")
            vlans = self._get(api, "/interface/vlan")
            ip_addresses = self._get(api, "/ip/address")
            routes = self._get(api, "/ip/route")
            dhcp_servers = self._get(api, "/ip/dhcp-server")
            dhcp_networks = self._get(api, "/ip/dhcp-server/network")
            pools = self._get(api, "/ip/pool")
            dhcp_clients = self._get(api, "/ip/dhcp-client")
            dns_rows = self._get(api, "/ip/dns")
            nat_rules = self._get(api, "/ip/firewall/nat")
            firewall_rules = self._get(api, "/ip/firewall/filter")
            pppoe_clients = self._get(api, "/interface/pppoe-client")
            checks = self._collect_connectivity_checks(api)

            dns_row = dns_rows[0] if dns_rows else {}
            return DeviceSnapshot(
                captured_at=datetime.now(timezone.utc),
                source_mode=ConnectionMode.DEVICE,
                source_name=context.host,
                system=SystemInfo(
                    identity=identity.get("name", context.host),
                    board_name=routerboard.get("board-name"),
                    model=routerboard.get("model") or resource.get("platform"),
                    serial_number=routerboard.get("serial-number"),
                    version=resource.get("version"),
                    uptime=resource.get("uptime"),
                    architecture_name=resource.get("architecture-name"),
                    cpu_load=self._int_or_none(resource.get("cpu-load")),
                    free_memory=self._int_or_none(resource.get("free-memory")),
                    total_memory=self._int_or_none(resource.get("total-memory")),
                    platform=resource.get("platform"),
                ),
                # Cada lista abaixo converte dicionarios RouterOS em modelos tipados do projeto.
                interfaces=[
                    InterfaceState(
                        id=row.get(".id"),
                        name=row.get("name", "unnamed"),
                        type=row.get("type"),
                        running=routeros_bool(row.get("running")),
                        disabled=routeros_bool(row.get("disabled")),
                        default_name=row.get("default-name"),
                        mac_address=row.get("mac-address"),
                        mtu=self._int_or_none(row.get("mtu")),
                        actual_mtu=self._int_or_none(row.get("actual-mtu")),
                        comment=row.get("comment"),
                    )
                    for row in interfaces
                ],
                interface_lists=[
                    InterfaceListMembership(
                        list_name=row.get("list", "unknown"),
                        interface=row.get("interface", "unknown"),
                    )
                    for row in interface_lists
                ],
                bridges=[
                    BridgeState(
                        name=row.get("name", "bridge"),
                        protocol_mode=row.get("protocol-mode"),
                        vlan_filtering=routeros_bool(row.get("vlan-filtering")),
                        disabled=routeros_bool(row.get("disabled")),
                        comment=row.get("comment"),
                    )
                    for row in bridges
                ],
                bridge_ports=[
                    BridgePort(
                        bridge=row.get("bridge", "bridge"),
                        interface=row.get("interface", "unknown"),
                        pvid=self._int_or_none(row.get("pvid")),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in bridge_ports
                ],
                bridge_vlans=[
                    BridgeVlanEntry(
                        bridge=row.get("bridge", "bridge"),
                        vlan_ids=parse_vlan_ids(row.get("vlan-ids")),
                        tagged=split_csv(row.get("tagged")),
                        untagged=split_csv(row.get("untagged")),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in bridge_vlans
                ],
                vlans=[
                    VlanState(
                        name=row.get("name", "vlan"),
                        vlan_id=self._int_or_none(row.get("vlan-id")) or 0,
                        interface=row.get("interface", "unknown"),
                        disabled=routeros_bool(row.get("disabled")),
                        comment=row.get("comment"),
                    )
                    for row in vlans
                ],
                ip_addresses=[
                    IpAddressState(
                        address=row.get("address", ""),
                        interface=row.get("interface", "unknown"),
                        network=row.get("network"),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in ip_addresses
                ],
                routes=[
                    RouteEntry(
                        dst_address=row.get("dst-address", ""),
                        gateway=sanitize_value(row.get("gateway")),
                        active=routeros_bool(row.get("active")),
                        disabled=routeros_bool(row.get("disabled")),
                        dynamic=routeros_bool(row.get("dynamic")),
                        distance=self._int_or_none(row.get("distance")),
                        routing_table=row.get("routing-table"),
                        comment=row.get("comment"),
                    )
                    for row in routes
                ],
                dhcp_servers=[
                    DhcpServerState(
                        name=row.get("name", "dhcp"),
                        interface=row.get("interface", "unknown"),
                        address_pool=sanitize_value(row.get("address-pool")),
                        lease_time=row.get("lease-time"),
                        authoritative=row.get("authoritative"),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in dhcp_servers
                ],
                dhcp_networks=[
                    DhcpNetworkState(
                        address=row.get("address", ""),
                        gateway=sanitize_value(row.get("gateway")),
                        dns_servers=split_csv(row.get("dns-server")),
                        comment=row.get("comment"),
                    )
                    for row in dhcp_networks
                ],
                dhcp_pools=[
                    DhcpPoolState(
                        name=row.get("name", "pool"),
                        ranges=split_csv(row.get("ranges")),
                        next_pool=sanitize_value(row.get("next-pool")),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in pools
                ],
                dhcp_clients=[
                    DhcpClientState(
                        interface=row.get("interface", "unknown"),
                        status=row.get("status"),
                        address=sanitize_value(row.get("address")),
                        gateway=sanitize_value(row.get("gateway")),
                        use_peer_dns=routeros_bool(row.get("use-peer-dns")),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in dhcp_clients
                ],
                pppoe_clients=[
                    PppoeClientState(
                        name=row.get("name", "pppoe"),
                        interface=row.get("interface", "unknown"),
                        running=routeros_bool(row.get("running")),
                        connected=routeros_bool(row.get("running")),
                        disabled=routeros_bool(row.get("disabled")),
                        service_name=row.get("service-name"),
                    )
                    for row in pppoe_clients
                ],
                dns=DnsState(
                    servers=split_csv(dns_row.get("servers")),
                    dynamic_servers=split_csv(dns_row.get("dynamic-servers")),
                    allow_remote_requests=routeros_bool(dns_row.get("allow-remote-requests")),
                    cache_size=dns_row.get("cache-size"),
                    health="error" if any(check.check_type == "dns_resolution" and not check.success for check in checks) else "ok",
                ),
                nat_rules=[
                    NatRuleState(
                        chain=row.get("chain", ""),
                        action=row.get("action", ""),
                        out_interface=sanitize_value(row.get("out-interface")),
                        out_interface_list=sanitize_value(row.get("out-interface-list")),
                        in_interface=sanitize_value(row.get("in-interface")),
                        src_address=sanitize_value(row.get("src-address")),
                        dst_address=sanitize_value(row.get("dst-address")),
                        comment=row.get("comment"),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in nat_rules
                ],
                firewall_rules=[
                    FirewallRuleState(
                        chain=row.get("chain", ""),
                        action=row.get("action", ""),
                        protocol=sanitize_value(row.get("protocol")),
                        src_address=sanitize_value(row.get("src-address")),
                        dst_address=sanitize_value(row.get("dst-address")),
                        src_port=sanitize_value(row.get("src-port")),
                        dst_port=sanitize_value(row.get("dst-port")),
                        in_interface=sanitize_value(row.get("in-interface")),
                        out_interface=sanitize_value(row.get("out-interface")),
                        in_interface_list=sanitize_value(row.get("in-interface-list")),
                        out_interface_list=sanitize_value(row.get("out-interface-list")),
                        connection_state=sanitize_value(row.get("connection-state")),
                        comment=row.get("comment"),
                        disabled=routeros_bool(row.get("disabled")),
                    )
                    for row in firewall_rules
                ],
                connectivity_checks=checks,
                notes=["Snapshot coletado via API RouterOS local."],
            )
        finally:
            # A conexao sempre precisa ser encerrada para nao vazar sockets.
            with suppress(Exception):
                pool.disconnect()

    def export_configuration(self, context: ConnectionContext) -> str | None:
        """Tenta obter um export textual do RouterOS para anexar ao backup local."""
        if not context.host or not context.username or context.password is None:
            return None

        api, pool = self._connect(context)
        try:
            with suppress(Exception):
                response = api.get_resource("/").call("export", {"terse": ""})
                if isinstance(response, list) and response:
                    return "\n".join(str(row) for row in response)
        finally:
            with suppress(Exception):
                pool.disconnect()
        return None

    def _connect(self, context: ConnectionContext) -> tuple[Any, Any]:
        """Abre uma sessao com o RouterOS API Pool."""
        try:
            import routeros_api
        except ImportError as exc:
            raise RuntimeError(
                "A biblioteca routeros-api nao esta instalada. Instale as dependencias do backend para habilitar conexao real."
            ) from exc

        pool = routeros_api.RouterOsApiPool(
            context.host,
            username=context.username,
            password=context.password,
            port=context.port or (8729 if context.use_ssl else 8728),
            use_ssl=context.use_ssl,
            ssl_verify=context.verify_ssl,
            plaintext_login=not context.use_ssl,
        )
        return pool.get_api(), pool

    def _get(self, api: Any, path: str) -> list[dict[str, Any]]:
        """Executa leitura tolerante a erro de um recurso da API."""
        with suppress(Exception):
            return api.get_resource(path).get()
        return []

    def _first(self, api: Any, path: str) -> dict[str, Any]:
        """Retorna o primeiro item de um recurso, se houver."""
        rows = self._get(api, path)
        return rows[0] if rows else {}

    def _int_or_none(self, value: Any) -> int | None:
        """Converte valores numericos do RouterOS para inteiro quando possivel."""
        try:
            return int(str(value))
        except (TypeError, ValueError):
            return None

    def _collect_connectivity_checks(self, api: Any) -> list[ConnectivityCheck]:
        """Executa verificacoes minimas de conectividade diretamente do roteador."""
        checks: list[ConnectivityCheck] = []
        # O MVP usa apenas dois testes simples para ajudar nos diagnosticos iniciais.
        for address, check_type in (("1.1.1.1", "ping_ip"), ("example.com", "dns_resolution")):
            try:
                response = api.get_resource("/").call("ping", {"address": address, "count": "1"})
                success = any(self._int_or_none(item.get("received")) for item in response if isinstance(item, dict))
                checks.append(
                    ConnectivityCheck(
                        check_type=check_type,
                        target=address,
                        success=bool(success),
                        detail="ok" if success else "sem resposta",
                    )
                )
            except Exception as exc:
                checks.append(
                    ConnectivityCheck(
                        check_type=check_type,
                        target=address,
                        success=False,
                        detail=str(exc),
                    )
                )
        return checks
