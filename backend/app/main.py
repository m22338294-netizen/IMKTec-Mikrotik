"""Ponto de entrada do backend FastAPI.

Este arquivo monta todos os servicos centrais, registra as rotas HTTP e publica
pastas locais de relatorio e backup como arquivos estaticos.
"""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.analyzers.diagnosis_engine import DiagnosisEngine
from backend.app.api.routes.artifacts import router as artifacts_router
from backend.app.api.routes.health import router as health_router
from backend.app.api.routes.sessions import router as sessions_router
from backend.app.core.config import settings
from backend.app.core.logging import configure_logging
from backend.app.services.backup_service import BackupService
from backend.app.services.comparison_service import ComparisonService
from backend.app.services.connectors.demo_connector import DemoConnector
from backend.app.services.connectors.mikrotik_connector import MikroTikConnector
from backend.app.services.report_service import ReportService
from backend.app.services.session_service import SessionService
from backend.app.storage.file_repository import FileRepository

# Garante que a estrutura de pastas exista antes de qualquer acesso a disco.
settings.ensure_directories()
# O logger e criado cedo para capturar problemas ja na fase de bootstrap.
logger = configure_logging(settings.logs_dir)

# Abaixo montamos manualmente o grafo de dependencias do backend.
# Para o MVP isso e suficiente e mantem o projeto simples de entender.
repository = FileRepository(settings)
diagnosis_engine = DiagnosisEngine()
comparison_service = ComparisonService()
backup_service = BackupService(settings)
report_service = ReportService(settings, repository)
connectors = {
    DemoConnector.mode: DemoConnector(settings),
    MikroTikConnector.mode: MikroTikConnector(),
}
session_service = SessionService(
    repository=repository,
    diagnosis_engine=diagnosis_engine,
    comparison_service=comparison_service,
    backup_service=backup_service,
    report_service=report_service,
    connectors=connectors,
    logger=logger,
)

# Instancia principal da API HTTP local.
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS liberado apenas para o frontend local previsto pelo projeto.
app.add_middleware(
    CORSMiddleware,
    allow_origins=list(settings.allowed_origins),
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=False,
)

# O SessionService fica no estado da app para ser recuperado pelas dependencias.
app.state.session_service = session_service
# Registramos as rotas de saude, sessao e artefatos.
app.include_router(health_router)
app.include_router(artifacts_router)
app.include_router(sessions_router)
# Exponibilizamos os artefatos locais para o frontend abrir os relatorios.
app.mount("/reports", StaticFiles(directory=settings.reports_dir), name="reports")
app.mount("/backups", StaticFiles(directory=settings.backups_dir), name="backups")
