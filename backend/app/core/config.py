"""Configuracao central do backend.

Este modulo concentra caminhos locais, nomes da aplicacao e ajustes de ambiente.
Como o projeto foi desenhado para operar 100% offline, todos os caminhos apontam
para pastas locais dentro do proprio workspace.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Representa toda a configuracao fixa ou derivada do ambiente.

    O objeto e imutavel para reduzir o risco de alteracoes acidentais em runtime.
    """

    app_name: str = "MikroTik Troubleshooting Assistant"
    app_version: str = "0.1.0"
    environment: str = field(default_factory=lambda: os.getenv("MTA_ENV", "local"))
    is_serverless_demo: bool = field(default_factory=lambda: bool(os.getenv("VERCEL")))
    api_host: str = field(default_factory=lambda: os.getenv("MTA_API_HOST", "127.0.0.1"))
    api_port: int = field(default_factory=lambda: int(os.getenv("MTA_API_PORT", "8000")))
    default_demo_dataset: str = field(default_factory=lambda: os.getenv("MTA_DEMO_DATASET", "broken_office"))
    allowed_origins: tuple[str, ...] = (
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    )

    @property
    def root_dir(self) -> Path:
        """Retorna a raiz do projeto a partir da localizacao deste arquivo."""
        return Path(__file__).resolve().parents[3]

    @property
    def backend_dir(self) -> Path:
        """Retorna a pasta do backend."""
        return self.root_dir / "backend"

    @property
    def frontend_dir(self) -> Path:
        """Retorna a pasta do frontend."""
        return self.root_dir / "frontend"

    @property
    def frontend_dist_dir(self) -> Path:
        """Retorna a pasta do frontend compilado para producao/demo web."""
        return self.frontend_dir / "dist"

    @property
    def writable_root_dir(self) -> Path:
        """Retorna a base gravavel usada por sessoes, logs, backups e relatorios.

        Localmente usamos a propria raiz do projeto. Em ambientes serverless como
        a Vercel, gravamos em /tmp para evitar erros de escrita em filesystem
        somente leitura.
        """

        if self.is_serverless_demo:
            return Path(os.getenv("MTA_WRITABLE_DIR", "/tmp")) / "mikrotik-troubleshooting-assistant"
        return self.root_dir

    @property
    def data_dir(self) -> Path:
        """Retorna a pasta que concentra dados locais do projeto."""
        return self.root_dir / "data"

    @property
    def demo_dir(self) -> Path:
        """Retorna a pasta com os datasets demo usados no modo offline."""
        return self.data_dir / "demo"

    @property
    def runtime_sessions_dir(self) -> Path:
        """Retorna a pasta de persistencia local das sessoes."""
        return self.writable_root_dir / "data" / "runtime" / "sessions"

    @property
    def reports_dir(self) -> Path:
        """Retorna a pasta onde os relatorios locais sao gravados."""
        return self.writable_root_dir / "reports"

    @property
    def backups_dir(self) -> Path:
        """Retorna a pasta onde os backups locais sao salvos."""
        return self.writable_root_dir / "backups"

    @property
    def logs_dir(self) -> Path:
        """Retorna a pasta onde os logs locais do backend sao persistidos."""
        return self.writable_root_dir / "logs"

    def ensure_directories(self) -> None:
        """Garante que todas as pastas obrigatorias existam antes do bootstrap."""
        for directory in (
            self.demo_dir,
            self.runtime_sessions_dir,
            self.reports_dir,
            self.backups_dir,
            self.logs_dir,
        ):
            directory.mkdir(parents=True, exist_ok=True)


# Instancia global reaproveitada por toda a aplicacao.
settings = Settings()
