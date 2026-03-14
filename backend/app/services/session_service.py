"""Servico principal do fluxo de troubleshooting.

Este modulo coordena a vida util de uma sessao:

- abrir leitura inicial
- atualizar snapshots
- disparar analise
- salvar backups
- gerar relatorios
"""

from __future__ import annotations

import logging

from backend.app.analyzers.diagnosis_engine import DiagnosisEngine
from backend.app.models.domain import (
    ComparisonResult,
    ConnectionMode,
    DeviceSnapshot,
    DiagnosticIssue,
    SessionBundle,
    SessionRecord,
    SessionStatus,
)
from backend.app.schemas.api import ConnectRequest, RefreshRequest, ReportRequest
from backend.app.services.backup_service import BackupService
from backend.app.services.comparison_service import ComparisonService
from backend.app.services.connectors.base import BaseConnector, ConnectionContext
from backend.app.services.report_service import ReportService
from backend.app.storage.file_repository import FileRepository


class SessionService:
    """Fachada principal usada pelas rotas HTTP do backend."""

    def __init__(
        self,
        repository: FileRepository,
        diagnosis_engine: DiagnosisEngine,
        comparison_service: ComparisonService,
        backup_service: BackupService,
        report_service: ReportService,
        connectors: dict[ConnectionMode, BaseConnector],
        logger: logging.Logger,
    ) -> None:
        self.repository = repository
        self.diagnosis_engine = diagnosis_engine
        self.comparison_service = comparison_service
        self.backup_service = backup_service
        self.report_service = report_service
        self.connectors = connectors
        self.logger = logger
        # Vault em memoria: protege a senha de persistencia em disco.
        self._credential_vault: dict[str, str] = {}

    def list_demo_datasets(self):
        """Expoe os datasets demo cadastrados no conector offline."""
        return self.connectors[ConnectionMode.DEMO].list_datasets()

    def create_session(self, request: ConnectRequest) -> SessionBundle:
        """Cria uma nova sessao, executa leitura inicial e salva o estado local."""
        connector = self._connector_for(request.mode)
        context = self._context_from_request(request)
        snapshot = connector.load_snapshot(context)
        analysis = self.diagnosis_engine.analyze(snapshot)

        # A sessao armazena apenas metadados; snapshots e analises ficam em arquivos separados.
        session = SessionRecord(
            mode=request.mode,
            device_label=snapshot.system.identity,
            host=request.host,
            username=request.username,
            dataset_name=request.demo_dataset,
            port=request.port,
            use_ssl=request.use_ssl,
            verify_ssl=request.verify_ssl,
            latest_snapshot_id=snapshot.snapshot_id,
            latest_analysis_id=analysis.analysis_id,
        )
        # A persistencia local e feita logo no inicio para manter rastreabilidade.
        self.repository.save_session(session)
        self.repository.save_snapshot(session.session_id, snapshot)
        self.repository.save_analysis(session.session_id, analysis)

        # Antes de qualquer evolucao futura da sessao, criamos backup do estado atual.
        export_text = self._safe_export(connector, context)
        self.backup_service.create_backup(session, snapshot, export_text)
        if request.mode == ConnectionMode.DEVICE and request.password:
            # A senha fica apenas em memoria para permitir refresh sem gravar segredo em disco.
            self._credential_vault[session.session_id] = request.password.get_secret_value()

        self.logger.info("Sessao %s criada em modo %s", session.session_id, session.mode.value)
        return SessionBundle(session=session, snapshot=snapshot, analysis=analysis)

    def refresh_session(self, session_id: str, request: RefreshRequest) -> SessionBundle:
        """Rele o estado atual da sessao e compara com o snapshot anterior."""
        session = self.repository.load_session(session_id)
        previous_snapshot = self._load_snapshot_if_present(session, session.latest_snapshot_id)
        connector = self._connector_for(session.mode)
        context = self._context_from_session(session, request)
        snapshot = connector.load_snapshot(context)
        analysis = self.diagnosis_engine.analyze(snapshot)
        comparison = self._compare(previous_snapshot, snapshot)

        # Atualiza os ponteiros da sessao para o novo estado.
        session.previous_snapshot_id = previous_snapshot.snapshot_id if previous_snapshot else None
        session.latest_snapshot_id = snapshot.snapshot_id
        session.latest_analysis_id = analysis.analysis_id
        session.updated_at = analysis.generated_at
        session.status = SessionStatus.READY
        session.last_error = None
        if request.demo_dataset:
            session.dataset_name = request.demo_dataset
            session.device_label = snapshot.system.identity

        # Persistimos tudo de novo para manter historico local e comparavel.
        self.repository.save_session(session)
        self.repository.save_snapshot(session.session_id, snapshot)
        self.repository.save_analysis(session.session_id, analysis)

        export_text = self._safe_export(connector, context)
        self.backup_service.create_backup(session, snapshot, export_text)
        self.logger.info("Sessao %s atualizada", session.session_id)
        return SessionBundle(session=session, snapshot=snapshot, analysis=analysis, comparison=comparison)

    def get_session_bundle(self, session_id: str) -> SessionBundle:
        """Monta o bundle mais recente para o frontend renderizar a tela."""
        session = self.repository.load_session(session_id)
        snapshot = self._load_snapshot_if_present(session, session.latest_snapshot_id)
        analysis = self._load_analysis_if_present(session, session.latest_analysis_id)
        previous_snapshot = self._load_snapshot_if_present(session, session.previous_snapshot_id)
        comparison = self._compare(previous_snapshot, snapshot) if previous_snapshot and snapshot else None
        latest_report = self._load_report_if_present(session)
        return SessionBundle(
            session=session,
            snapshot=snapshot,
            analysis=analysis,
            comparison=comparison,
            latest_report=latest_report,
        )

    def get_diagnostic(self, session_id: str, issue_id: str) -> DiagnosticIssue:
        """Recupera um diagnostico especifico da analise mais recente."""
        session = self.repository.load_session(session_id)
        analysis = self._load_analysis_if_present(session, session.latest_analysis_id)
        if analysis is None:
            raise FileNotFoundError(f"Analise nao encontrada para a sessao {session_id}.")
        for issue in analysis.diagnostics:
            if issue.issue_id == issue_id:
                return issue
        raise FileNotFoundError(f"Diagnostico {issue_id} nao encontrado.")

    def generate_report(self, session_id: str, request: ReportRequest):
        """Gera os artefatos finais de relatorio para a sessao."""
        bundle = self.get_session_bundle(session_id)
        if bundle.snapshot is None or bundle.analysis is None:
            raise FileNotFoundError("Nao ha snapshot ou analise disponivel para gerar relatorio.")
        report = self.report_service.generate(
            session=bundle.session,
            snapshot=bundle.snapshot,
            analysis=bundle.analysis,
            comparison=bundle.comparison,
            formats=request.formats,
            actions_applied=request.actions_applied,
        )
        session = bundle.session.model_copy(update={"latest_report_id": report.report_id})
        self.repository.save_session(session)
        return report

    def compare_current_state(self, session_id: str) -> ComparisonResult | None:
        """Atalho usado pela rota para obter o diff atual da sessao."""
        return self.get_session_bundle(session_id).comparison

    def _connector_for(self, mode: ConnectionMode) -> BaseConnector:
        """Seleciona o conector adequado para o modo solicitado."""
        connector = self.connectors.get(mode)
        if connector is None:
            raise ValueError(f"Modo de conexao nao suportado: {mode.value}")
        return connector

    def _context_from_request(self, request: ConnectRequest) -> ConnectionContext:
        """Converte payload HTTP em contexto interno de conexao."""
        return ConnectionContext(
            mode=request.mode,
            host=request.host,
            username=request.username,
            password=request.password.get_secret_value() if request.password else None,
            port=request.port,
            use_ssl=request.use_ssl,
            verify_ssl=request.verify_ssl,
            demo_dataset=request.demo_dataset,
        )

    def _context_from_session(self, session: SessionRecord, request: RefreshRequest) -> ConnectionContext:
        """Reconstroi o contexto de leitura com base na sessao persistida."""
        password = self._credential_vault.get(session.session_id)
        if session.mode == ConnectionMode.DEVICE and password is None:
            # Como nao persistimos senha, uma reinicializacao da app exige nova conexao.
            session.status = SessionStatus.NEEDS_RECONNECT
            session.last_error = "A senha da sessao nao esta mais disponivel em memoria. Reconecte ao dispositivo."
            self.repository.save_session(session)
            raise ValueError(session.last_error)

        return ConnectionContext(
            mode=session.mode,
            host=session.host,
            username=session.username,
            password=password,
            port=session.port,
            use_ssl=session.use_ssl,
            verify_ssl=session.verify_ssl,
            demo_dataset=request.demo_dataset or session.dataset_name,
        )

    def _load_snapshot_if_present(self, session: SessionRecord, snapshot_id: str | None) -> DeviceSnapshot | None:
        """Carrega um snapshot apenas se houver ID associado."""
        if snapshot_id is None:
            return None
        return self.repository.load_snapshot(session.session_id, snapshot_id)

    def _load_analysis_if_present(self, session: SessionRecord, analysis_id: str | None):
        """Carrega uma analise apenas se houver ID associado."""
        if analysis_id is None:
            return None
        return self.repository.load_analysis(session.session_id, analysis_id)

    def _load_report_if_present(self, session: SessionRecord):
        """Carrega metadados do relatorio mais recente, quando existir."""
        if session.latest_report_id is None:
            return None
        return self.repository.load_report_metadata(session.session_id, session.latest_report_id)

    def _compare(
        self,
        previous_snapshot: DeviceSnapshot | None,
        current_snapshot: DeviceSnapshot | None,
    ) -> ComparisonResult | None:
        """Executa comparacao apenas quando ambos os snapshots existem."""
        if previous_snapshot is None or current_snapshot is None:
            return None
        return self.comparison_service.compare(previous_snapshot, current_snapshot)

    def _safe_export(self, connector: BaseConnector, context: ConnectionContext) -> str | None:
        """Tenta exportar configuracao sem derrubar o fluxo principal em caso de falha."""
        try:
            return connector.export_configuration(context)
        except Exception as exc:
            self.logger.warning("Falha ao exportar configuracao: %s", exc)
            return None
