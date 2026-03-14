"""Schemas de entrada e saida da API.

Este modulo descreve o contrato minimo esperado pelo frontend para abrir sessoes,
atualizar snapshots e gerar relatorios.
"""

from __future__ import annotations

from pydantic import BaseModel, Field, SecretStr, model_validator

from backend.app.models.domain import ConnectionMode


class ConnectRequest(BaseModel):
    """Carga de abertura de sessao.

    Pode representar tanto o modo demo quanto o modo device.
    """

    mode: ConnectionMode = ConnectionMode.DEMO
    host: str | None = None
    username: str | None = None
    password: SecretStr | None = None
    port: int | None = None
    use_ssl: bool = False
    verify_ssl: bool = False
    demo_dataset: str | None = None

    @model_validator(mode="after")
    def validate_for_mode(self) -> "ConnectRequest":
        """Aplica validacoes adicionais quando a conexao for com um MikroTik real."""
        if self.mode == ConnectionMode.DEVICE:
            if not self.host:
                raise ValueError("O host do MikroTik e obrigatorio no modo device.")
            if not self.username:
                raise ValueError("O usuario do MikroTik e obrigatorio no modo device.")
        return self


class RefreshRequest(BaseModel):
    """Payload de releitura da sessao.

    No modo demo, permite inclusive trocar o dataset para simular antes/depois.
    """

    demo_dataset: str | None = None


class ReportRequest(BaseModel):
    """Payload para geracao dos arquivos de relatorio locais."""

    formats: list[str] = Field(default_factory=lambda: ["json", "md", "html"])
    actions_applied: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_formats(self) -> "ReportRequest":
        """Garante que apenas formatos suportados sejam solicitados."""
        supported = {"json", "md", "html"}
        invalid = [item for item in self.formats if item not in supported]
        if invalid:
            raise ValueError(f"Formatos de relatorio invalidos: {', '.join(invalid)}")
        return self


class ErrorResponse(BaseModel):
    """Schema simples para respostas de erro da API."""

    detail: str
