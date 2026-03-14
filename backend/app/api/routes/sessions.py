"""Rotas ligadas ao fluxo principal de sessao do assistente."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from backend.app.api.dependencies import get_session_service
from backend.app.models.domain import ComparisonResult, DemoDatasetInfo, DiagnosticIssue, GeneratedReport, SessionBundle
from backend.app.schemas.api import ConnectRequest, RefreshRequest, ReportRequest
from backend.app.services.session_service import SessionService

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


@router.get("/datasets", response_model=list[DemoDatasetInfo])
def list_demo_datasets(service: SessionService = Depends(get_session_service)) -> list[DemoDatasetInfo]:
    """Lista os datasets demo disponiveis para o modo offline."""
    return service.list_demo_datasets()


@router.post("", response_model=SessionBundle, status_code=status.HTTP_201_CREATED)
def create_session(
    payload: ConnectRequest,
    service: SessionService = Depends(get_session_service),
) -> SessionBundle:
    """Cria uma nova sessao a partir de um dispositivo real ou dataset demo."""
    try:
        return service.create_session(payload)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{session_id}", response_model=SessionBundle)
def get_session(session_id: str, service: SessionService = Depends(get_session_service)) -> SessionBundle:
    """Retorna o bundle atual de uma sessao ja criada."""
    try:
        return service.get_session_bundle(session_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{session_id}/refresh", response_model=SessionBundle)
def refresh_session(
    session_id: str,
    payload: RefreshRequest,
    service: SessionService = Depends(get_session_service),
) -> SessionBundle:
    """Atualiza a leitura do dispositivo ou troca o dataset em uma sessao demo."""
    try:
        return service.refresh_session(session_id, payload)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(exc)) from exc


@router.get("/{session_id}/diagnostics/{issue_id}", response_model=DiagnosticIssue)
def get_diagnostic(
    session_id: str,
    issue_id: str,
    service: SessionService = Depends(get_session_service),
) -> DiagnosticIssue:
    """Retorna o detalhe de um diagnostico especifico da sessao."""
    try:
        return service.get_diagnostic(session_id, issue_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/{session_id}/reports", response_model=GeneratedReport)
def generate_report(
    session_id: str,
    payload: ReportRequest,
    service: SessionService = Depends(get_session_service),
) -> GeneratedReport:
    """Gera arquivos de relatorio locais para a sessao informada."""
    try:
        return service.generate_report(session_id, payload)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get("/{session_id}/compare", response_model=ComparisonResult | None)
def compare_current_state(
    session_id: str,
    service: SessionService = Depends(get_session_service),
) -> ComparisonResult | None:
    """Retorna a comparacao entre o snapshot atual e o anterior, quando existir."""
    try:
        return service.compare_current_state(session_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
