"""Entrypoint standalone chamado pelo Windows Task Scheduler para atualizar o cache de índices."""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from src.bcb_indices import config, data_service


def configure_logging() -> None:
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(
        config.LOGS_DIR / "update.log", maxBytes=1_000_000, backupCount=3, encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    root.addHandler(handler)
    root.addHandler(logging.StreamHandler(sys.stdout))


def main() -> int:
    configure_logging()
    logging.info("Iniciando atualizacao de indices BCB")

    report = data_service.refresh_all()

    for key in report.ok:
        entry = data_service.cache_store.load_cache().series[key]
        current = entry.accumulated_12m_current
        valor = f"{current.value:.2f}%" if current else "sem dado suficiente"
        logging.info("%s: OK (acumulado 12m = %s)", key, valor)

    for key, error in report.failed:
        logging.warning("%s: FALHOU - %s", key, error)

    logging.info(
        "Atualizacao concluida: %d ok, %d falharam", len(report.ok), len(report.failed)
    )
    return 0 if not report.failed else 1


if __name__ == "__main__":
    sys.exit(main())
