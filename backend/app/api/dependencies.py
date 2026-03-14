"""Dependencias reutilizaveis das rotas FastAPI."""

from __future__ import annotations

from fastapi import Request

from backend.app.services.session_service import SessionService


def get_session_service(request: Request) -> SessionService:
    """Recupera o servico principal previamente armazenado no estado da app."""
    return request.app.state.session_service
