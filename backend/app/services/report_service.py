"""Servico de orquestracao da geracao de relatorios locais."""

from __future__ import annotations

from datetime import datetime, timezone

from backend.app.core.config import Settings
from backend.app.models.domain import (
    AnalysisResult,
    ComparisonResult,
    DeviceSnapshot,
    GeneratedReport,
    ReportFile,
    SessionRecord,
)
from backend.app.reporting.renderer import ReportRenderer
from backend.app.storage.file_repository import FileRepository


class ReportService:
    """Coordena nomes de arquivos, renderizacao e persistencia do relatorio."""

    def __init__(
        self,
        settings: Settings,
        repository: FileRepository,
        renderer: ReportRenderer | None = None,
    ) -> None:
        self.settings = settings
        self.repository = repository
        self.renderer = renderer or ReportRenderer()

    def generate(
        self,
        session: SessionRecord,
        snapshot: DeviceSnapshot,
        analysis: AnalysisResult,
        comparison: ComparisonResult | None,
        formats: list[str],
        actions_applied: list[str],
    ) -> GeneratedReport:
        """Gera os formatos solicitados e persiste seus metadados."""
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        # O nome do arquivo precisa ser seguro para disco e razoavelmente legivel.
        safe_label = "".join(character if character.isalnum() or character in {"-", "_"} else "-" for character in session.device_label.lower()).strip("-") or "mikrotik"
        stem = f"{timestamp}-{safe_label}-{session.session_id[:8]}"

        files: list[ReportFile] = []
        preview_markdown: str | None = None
        # Cada formato e gerado separadamente para o tecnico poder consumir o mais conveniente.
        for format_name in formats:
            path = self.settings.reports_dir / f"{stem}.{format_name}"
            content = self._render_content(
                format_name=format_name,
                session=session,
                snapshot=snapshot,
                analysis=analysis,
                comparison=comparison,
                actions_applied=actions_applied,
            )
            path.write_text(content, encoding="utf-8")
            files.append(
                ReportFile(
                    format=format_name,
                    path=str(path),
                    public_url=f"/api/artifacts/reports/{path.name}",
                )
            )
            if format_name == "md":
                preview_markdown = content

        report = GeneratedReport(
            session_id=session.session_id,
            files=files,
            preview_markdown=preview_markdown,
        )
        self.repository.save_report_metadata(session.session_id, report)
        return report

    def _render_content(
        self,
        format_name: str,
        session: SessionRecord,
        snapshot: DeviceSnapshot,
        analysis: AnalysisResult,
        comparison: ComparisonResult | None,
        actions_applied: list[str],
    ) -> str:
        """Despacha a renderizacao para o metodo adequado do renderer."""
        if format_name == "json":
            return self.renderer.render_json(session, snapshot, analysis, comparison, actions_applied)
        if format_name == "md":
            return self.renderer.render_markdown(session, snapshot, analysis, comparison, actions_applied)
        if format_name == "html":
            return self.renderer.render_html(session, snapshot, analysis, comparison, actions_applied)
        raise ValueError(f"Formato de relatorio nao suportado: {format_name}")
