"""Motor de diagnostico do MVP.

O papel deste modulo e transformar configuracao bruta do RouterOS em sinais mais
humanos para o tecnico:

- encontrar inconsistencias comuns
- explicar o problema em linguagem simples
- apontar impacto provavel e proximos passos
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from ipaddress import IPv4Interface

from backend.app.models.domain import (
    AnalysisResult,
    AnalysisStats,
    DeviceSnapshot,
    DiagnosticIssue,
    DhcpNetworkState,
    DhcpPoolState,
    RouteEntry,
    Severity,
)
from backend.app.utils.networking import (
    guess_interface_role,
    parse_ipv4_interface,
    parse_ipv4_network,
    range_within_network,
)


@dataclass
class SnapshotContext:
    """Indices auxiliares derivados do snapshot.

    Em vez de recalcular relacoes entre interfaces, routes e DHCP a cada regra,
    o motor cria este contexto uma unica vez e compartilha entre os detectores.
    """

    snapshot: DeviceSnapshot
    interface_addresses: dict[str, list[IPv4Interface]] = field(default_factory=lambda: defaultdict(list))
    interface_lists: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    bridge_ports: dict[str, set[str]] = field(default_factory=lambda: defaultdict(set))
    wan_interfaces: set[str] = field(default_factory=set)
    lan_interfaces: set[str] = field(default_factory=set)
    default_routes: list[RouteEntry] = field(default_factory=list)

    @classmethod
    def from_snapshot(cls, snapshot: DeviceSnapshot) -> "SnapshotContext":
        """Prepara estruturas auxiliares para acelerar as regras de diagnostico."""
        context = cls(snapshot=snapshot)

        # Indexa enderecos IP por interface para consultas posteriores.
        for address in snapshot.ip_addresses:
            if address.disabled:
                continue
            parsed = parse_ipv4_interface(address.address)
            if parsed is not None:
                context.interface_addresses[address.interface].append(parsed)

        # Indexa membros de interface lists como WAN/LAN.
        for membership in snapshot.interface_lists:
            context.interface_lists[membership.list_name.lower()].add(membership.interface)

        # Indexa portas ativas associadas a cada bridge.
        for port in snapshot.bridge_ports:
            if port.disabled:
                continue
            context.bridge_ports[port.bridge].add(port.interface)

        # Separa rotas default porque elas sao muito consultadas nas regras.
        context.default_routes = [
            route
            for route in snapshot.routes
            if not route.disabled and route.dst_address in {"0.0.0.0/0", "::/0"}
        ]

        # Importa classificacoes explicitamente dadas pelo RouterOS via interface lists.
        for list_name, members in context.interface_lists.items():
            if "wan" in list_name:
                context.wan_interfaces.update(members)
            if "lan" in list_name:
                context.lan_interfaces.update(members)

        # Complementa a classificacao com heuristicas baseadas no nome das interfaces.
        for interface in snapshot.interfaces:
            if interface.disabled:
                continue
            role = guess_interface_role(interface.name)
            if role == "wan":
                context.wan_interfaces.add(interface.name)
            if role == "lan":
                context.lan_interfaces.add(interface.name)

        # Tambem inferimos papeis a partir dos servicos rodando em cada interface.
        context.wan_interfaces.update(
            client.interface for client in snapshot.dhcp_clients if not client.disabled
        )
        context.wan_interfaces.update(
            client.name for client in snapshot.pppoe_clients if not client.disabled
        )
        context.lan_interfaces.update(
            server.interface for server in snapshot.dhcp_servers if not server.disabled
        )
        context.lan_interfaces.update(
            bridge.name for bridge in snapshot.bridges if not bridge.disabled
        )
        return context


class DiagnosisEngine:
    """Executa um conjunto fixo de regras explicaveis sobre um snapshot."""

    severity_order = {
        Severity.CRITICAL: 0,
        Severity.HIGH: 1,
        Severity.MEDIUM: 2,
        Severity.LOW: 3,
        Severity.INFO: 4,
    }

    def analyze(self, snapshot: DeviceSnapshot) -> AnalysisResult:
        """Executa todas as regras do MVP e monta um resultado consolidado."""
        context = SnapshotContext.from_snapshot(snapshot)
        diagnostics: list[DiagnosticIssue] = []

        # Cada detector e executado separadamente para manter o codigo simples de expandir.
        for generator in (
            self._detect_wan_without_ip,
            self._detect_default_route_missing,
            self._detect_dns_missing,
            self._detect_dns_no_response,
            self._detect_nat_missing,
            self._detect_nat_inconsistent,
            self._detect_dhcp_gateway_incoherent,
            self._detect_dhcp_pool_inconsistent,
            self._detect_bridge_without_ports,
            self._detect_vlan_not_associated,
            self._detect_wan_lan_inverted,
            self._detect_firewall_blocking,
        ):
            diagnostics.extend(generator(context))

        # Ordenamos por severidade para o frontend destacar primeiro o que mais importa.
        diagnostics.sort(key=lambda item: (self.severity_order[item.severity], item.title))
        return AnalysisResult(
            diagnostics=diagnostics,
            human_summary=self._build_human_summary(context, diagnostics),
            functional_assessment=self._build_functional_assessment(diagnostics),
            positive_observations=self._build_positive_observations(context, diagnostics),
            stats=self._build_stats(diagnostics),
        )

    def _build_stats(self, diagnostics: list[DiagnosticIssue]) -> AnalysisStats:
        """Resume os diagnosticos por severidade."""
        counts = Counter(issue.severity for issue in diagnostics)
        return AnalysisStats(
            total=len(diagnostics),
            critical=counts[Severity.CRITICAL],
            high=counts[Severity.HIGH],
            medium=counts[Severity.MEDIUM],
            low=counts[Severity.LOW],
            info=counts[Severity.INFO],
        )

    def _build_positive_observations(
        self,
        context: SnapshotContext,
        diagnostics: list[DiagnosticIssue],
    ) -> list[str]:
        """Destaca sinais positivos para equilibrar a leitura do tecnico."""
        codes = {issue.code for issue in diagnostics}
        positives: list[str] = []
        if context.snapshot.dhcp_servers and not {"DHCP_GATEWAY_INCOHERENT", "DHCP_POOL_INCONSISTENT"} & codes:
            positives.append("A LAN esta recebendo IP corretamente segundo a configuracao atual.")
        if context.default_routes and "DEFAULT_ROUTE_MISSING" not in codes:
            positives.append("O roteador tem gateway padrao configurado.")
        if (context.snapshot.dns.servers or context.snapshot.dns.dynamic_servers) and "DNS_MISSING" not in codes:
            positives.append("Ha DNS configurado no roteador.")
        if any(not rule.disabled and rule.chain == "srcnat" and rule.action in {"masquerade", "src-nat"} for rule in context.snapshot.nat_rules):
            positives.append("Existe NAT de saida configurado.")
        if any(context.bridge_ports.values()):
            positives.append("A bridge LAN possui portas associadas.")
        return positives

    def _build_human_summary(
        self,
        context: SnapshotContext,
        diagnostics: list[DiagnosticIssue],
    ) -> list[str]:
        """Traduz a situacao tecnica para frases mais diretas e humanas."""
        codes = {issue.code for issue in diagnostics}
        summary: list[str] = []

        if context.snapshot.dhcp_servers and not {"DHCP_GATEWAY_INCOHERENT", "DHCP_POOL_INCONSISTENT"} & codes:
            summary.append("A LAN esta recebendo IP corretamente.")
        if context.default_routes and "DEFAULT_ROUTE_MISSING" not in codes:
            summary.append("O roteador tem gateway configurado.")
        if "DNS_MISSING" in codes:
            summary.append("Nao ha DNS configurado no roteador.")
        elif "DNS_NO_RESPONSE" in codes:
            summary.append("Ha DNS configurado, mas o roteador nao consegue resolver nomes.")
        elif context.snapshot.dns.servers or context.snapshot.dns.dynamic_servers:
            summary.append("Ha DNS configurado e sem falha evidente no snapshot atual.")
        if "NAT_MISSING" in codes:
            summary.append("Existe ausencia de regra NAT de saida na WAN.")
        elif "NAT_INCONSISTENT" in codes:
            summary.append("Existe NAT, mas a regra atual nao parece apontar para a borda correta.")
        if {"WAN_NO_IP", "DEFAULT_ROUTE_MISSING", "DNS_MISSING", "DNS_NO_RESPONSE", "NAT_MISSING"} & codes:
            summary.append("Por isso, os clientes podem acessar a rede local, mas nao navegar na internet.")
        if not summary:
            summary.append("Nenhuma inconsistencia critica foi detectada no estado atual do roteador.")
        return summary

    def _build_functional_assessment(self, diagnostics: list[DiagnosticIssue]) -> list[str]:
        """Resume o impacto funcional esperado na rede do cliente."""
        codes = {issue.code for issue in diagnostics}
        assessment: list[str] = []
        if {"WAN_NO_IP", "DEFAULT_ROUTE_MISSING", "NAT_MISSING", "DNS_NO_RESPONSE", "DNS_MISSING"} & codes:
            assessment.append("Conectividade de internet comprometida.")
        if {"DHCP_GATEWAY_INCOHERENT", "DHCP_POOL_INCONSISTENT"} & codes:
            assessment.append("Distribuicao de enderecos na LAN requer revisao.")
        if {"BRIDGE_WITHOUT_PORTS", "VLAN_NOT_ASSOCIATED"} & codes:
            assessment.append("Topologia L2 com inconsistencias entre bridge e VLAN.")
        if "FIREWALL_BLOCKING_TRAFFIC" in codes:
            assessment.append("Regras de firewall podem bloquear trafego essencial.")
        if not assessment:
            assessment.append("O snapshot nao apresenta sinais claros de falha funcional no MVP atual.")
        return assessment

    def _issue(
        self,
        code: str,
        title: str,
        severity: Severity,
        technical_explanation: str,
        simple_explanation: str,
        probable_impact: str,
        suggested_steps: list[str],
        evidence: list[str],
        affected_items: list[str] | None = None,
    ) -> DiagnosticIssue:
        """Atalho para padronizar a criacao de diagnosticos."""
        return DiagnosticIssue(
            code=code,
            title=title,
            severity=severity,
            technical_explanation=technical_explanation,
            simple_explanation=simple_explanation,
            probable_impact=probable_impact,
            suggested_steps=suggested_steps,
            evidence=evidence,
            affected_items=affected_items or [],
        )

    def _detect_wan_without_ip(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta interfaces de borda sem enderecamento funcional."""
        if not context.wan_interfaces:
            return []

        missing: list[str] = []
        evidence: list[str] = []
        # Verifica cada interface candidata a WAN procurando sinais minimos de operacao.
        for interface_name in sorted(context.wan_interfaces):
            has_ip = bool(context.interface_addresses.get(interface_name))
            dhcp_client = next(
                (
                    client
                    for client in context.snapshot.dhcp_clients
                    if not client.disabled and client.interface == interface_name
                ),
                None,
            )
            pppoe_client = next(
                (
                    client
                    for client in context.snapshot.pppoe_clients
                    if not client.disabled and client.name == interface_name
                ),
                None,
            )
            if has_ip or (dhcp_client and str(dhcp_client.status).lower() == "bound") or (pppoe_client and pppoe_client.connected):
                continue
            missing.append(interface_name)
            if dhcp_client is not None:
                evidence.append(
                    f"A interface {interface_name} possui cliente DHCP com status {dhcp_client.status or 'desconhecido'}."
                )
            else:
                evidence.append(f"A interface {interface_name} nao possui IP local nem cliente de borda ativo.")

        if not missing:
            return []

        return [
            self._issue(
                code="WAN_NO_IP",
                title="WAN sem IP",
                severity=Severity.HIGH,
                technical_explanation="As interfaces candidatas a WAN nao apresentam enderecamento valido nem cliente de borda funcional.",
                simple_explanation="A porta que deveria sair para a internet nao recebeu IP.",
                probable_impact="O roteador nao conseguira alcancar a internet nem criar rota padrao funcional.",
                suggested_steps=[
                    "Verificar o cabo ou a porta conectada ao provedor.",
                    "Revisar o DHCP client, PPPoE ou enderecamento estatico da WAN.",
                    "Confirmar se a interface certa foi definida como borda.",
                ],
                evidence=evidence,
                affected_items=missing,
            )
        ]

    def _detect_default_route_missing(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta ausencia de rota default ativa."""
        active_routes = [route for route in context.default_routes if route.active or not route.dynamic]
        if active_routes:
            return []
        return [
            self._issue(
                code="DEFAULT_ROUTE_MISSING",
                title="Rota default ausente",
                severity=Severity.HIGH,
                technical_explanation="Nao foi encontrada rota 0.0.0.0/0 ativa no snapshot.",
                simple_explanation="O roteador nao sabe para onde enviar o trafego de internet.",
                probable_impact="Clientes podem falar com a rede local, mas o trafego para fora da LAN ficara sem caminho.",
                suggested_steps=[
                    "Definir gateway padrao estatico ou garantir que o DHCP/PPPoE instale a rota default.",
                    "Validar se a borda realmente recebeu parametros do provedor.",
                ],
                evidence=["Nenhuma rota default ativa foi localizada na tabela principal."],
            )
        ]

    def _detect_dns_missing(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta ausencia completa de DNS configurado no roteador."""
        if context.snapshot.dns.servers or context.snapshot.dns.dynamic_servers:
            return []
        return [
            self._issue(
                code="DNS_MISSING",
                title="DNS ausente",
                severity=Severity.MEDIUM,
                technical_explanation="O bloco /ip dns nao possui servidores estaticos nem dinamicos.",
                simple_explanation="O roteador nao sabe qual servidor usar para resolver nomes.",
                probable_impact="Clientes e o proprio roteador podem falhar ao abrir sites por nome, mesmo com conectividade IP.",
                suggested_steps=[
                    "Definir servidores DNS validos no roteador ou habilitar DNS dinamico via WAN.",
                    "Revisar se o DHCP da WAN deveria fornecer DNS ao equipamento.",
                ],
                evidence=["Nenhum servidor DNS foi encontrado no snapshot atual."],
            )
        ]

    def _detect_dns_no_response(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta DNS configurado, porem sem resolucao funcional."""
        if not (context.snapshot.dns.servers or context.snapshot.dns.dynamic_servers):
            return []

        # O conector pode trazer falha tanto via testes ativos quanto via estado reportado.
        failures = [
            check
            for check in context.snapshot.connectivity_checks
            if check.check_type in {"dns_resolution", "ping_hostname"} and not check.success
        ]
        if context.snapshot.dns.health == "error" and not failures:
            failures = [
                type("Failure", (), {"target": "dns", "detail": context.snapshot.dns.last_error or "falha reportada"})()
            ]

        if not failures:
            return []

        evidence = [
            f"Falha no teste {failure.target}: {failure.detail or 'sem detalhes adicionais'}."
            for failure in failures
        ]
        return [
            self._issue(
                code="DNS_NO_RESPONSE",
                title="DNS sem resposta",
                severity=Severity.MEDIUM,
                technical_explanation="Existem servidores DNS configurados, mas o snapshot indica falha de resolucao.",
                simple_explanation="O roteador conhece o DNS, mas nao consegue usar esse DNS para traduzir nomes.",
                probable_impact="Clientes podem receber IP e ate pingar por IP, mas nao navegar por nome.",
                suggested_steps=[
                    "Testar conectividade IP ate os servidores DNS configurados.",
                    "Trocar temporariamente para DNS conhecido e validar resolucao.",
                    "Revisar firewall e rota default que possam impedir consultas DNS.",
                ],
                evidence=evidence,
            )
        ]

    def _detect_nat_missing(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta ausencia de NAT de saida para acesso a internet."""
        nat_rules = [
            rule
            for rule in context.snapshot.nat_rules
            if not rule.disabled and rule.chain == "srcnat" and rule.action in {"masquerade", "src-nat"}
        ]
        if nat_rules:
            return []
        return [
            self._issue(
                code="NAT_MISSING",
                title="NAT de saida ausente",
                severity=Severity.HIGH,
                technical_explanation="Nao foi encontrada regra srcnat/masquerade ativa para trafego de saida.",
                simple_explanation="Os clientes saem da LAN, mas o roteador nao esta traduzindo os IPs para a internet.",
                probable_impact="A rede local tende a funcionar, porem a navegacao externa falha.",
                suggested_steps=[
                    "Adicionar regra srcnat com action masquerade para a WAN correta.",
                    "Preferir out-interface-list=WAN ou out-interface apontando para a borda real.",
                ],
                evidence=["Nenhuma regra de NAT de saida ativa foi encontrada."],
            )
        ]

    def _detect_nat_inconsistent(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta NAT apontando para interface com perfil de LAN."""
        evidence = []
        for rule in context.snapshot.nat_rules:
            if rule.disabled or rule.chain != "srcnat" or rule.action not in {"masquerade", "src-nat"}:
                continue
            if rule.out_interface and rule.out_interface in context.lan_interfaces:
                evidence.append(
                    f"A regra NAT {rule.comment or 'sem comentario'} usa out-interface {rule.out_interface}, detectada como LAN."
                )
        if not evidence:
            return []
        return [
            self._issue(
                code="NAT_INCONSISTENT",
                title="NAT possivelmente inconsistente",
                severity=Severity.MEDIUM,
                technical_explanation="Ha NAT de saida, mas a regra aponta para interface com perfil mais proximo de LAN.",
                simple_explanation="A regra NAT existe, porem pode estar presa na interface errada.",
                probable_impact="A internet pode falhar de forma intermitente ou sair por caminho incorreto.",
                suggested_steps=[
                    "Revisar o out-interface ou out-interface-list da regra de NAT.",
                    "Garantir que a interface de borda esteja claramente classificada como WAN.",
                ],
                evidence=evidence,
            )
        ]

    def _find_network_for_interface(
        self,
        context: SnapshotContext,
        interface_name: str,
    ) -> tuple[DhcpNetworkState | None, str | None]:
        """Encontra a rede DHCP mais provavel associada a uma interface."""
        router_ip = next((str(item.ip) for item in context.interface_addresses.get(interface_name, [])), None)
        if router_ip is not None:
            router_ip_address = parse_ipv4_interface(f"{router_ip}/32")
            if router_ip_address is not None:
                for network in context.snapshot.dhcp_networks:
                    parsed_network = parse_ipv4_network(network.address)
                    if parsed_network is not None and router_ip_address.ip in parsed_network:
                        return network, router_ip
        return (context.snapshot.dhcp_networks[0], router_ip) if context.snapshot.dhcp_networks else (None, router_ip)

    def _find_pool(
        self,
        context: SnapshotContext,
        pool_name: str | None,
    ) -> DhcpPoolState | None:
        """Localiza um pool DHCP ativo pelo nome."""
        if not pool_name:
            return None
        return next(
            (
                pool
                for pool in context.snapshot.dhcp_pools
                if pool.name == pool_name and not pool.disabled
            ),
            None,
        )

    def _detect_dhcp_gateway_incoherent(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta DHCP anunciando gateway diferente do IP real do roteador."""
        issues: list[DiagnosticIssue] = []
        for server in context.snapshot.dhcp_servers:
            if server.disabled:
                continue
            network, router_ip = self._find_network_for_interface(context, server.interface)
            if network is None or not network.gateway or router_ip is None or network.gateway != router_ip:
                issues.append(
                    self._issue(
                        code="DHCP_GATEWAY_INCOHERENT",
                        title="DHCP server sem gateway coerente",
                        severity=Severity.MEDIUM,
                        technical_explanation=f"A rede DHCP associada a {server.name} nao anuncia o mesmo gateway do IP local da interface {server.interface}.",
                        simple_explanation="Os clientes podem receber um gateway errado.",
                        probable_impact="Clientes pegam IP, mas nao conseguem sair da sub-rede corretamente.",
                        suggested_steps=[
                            "Ajustar o gateway da rede DHCP para o IP real da interface LAN.",
                            "Conferir se a bridge ou VLAN correta esta servindo esse DHCP.",
                        ],
                        evidence=[
                            f"DHCP server {server.name} usa a interface {server.interface}.",
                            f"Gateway anunciado: {network.gateway if network else 'ausente'}.",
                            f"IP do roteador nessa interface: {router_ip or 'nao identificado'}.",
                        ],
                        affected_items=[server.name, server.interface],
                    )
                )
        return issues

    def _detect_dhcp_pool_inconsistent(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta pools DHCP ausentes, vazios ou fora da rede correta."""
        issues: list[DiagnosticIssue] = []
        for server in context.snapshot.dhcp_servers:
            if server.disabled:
                continue
            pool = self._find_pool(context, server.address_pool)
            network, _ = self._find_network_for_interface(context, server.interface)

            if pool is None or network is None or not pool.ranges:
                issues.append(
                    self._issue(
                        code="DHCP_POOL_INCONSISTENT",
                        title="DHCP pool inconsistente",
                        severity=Severity.MEDIUM,
                        technical_explanation=f"O DHCP server {server.name} nao possui um pool valido coerente com a rede anunciada.",
                        simple_explanation="Existe DHCP, mas o pool de enderecos nao esta consistente.",
                        probable_impact="Clientes podem ficar sem IP ou receber faixas erradas.",
                        suggested_steps=[
                            "Criar ou ajustar o pool referenciado no DHCP server.",
                            "Garantir que o pool e a rede DHCP pertencam a mesma sub-rede.",
                        ],
                        evidence=[
                            f"Pool referenciado: {server.address_pool or 'ausente'}.",
                            f"Rede DHCP: {network.address if network else 'ausente'}.",
                        ],
                        affected_items=[server.name],
                    )
                )
                continue

            invalid_ranges = [item for item in pool.ranges if not range_within_network(item, network.address)]
            if invalid_ranges:
                issues.append(
                    self._issue(
                        code="DHCP_POOL_INCONSISTENT",
                        title="DHCP pool inconsistente",
                        severity=Severity.MEDIUM,
                        technical_explanation=f"O pool {pool.name} possui ranges fora da rede {network.address}.",
                        simple_explanation="O DHCP esta tentando entregar IPs fora da sub-rede correta.",
                        probable_impact="Clientes podem receber IP invalido para a LAN e perder conectividade.",
                        suggested_steps=[
                            "Ajustar os ranges do pool para a mesma sub-rede da interface LAN.",
                            "Revisar se houve troca de mascara ou bridge/VLAN da LAN.",
                        ],
                        evidence=[
                            f"Rede DHCP: {network.address}.",
                            f"Ranges fora da rede: {', '.join(invalid_ranges)}.",
                        ],
                        affected_items=[pool.name],
                    )
                )
        return issues

    def _detect_bridge_without_ports(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta bridge ativa sem nenhuma porta membro habilitada."""
        issues: list[DiagnosticIssue] = []
        for bridge in context.snapshot.bridges:
            if bridge.disabled or context.bridge_ports.get(bridge.name):
                continue
            issues.append(
                self._issue(
                    code="BRIDGE_WITHOUT_PORTS",
                    title="Bridge sem porta esperada",
                    severity=Severity.MEDIUM,
                    technical_explanation=f"A bridge {bridge.name} esta ativa, porem nao possui portas membro no snapshot.",
                    simple_explanation="A bridge existe, mas nao agrega nenhuma interface.",
                    probable_impact="A LAN pode ficar isolada, sem comutacao entre portas e VLANs dependentes.",
                    suggested_steps=[
                        "Adicionar as portas corretas na bridge.",
                        "Validar se a interface LAN principal deveria ser a bridge ou uma VLAN sobre ela.",
                    ],
                    evidence=[f"Nenhuma porta habilitada foi associada a {bridge.name}."],
                    affected_items=[bridge.name],
                )
            )
        return issues

    def _detect_vlan_not_associated(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta VLANs sem interface pai valida ou sem amarracao na bridge."""
        issues: list[DiagnosticIssue] = []
        bridge_map = {bridge.name: bridge for bridge in context.snapshot.bridges}
        interface_names = {interface.name for interface in context.snapshot.interfaces}

        for vlan in context.snapshot.vlans:
            if vlan.disabled:
                continue
            if vlan.interface not in bridge_map and vlan.interface not in interface_names:
                issues.append(
                    self._issue(
                        code="VLAN_NOT_ASSOCIATED",
                        title="VLAN criada sem associacao correta",
                        severity=Severity.HIGH,
                        technical_explanation=f"A VLAN {vlan.name} usa interface pai {vlan.interface}, que nao foi encontrada.",
                        simple_explanation="A VLAN foi criada, mas nao esta presa na interface certa.",
                        probable_impact="O trafego da VLAN nao entra nem sai pelo caminho esperado.",
                        suggested_steps=[
                            "Corrigir a interface pai da VLAN.",
                            "Confirmar se a VLAN deveria estar sobre bridge, trunk fisico ou interface WAN.",
                        ],
                        evidence=[f"VLAN {vlan.name} referencia a interface inexistente {vlan.interface}."],
                        affected_items=[vlan.name],
                    )
                )
                continue

            # Quando a VLAN esta sobre bridge, validamos se o transporte tambem foi configurado.
            if vlan.interface in bridge_map:
                bridge = bridge_map[vlan.interface]
                if not bridge.vlan_filtering:
                    issues.append(
                        self._issue(
                            code="VLAN_NOT_ASSOCIATED",
                            title="VLAN criada sem associacao correta",
                            severity=Severity.MEDIUM,
                            technical_explanation=f"A VLAN {vlan.name} esta sobre a bridge {bridge.name}, mas a bridge nao esta com vlan-filtering habilitado.",
                            simple_explanation="A VLAN existe, mas a bridge nao esta preparada para transportar essa VLAN.",
                            probable_impact="Hosts da VLAN podem nao falar entre si ou nao sair pela bridge.",
                            suggested_steps=[
                                "Habilitar vlan-filtering na bridge em janela de manutencao adequada.",
                                "Cadastrar as entradas de bridge VLAN para tagged e untagged conforme o desenho.",
                            ],
                            evidence=[f"Bridge {bridge.name} com vlan-filtering desabilitado para a VLAN {vlan.vlan_id}."],
                            affected_items=[vlan.name, bridge.name],
                        )
                    )
                    continue

                matching_entry = next(
                    (
                        entry
                        for entry in context.snapshot.bridge_vlans
                        if not entry.disabled and entry.bridge == bridge.name and vlan.vlan_id in entry.vlan_ids
                    ),
                    None,
                )
                if matching_entry is None:
                    issues.append(
                        self._issue(
                            code="VLAN_NOT_ASSOCIATED",
                            title="VLAN criada sem associacao correta",
                            severity=Severity.MEDIUM,
                            technical_explanation=f"A VLAN {vlan.name} nao possui correspondente em /interface bridge vlan para a bridge {bridge.name}.",
                            simple_explanation="A VLAN foi criada, mas ainda nao foi amarrada no transporte da bridge.",
                            probable_impact="A VLAN pode existir no roteador, porem sem trafego funcional nos ports.",
                            suggested_steps=[
                                "Adicionar a VLAN no bloco bridge VLAN com tagged e untagged corretos.",
                                "Revisar PVID e membership das portas da bridge.",
                            ],
                            evidence=[f"Nao houve entrada de bridge VLAN para o VLAN ID {vlan.vlan_id} em {bridge.name}."],
                            affected_items=[vlan.name],
                        )
                    )
        return issues

    def _detect_wan_lan_inverted(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta sinais de que LAN e WAN foram definidas ao contrario."""
        evidence: list[str] = []
        affected: list[str] = []

        for server in context.snapshot.dhcp_servers:
            if server.disabled:
                continue
            if server.interface in context.wan_interfaces or guess_interface_role(server.interface) == "wan":
                evidence.append(f"O DHCP server {server.name} esta ativo em {server.interface}, interface com perfil de WAN.")
                affected.append(server.interface)

        for client in context.snapshot.dhcp_clients:
            if client.disabled:
                continue
            if client.interface in context.lan_interfaces or guess_interface_role(client.interface) == "lan":
                evidence.append(f"O DHCP client da interface {client.interface} esta em interface com perfil de LAN.")
                affected.append(client.interface)

        if not evidence:
            return []

        return [
            self._issue(
                code="WAN_LAN_INVERTED",
                title="Interfaces LAN e WAN potencialmente invertidas",
                severity=Severity.MEDIUM,
                technical_explanation="As heuristicas de topologia indicam servicos de borda na LAN ou servicos de acesso de clientes na WAN.",
                simple_explanation="A porta que deveria ser internet parece LAN, ou vice-versa.",
                probable_impact="DHCP, NAT e firewall podem atuar no lado errado da rede.",
                suggested_steps=[
                    "Confirmar o desenho fisico e a funcao de cada interface.",
                    "Ajustar interface lists WAN/LAN e revisar DHCP client/server.",
                    "Revalidar regras de NAT e firewall depois da troca.",
                ],
                evidence=evidence,
                affected_items=sorted(set(affected)),
            )
        ]

    def _detect_firewall_blocking(self, context: SnapshotContext) -> list[DiagnosticIssue]:
        """Detecta regras de firewall com alto potencial de bloquear trafego util."""
        evidence: list[str] = []
        affected: list[str] = []

        # A heuristica aqui e propositalmente conservadora: preferimos alertar para revisao.
        for index, rule in enumerate(context.snapshot.firewall_rules, start=1):
            if rule.disabled or rule.action not in {"drop", "reject"}:
                continue
            if rule.chain == "forward" and (
                rule.dst_port in {"53", "67", "68", "80", "443"}
                or rule.out_interface in context.wan_interfaces
                or rule.out_interface_list == "WAN"
                or (not rule.src_address and not rule.dst_address and not rule.connection_state)
            ):
                evidence.append(
                    f"Regra {index} em chain forward com action {rule.action} pode bloquear trafego relevante ({rule.comment or 'sem comentario'})."
                )
                affected.append(rule.comment or f"rule-{index}")

            if rule.chain == "input" and rule.dst_port in {"53", "8291"}:
                evidence.append(
                    f"Regra {index} em chain input pode bloquear servicos essenciais de gerenciamento ou DNS ({rule.comment or 'sem comentario'})."
                )
                affected.append(rule.comment or f"rule-{index}")

        if not evidence:
            return []

        return [
            self._issue(
                code="FIREWALL_BLOCKING_TRAFFIC",
                title="Firewall potencialmente bloqueando trafego relevante",
                severity=Severity.MEDIUM,
                technical_explanation="Foram detectadas regras drop/reject amplas o suficiente para interromper navegacao, DNS ou gerenciamento.",
                simple_explanation="O firewall pode estar barrando trafego importante demais.",
                probable_impact="Usuarios podem pegar IP e ainda assim nao navegar, ou o tecnico pode perder acesso ao equipamento.",
                suggested_steps=[
                    "Revisar a ordem das regras e o escopo de cada drop/reject.",
                    "Garantir excecoes explicitas para trafego LAN->WAN, DNS e gerenciamento autorizado.",
                ],
                evidence=evidence,
                affected_items=affected,
            )
        ]
