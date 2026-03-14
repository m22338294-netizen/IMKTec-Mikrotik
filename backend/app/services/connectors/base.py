"""Contrato base para conectores do sistema."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from backend.app.models.domain import ConnectionMode, DemoDatasetInfo, DeviceSnapshot


@dataclass(slots=True)
class ConnectionContext:
    """Contexto minimo necessario para qualquer leitura de snapshot."""

    mode: ConnectionMode
    host: str | None = None
    username: str | None = None
    password: str | None = None
    port: int | None = None
    use_ssl: bool = False
    verify_ssl: bool = False
    demo_dataset: str | None = None


class BaseConnector(ABC):
    """Interface comum entre conectores demo e conectores reais."""

    mode: ConnectionMode

    @abstractmethod
    def load_snapshot(self, context: ConnectionContext) -> DeviceSnapshot:
        """Le o estado atual do alvo e devolve um snapshot normalizado."""
        raise NotImplementedError

    def export_configuration(self, context: ConnectionContext) -> str | None:
        """Opcionalmente devolve um export textual da configuracao."""
        return None

    def list_datasets(self) -> list[DemoDatasetInfo]:
        """Opcionalmente devolve datasets suportados pelo conector."""
        return []
