"""Conector offline baseado em datasets locais."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from backend.app.core.config import Settings
from backend.app.models.domain import ConnectionMode, DemoDatasetInfo, DeviceSnapshot, new_id
from backend.app.services.connectors.base import BaseConnector, ConnectionContext


class DemoConnector(BaseConnector):
    """Le snapshots de arquivos locais para demonstracao sem MikroTik real."""

    mode = ConnectionMode.DEMO

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def list_datasets(self) -> list[DemoDatasetInfo]:
        """Carrega o catalogo de datasets demo disponiveis."""
        catalog_path = self.settings.demo_dir / "catalog.json"
        if not catalog_path.exists():
            return []
        raw = json.loads(catalog_path.read_text(encoding="utf-8"))
        return [DemoDatasetInfo.model_validate(item) for item in raw]

    def load_snapshot(self, context: ConnectionContext) -> DeviceSnapshot:
        """Le um dataset demo e atualiza seus metadados dinamicos de captura."""
        dataset_name = context.demo_dataset or self.settings.default_demo_dataset
        snapshot_path = self.settings.demo_dir / f"{dataset_name}.json"
        if not snapshot_path.exists():
            raise FileNotFoundError(f"Dataset demo '{dataset_name}' nao encontrado em {snapshot_path}.")

        raw = json.loads(snapshot_path.read_text(encoding="utf-8"))
        snapshot = DeviceSnapshot.model_validate(raw)
        # O snapshot original do arquivo e reaproveitado, mas com ID e horario novos.
        return snapshot.model_copy(
            update={
                "snapshot_id": new_id(),
                "captured_at": datetime.now(timezone.utc),
                "source_mode": ConnectionMode.DEMO,
                "source_name": dataset_name,
            }
        )

    def export_configuration(self, context: ConnectionContext) -> str | None:
        """Retorna um export .rsc do dataset ou uma versao textual simplificada."""
        dataset_name = context.demo_dataset or self.settings.default_demo_dataset
        export_path = self.settings.demo_dir / f"{dataset_name}.rsc"
        if export_path.exists():
            return export_path.read_text(encoding="utf-8")
        snapshot = self.load_snapshot(context)
        lines = [
            f"# Export normalizado local do dataset demo {dataset_name}",
            f"# Identity: {snapshot.system.identity}",
            "",
            "/interface print",
        ]
        lines.extend(f"# {interface.name} ({interface.type or 'desconhecido'})" for interface in snapshot.interfaces)
        return "\n".join(lines)
