"""Rotas para servir artefatos gerados pelo backend.

Essas rotas ajudam tanto no ambiente local quanto na demonstracao em ambientes
serverless, onde links diretos para arquivos no disco nao sao suficientes.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from backend.app.core.config import settings

router = APIRouter(prefix="/api/artifacts", tags=["artifacts"])


def _artifact_base_dir(artifact_type: str) -> Path:
    """Mapeia o tipo solicitado para sua pasta local correspondente."""
    mapping = {
        "reports": settings.reports_dir,
        "backups": settings.backups_dir,
    }
    try:
        return mapping[artifact_type]
    except KeyError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Tipo de artefato nao suportado: {artifact_type}",
        ) from exc


def _guess_media_type(path: Path) -> str:
    """Define um content-type simples com base na extensao do arquivo."""
    return {
        ".html": "text/html; charset=utf-8",
        ".json": "application/json; charset=utf-8",
        ".md": "text/markdown; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
        ".rsc": "text/plain; charset=utf-8",
    }.get(path.suffix.lower(), "application/octet-stream")


@router.get("/{artifact_type}/{relative_path:path}")
def get_artifact(artifact_type: str, relative_path: str) -> FileResponse:
    """Entrega um artefato gerado pelo backend com validacao de caminho seguro."""
    base_dir = _artifact_base_dir(artifact_type).resolve()
    requested_path = (base_dir / relative_path).resolve()

    if not requested_path.is_relative_to(base_dir):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Caminho de artefato invalido.",
        )

    if not requested_path.exists() or not requested_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Artefato nao encontrado: {relative_path}",
        )

    return FileResponse(
        requested_path,
        media_type=_guess_media_type(requested_path),
        filename=requested_path.name,
    )

