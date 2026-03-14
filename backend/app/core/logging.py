"""Configuracao do logger principal da aplicacao."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


def configure_logging(log_dir: Path) -> logging.Logger:
    """Inicializa um logger com saida em console e arquivo rotativo.

    O objetivo aqui e facilitar troubleshooting local sem depender de ferramentas
    externas de observabilidade.
    """

    log_dir.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("mikrotik_assistant")

    # Evita duplicar handlers quando o modulo e recarregado pelo modo --reload.
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        "%Y-%m-%d %H:%M:%S",
    )

    # Handler de console para facilitar acompanhamento durante o desenvolvimento.
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # Handler em arquivo para reter historico local de execucao.
    file_handler = RotatingFileHandler(
        log_dir / "assistant.log",
        maxBytes=1_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    file_handler.setFormatter(formatter)

    logger.addHandler(console_handler)
    logger.addHandler(file_handler)
    logger.propagate = False
    return logger
