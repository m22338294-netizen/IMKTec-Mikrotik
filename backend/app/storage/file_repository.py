"""Repositorio local baseado em arquivos JSON.

O objetivo aqui nao e ser um banco relacional completo, e sim manter a
persistencia simples, transparente e facil de inspecionar em campo.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TypeVar

from pydantic import BaseModel

from backend.app.core.config import Settings
from backend.app.models.domain import AnalysisResult, DeviceSnapshot, GeneratedReport, SessionRecord

ModelT = TypeVar("ModelT", bound=BaseModel)


class FileRepository:
    """Salva e carrega entidades do sistema em disco local."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def save_session(self, session: SessionRecord) -> None:
        """Salva os metadados da sessao."""
        self._ensure_session_dirs(session.session_id)
        self._write_model(self._session_dir(session.session_id) / "session.json", session)

    def load_session(self, session_id: str) -> SessionRecord:
        """Le os metadados da sessao."""
        return self._read_model(self._session_dir(session_id) / "session.json", SessionRecord)

    def save_snapshot(self, session_id: str, snapshot: DeviceSnapshot) -> None:
        """Persiste um snapshot individual da sessao."""
        path = self._session_dir(session_id) / "snapshots" / f"{snapshot.snapshot_id}.json"
        self._write_model(path, snapshot)

    def load_snapshot(self, session_id: str, snapshot_id: str) -> DeviceSnapshot:
        """Carrega um snapshot especifico."""
        return self._read_model(
            self._session_dir(session_id) / "snapshots" / f"{snapshot_id}.json",
            DeviceSnapshot,
        )

    def save_analysis(self, session_id: str, analysis: AnalysisResult) -> None:
        """Persiste o resultado de analise associado a uma sessao."""
        path = self._session_dir(session_id) / "analyses" / f"{analysis.analysis_id}.json"
        self._write_model(path, analysis)

    def load_analysis(self, session_id: str, analysis_id: str) -> AnalysisResult:
        """Carrega uma analise especifica."""
        return self._read_model(
            self._session_dir(session_id) / "analyses" / f"{analysis_id}.json",
            AnalysisResult,
        )

    def save_report_metadata(self, session_id: str, report: GeneratedReport) -> None:
        """Persiste apenas os metadados do relatorio gerado."""
        path = self._session_dir(session_id) / "reports" / f"{report.report_id}.json"
        self._write_model(path, report)

    def load_report_metadata(self, session_id: str, report_id: str) -> GeneratedReport:
        """Carrega os metadados do relatorio."""
        return self._read_model(
            self._session_dir(session_id) / "reports" / f"{report_id}.json",
            GeneratedReport,
        )

    def _session_dir(self, session_id: str) -> Path:
        """Resolve o diretorio local reservado para uma sessao."""
        return self.settings.runtime_sessions_dir / session_id

    def _ensure_session_dirs(self, session_id: str) -> None:
        """Cria a arvore de pastas da sessao quando necessario."""
        session_dir = self._session_dir(session_id)
        for directory in (
            session_dir,
            session_dir / "snapshots",
            session_dir / "analyses",
            session_dir / "reports",
        ):
            directory.mkdir(parents=True, exist_ok=True)

    def _write_model(self, path: Path, model: BaseModel) -> None:
        """Escreve um modelo Pydantic como JSON legivel em disco."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(model.model_dump(mode="json"), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _read_model(self, path: Path, model_type: type[ModelT]) -> ModelT:
        """Le um JSON do disco e o reconstrói como modelo tipado."""
        if not path.exists():
            raise FileNotFoundError(f"Arquivo nao encontrado: {path}")
        raw = json.loads(path.read_text(encoding="utf-8"))
        return model_type.model_validate(raw)
