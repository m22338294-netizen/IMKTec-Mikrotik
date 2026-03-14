"""Funcoes auxiliares para interpretar dados de rede vindos do RouterOS.

Como o RouterOS costuma entregar muitos campos como texto, este modulo centraliza
normalizacao de booleanos, listas, VLANs e enderecamento IP.
"""

from __future__ import annotations

from ipaddress import IPv4Address, IPv4Interface, IPv4Network, ip_address, ip_interface, ip_network


def routeros_bool(value: object) -> bool:
    """Converte varias representacoes do RouterOS para booleano Python."""
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in {"true", "yes", "on", "enabled", "running", "bound"}


def split_csv(value: object) -> list[str]:
    """Divide campos CSV ou listas em uma lista limpa de strings."""
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    raw = str(value).replace(";", ",")
    return [item.strip() for item in raw.split(",") if item.strip()]


def parse_vlan_ids(value: object) -> list[int]:
    """Expande IDs de VLAN em texto para uma lista de inteiros sem duplicidade."""
    result: list[int] = []
    for item in split_csv(value):
        if "-" in item:
            start_raw, end_raw = item.split("-", 1)
            try:
                start = int(start_raw)
                end = int(end_raw)
            except ValueError:
                continue
            result.extend(range(start, end + 1))
        else:
            try:
                result.append(int(item))
            except ValueError:
                continue
    return sorted(set(result))


def parse_ipv4_interface(address_value: str | None) -> IPv4Interface | None:
    """Converte um endereco CIDR em IPv4Interface, retornando None em caso invalido."""
    if not address_value:
        return None
    try:
        return ip_interface(address_value)
    except ValueError:
        return None


def parse_ipv4_network(cidr: str | None) -> IPv4Network | None:
    """Converte um CIDR para IPv4Network sem exigir mascara estrita."""
    if not cidr:
        return None
    try:
        return ip_network(cidr, strict=False)
    except ValueError:
        return None


def parse_ip_range(range_value: str) -> tuple[IPv4Address, IPv4Address] | None:
    """Converte um range simples do RouterOS para um par inicio/fim."""
    if "-" in range_value:
        start_raw, end_raw = range_value.split("-", 1)
    else:
        start_raw = end_raw = range_value

    try:
        start = ip_address(start_raw.strip())
        end = ip_address(end_raw.strip())
    except ValueError:
        return None

    if not isinstance(start, IPv4Address) or not isinstance(end, IPv4Address):
        return None
    return start, end


def range_within_network(range_value: str, network_cidr: str | None) -> bool:
    """Verifica se um range DHCP cabe por completo dentro de uma rede."""
    network = parse_ipv4_network(network_cidr)
    bounds = parse_ip_range(range_value)
    if network is None or bounds is None:
        return False
    start, end = bounds
    return start in network and end in network


def ip_belongs_to_network(ip_value: str | None, network_cidr: str | None) -> bool:
    """Verifica se um IP pertence a uma rede informada em CIDR."""
    if not ip_value or not network_cidr:
        return False
    try:
        return ip_address(ip_value) in ip_network(network_cidr, strict=False)
    except ValueError:
        return False


def guess_interface_role(interface_name: str) -> str:
    """Aplica heuristica simples para classificar uma interface como WAN ou LAN."""
    name = interface_name.lower()
    if any(token in name for token in ("wan", "internet", "pppoe", "lte")):
        return "wan"
    if name in {"ether1", "sfp1"}:
        return "wan"
    if any(token in name for token in ("lan", "bridge", "local", "corp", "office")):
        return "lan"
    return "unknown"


def sanitize_value(value: object) -> str | None:
    """Normaliza texto vindo do RouterOS, removendo vazios e espacos laterais."""
    if value is None:
        return None
    text = str(value).strip()
    return text or None
