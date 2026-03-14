"""Ponto de entrada do backend FastAPI.

Este arquivo monta todos os servicos centrais, registra as rotas HTTP e publica
pastas locais de relatorio e backup como arquivos estaticos.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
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


def _frontend_reserved_path(frontend_path: str) -> bool:
    """Evita que rotas tecnicas do backend caiam no fallback da SPA.

    Sem esse filtro, um erro de chamada em `/api/...` poderia devolver o
    `index.html` do frontend, o que atrapalharia bastante o diagnostico.
    """

    normalized_path = frontend_path.strip("/")
    reserved_prefixes = (
        "api",
        "docs",
        "redoc",
        "openapi.json",
        "reports",
        "backups",
    )
    return any(
        normalized_path == prefix or normalized_path.startswith(f"{prefix}/")
        for prefix in reserved_prefixes
    )


def _resolve_frontend_file(frontend_path: str) -> Path | None:
    """Resolve um arquivo do frontend compilado com seguranca.

    O retorno so e aceito se o caminho existir dentro de `frontend/dist`.
    Isso evita leitura indevida fora da pasta de build.
    """

    if not frontend_path:
        return None

    dist_dir = settings.frontend_dist_dir.resolve()
    candidate = (dist_dir / frontend_path.lstrip("/")).resolve()
    if candidate.is_file() and candidate.is_relative_to(dist_dir):
        return candidate
    return None


@app.get("/", include_in_schema=False)
@app.get("/{frontend_path:path}", include_in_schema=False)
async def serve_frontend(frontend_path: str = "") -> FileResponse:
    """Entrega a SPA compilada quando ela estiver disponivel.

    Esse fallback melhora dois cenarios:
    1. rodar apenas o backend localmente depois de um `npm run build`
    2. permitir que o deploy da demo funcione mesmo quando o frontend e o
       backend compartilham o mesmo dominio
    """

    if _frontend_reserved_path(frontend_path):
        raise HTTPException(status_code=404, detail="Not Found")

    dist_dir = settings.frontend_dist_dir
    index_file = dist_dir / "index.html"
    if not index_file.exists():
        raise HTTPException(
            status_code=404,
            detail="Frontend compilado nao encontrado. Execute o build local do frontend.",
        )

    resolved_file = _resolve_frontend_file(frontend_path)
    if resolved_file is not None:
        return FileResponse(resolved_file)

    return FileResponse(index_file)
