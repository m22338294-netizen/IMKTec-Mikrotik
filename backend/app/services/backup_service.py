"""Servico responsavel por materializar backups locais."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from backend.app.core.config import Settings
from backend.app.models.domain import DeviceSnapshot, SessionRecord


class BackupService:
    """Gera artefatos de backup antes de qualquer acao mais sensivel."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def create_backup(
        self,
        session: SessionRecord,
        snapshot: DeviceSnapshot,
        export_text: str | None = None,
    ) -> list[Path]:
        """Cria um conjunto de arquivos de backup para a sessao atual."""
        created_files: list[Path] = []
        session_dir = self.settings.backups_dir / session.session_id
        session_dir.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")

        # Sempre salvamos o snapshot normalizado em JSON para consulta futura.
        snapshot_path = session_dir / f"{timestamp}-snapshot.json"
        snapshot_path.write_text(
            json.dumps(snapshot.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        created_files.append(snapshot_path)

        # Tambem geramos uma representacao textual resumida da configuracao.
        normalized_export = session_dir / f"{timestamp}-normalized-export.txt"
        normalized_export.write_text(self._render_normalized_export(snapshot), encoding="utf-8")
        created_files.append(normalized_export)

        # Quando o conector consegue exportar algo parecido com RouterOS, preservamos tambem.
        if export_text:
            routeros_export = session_dir / f"{timestamp}-routeros-export.rsc"
            routeros_export.write_text(export_text, encoding="utf-8")
            created_files.append(routeros_export)

        return created_files

    def _render_normalized_export(self, snapshot: DeviceSnapshot) -> str:
        """Cria um export textual simplificado para leitura humana e diff rapido."""
        lines = [
            f"# Backup logico do snapshot {snapshot.snapshot_id}",
            f"# Identidade: {snapshot.system.identity}",
            f"# Capturado em: {snapshot.captured_at.isoformat()}",
            "",
            "/interface",
        ]
        lines.extend(
            f"add name={interface.name} type={interface.type or 'unknown'} disabled={'yes' if interface.disabled else 'no'}"
            for interface in snapshot.interfaces
        )
        lines.append("")
        lines.append("/ip address")
        lines.extend(
            f"add address={address.address} interface={address.interface}"
            for address in snapshot.ip_addresses
        )
        lines.append("")
        lines.append("/ip route")
        lines.extend(
            f"add dst-address={route.dst_address} gateway={route.gateway or 'unknown'}"
            for route in snapshot.routes
        )
        return "\n".join(lines)
