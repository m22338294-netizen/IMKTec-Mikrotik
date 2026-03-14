"""Servico de comparacao entre snapshots.

Ele nao tenta compreender a intencao da mudanca; apenas registra o que mudou e
anexa uma estimativa de impacto funcional para orientar a leitura do tecnico.
"""

from __future__ import annotations

from backend.app.models.domain import ChangeRisk, ComparisonResult, DeviceSnapshot, SnapshotChange


class ComparisonService:
    """Compara duas fotografias do roteador e resume as alteracoes."""

    impact_by_category = {
        "interfaces": "Pode alterar disponibilidade fisica ou logica da topologia.",
        "routes": "Pode mudar o caminho do trafego entre LAN, WAN e outras sub-redes.",
        "nat_rules": "Pode alterar navegacao e saida para internet.",
        "firewall_rules": "Pode liberar ou bloquear trafego relevante.",
        "dhcp_servers": "Pode afetar entrega de IP aos clientes.",
        "dhcp_networks": "Pode alterar gateway e DNS anunciados pelo DHCP.",
        "dhcp_pools": "Pode afetar a faixa de enderecos entregue na LAN.",
        "dns": "Pode alterar resolucao de nomes.",
        "bridges": "Pode alterar a comutacao local.",
        "bridge_ports": "Pode alterar membership das portas da bridge.",
        "bridge_vlans": "Pode alterar o transporte de VLANs na bridge.",
        "vlans": "Pode alterar segmentacao da rede.",
        "connectivity_checks": "Pode alterar a percepcao de conectividade do roteador.",
    }

    risk_by_category = {
        "interfaces": ChangeRisk.MEDIUM,
        "routes": ChangeRisk.HIGH,
        "nat_rules": ChangeRisk.HIGH,
        "firewall_rules": ChangeRisk.HIGH,
        "dhcp_servers": ChangeRisk.MEDIUM,
        "dhcp_networks": ChangeRisk.MEDIUM,
        "dhcp_pools": ChangeRisk.MEDIUM,
        "dns": ChangeRisk.MEDIUM,
        "bridges": ChangeRisk.MEDIUM,
        "bridge_ports": ChangeRisk.MEDIUM,
        "bridge_vlans": ChangeRisk.MEDIUM,
        "vlans": ChangeRisk.MEDIUM,
        "connectivity_checks": ChangeRisk.LOW,
    }

    def compare(self, base: DeviceSnapshot, target: DeviceSnapshot) -> ComparisonResult:
        """Executa o diff completo entre dois snapshots."""
        changes: list[SnapshotChange] = []
        for category, base_map, target_map in self._iter_category_maps(base, target):
            changes.extend(self._diff_category(category, base_map, target_map))

        summary = (
            [f"{len(changes)} mudancas foram detectadas entre os snapshots comparados."]
            if changes
            else ["Nenhuma mudanca funcional foi detectada entre os snapshots."]
        )
        return ComparisonResult(
            base_snapshot_id=base.snapshot_id,
            target_snapshot_id=target.snapshot_id,
            changes=changes,
            summary=summary,
        )

    def _iter_category_maps(
        self,
        base: DeviceSnapshot,
        target: DeviceSnapshot,
    ) -> list[tuple[str, dict[str, object], dict[str, object]]]:
        """Transforma listas do snapshot em mapas comparaveis por categoria."""
        return [
            ("interfaces", {item.name: item.model_dump(mode="json") for item in base.interfaces}, {item.name: item.model_dump(mode="json") for item in target.interfaces}),
            ("routes", {f"{item.dst_address}|{item.gateway or ''}": item.model_dump(mode="json") for item in base.routes}, {f"{item.dst_address}|{item.gateway or ''}": item.model_dump(mode="json") for item in target.routes}),
            ("nat_rules", {f"{item.chain}|{item.action}|{item.out_interface or item.out_interface_list or 'any'}|{item.comment or ''}": item.model_dump(mode="json") for item in base.nat_rules}, {f"{item.chain}|{item.action}|{item.out_interface or item.out_interface_list or 'any'}|{item.comment or ''}": item.model_dump(mode="json") for item in target.nat_rules}),
            ("firewall_rules", {f"{index}:{item.chain}|{item.action}|{item.comment or ''}": item.model_dump(mode="json") for index, item in enumerate(base.firewall_rules, start=1)}, {f"{index}:{item.chain}|{item.action}|{item.comment or ''}": item.model_dump(mode="json") for index, item in enumerate(target.firewall_rules, start=1)}),
            ("dhcp_servers", {item.name: item.model_dump(mode="json") for item in base.dhcp_servers}, {item.name: item.model_dump(mode="json") for item in target.dhcp_servers}),
            ("dhcp_networks", {item.address: item.model_dump(mode="json") for item in base.dhcp_networks}, {item.address: item.model_dump(mode="json") for item in target.dhcp_networks}),
            ("dhcp_pools", {item.name: item.model_dump(mode="json") for item in base.dhcp_pools}, {item.name: item.model_dump(mode="json") for item in target.dhcp_pools}),
            ("dns", {"dns": base.dns.model_dump(mode="json")}, {"dns": target.dns.model_dump(mode="json")}),
            ("bridges", {item.name: item.model_dump(mode="json") for item in base.bridges}, {item.name: item.model_dump(mode="json") for item in target.bridges}),
            ("bridge_ports", {f"{item.bridge}|{item.interface}": item.model_dump(mode="json") for item in base.bridge_ports}, {f"{item.bridge}|{item.interface}": item.model_dump(mode="json") for item in target.bridge_ports}),
            ("bridge_vlans", {f"{item.bridge}|{','.join(map(str, item.vlan_ids))}": item.model_dump(mode="json") for item in base.bridge_vlans}, {f"{item.bridge}|{','.join(map(str, item.vlan_ids))}": item.model_dump(mode="json") for item in target.bridge_vlans}),
            ("vlans", {f"{item.name}|{item.vlan_id}": item.model_dump(mode="json") for item in base.vlans}, {f"{item.name}|{item.vlan_id}": item.model_dump(mode="json") for item in target.vlans}),
            ("connectivity_checks", {f"{item.check_type}|{item.target}": item.model_dump(mode="json") for item in base.connectivity_checks}, {f"{item.check_type}|{item.target}": item.model_dump(mode="json") for item in target.connectivity_checks}),
        ]

    def _diff_category(
        self,
        category: str,
        base_map: dict[str, object],
        target_map: dict[str, object],
    ) -> list[SnapshotChange]:
        """Compara dois mapas da mesma categoria e devolve alteracoes pontuais."""
        changes: list[SnapshotChange] = []
        all_keys = set(base_map) | set(target_map)
        for key in sorted(all_keys):
            if key not in base_map:
                changes.append(self._build_change(category, key, "added", None, target_map[key]))
            elif key not in target_map:
                changes.append(self._build_change(category, key, "removed", base_map[key], None))
            elif base_map[key] != target_map[key]:
                changes.append(self._build_change(category, key, "modified", base_map[key], target_map[key]))
        return changes

    def _build_change(
        self,
        category: str,
        key: str,
        change_type: str,
        before: object,
        after: object,
    ) -> SnapshotChange:
        """Padroniza a descricao de uma mudanca detectada."""
        verb = {
            "added": "foi adicionado",
            "removed": "foi removido",
            "modified": "foi alterado",
        }[change_type]
        return SnapshotChange(
            category=category,
            item_key=key,
            change_type=change_type,
            description=f"O item {key} em {category} {verb}.",
            probable_impact=self.impact_by_category.get(category, "Mudanca com impacto funcional a validar."),
            risk=self.risk_by_category.get(category, ChangeRisk.LOW),
            before=before,
            after=after,
        )
