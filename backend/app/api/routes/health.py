"""Rotas de verificacao basica de saude da aplicacao."""

from __future__ import annotations

from fastapi import APIRouter

from backend.app.core.config import settings

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health_check() -> dict[str, object]:
    """Retorna um retrato simples do backend e dos caminhos locais ativos."""
    return {
        "status": "ok",
        "mode": settings.environment,
        "app": settings.app_name,
        "version": settings.app_version,
        "storage": {
            "demo_dir": str(settings.demo_dir),
            "reports_dir": str(settings.reports_dir),
            "backups_dir": str(settings.backups_dir),
            "runtime_sessions_dir": str(settings.runtime_sessions_dir),
        },
    }
