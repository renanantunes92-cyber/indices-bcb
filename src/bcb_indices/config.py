"""Configuração central dos índices e parâmetros de rede/cache."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

from .models import IndiceConfig

INDICES: dict[str, IndiceConfig] = {
    "IPCA": IndiceConfig("IPCA", "IPCA (IBGE)", 433, "IBGE via SGS/BCB"),
    "IPCA15": IndiceConfig("IPCA15", "IPCA-15 (IBGE)", 7478, "IBGE via SGS/BCB"),
    "IGPM": IndiceConfig("IGPM", "IGP-M (FGV)", 189, "FGV via SGS/BCB"),
    "IPCFIPE": IndiceConfig("IPCFIPE", "IPC-Fipe (FIPE)", 193, "FIPE via SGS/BCB"),
    "IPADI": IndiceConfig("IPADI", "IPA-DI (FGV)", 225, "FGV via SGS/BCB"),
}

SGS_BASE_URL = (
    "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
    "?dataInicial={data_inicial}&dataFinal={data_final}&formato=json"
)

MONTHS_FETCHED = 36
MONTHS_FOR_12M = 12
MONTHS_DISPLAY_CHART = 24

REQUEST_TIMEOUT_SECONDS = 10
MAX_RETRIES = 3
BACKOFF_BASE_SECONDS = 2

PROJECT_ROOT = Path(__file__).resolve().parents[2]
CACHE_PATH = PROJECT_ROOT / "data" / "cache.json"
LOGS_DIR = PROJECT_ROOT / "logs"

CACHE_STALE_AFTER = timedelta(hours=30)
