"""Orquestra fetch + cálculo + merge com cache anterior, isolando app.py e update_data.py."""

from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from . import bcb_client, cache_store, config
from .calculations import compute_accumulated_12m
from .models import CacheData, IndiceCacheEntry, IndiceConfig, RefreshReport

logger = logging.getLogger(__name__)


def refresh_index(cfg: IndiceConfig, previous: IndiceCacheEntry | None) -> IndiceCacheEntry:
    """Busca um índice na API. Em falha, preserva o dado anterior em cache (se houver)."""
    now = datetime.now()
    try:
        monthly = bcb_client.fetch_raw_series(cfg.sgs_code)
        accumulated = compute_accumulated_12m(monthly)
        return IndiceCacheEntry(
            label=cfg.label,
            sgs_code=cfg.sgs_code,
            monthly=monthly,
            accumulated_12m=accumulated,
            fetch_status="ok",
            fetch_error=None,
            fetched_at=now,
        )
    except bcb_client.BCBAPIError as exc:
        logger.warning("Falha ao atualizar %s: %s", cfg.key, exc)
        if previous is not None:
            return IndiceCacheEntry(
                label=cfg.label,
                sgs_code=cfg.sgs_code,
                monthly=previous.monthly,
                accumulated_12m=previous.accumulated_12m,
                fetch_status="error",
                fetch_error=str(exc),
                fetched_at=previous.fetched_at,
            )
        return IndiceCacheEntry(
            label=cfg.label,
            sgs_code=cfg.sgs_code,
            monthly=[],
            accumulated_12m=[],
            fetch_status="never_fetched",
            fetch_error=str(exc),
            fetched_at=None,
        )


def refresh_all(
    indices: dict[str, IndiceConfig] = config.INDICES,
    cache_path: Path = config.CACHE_PATH,
) -> RefreshReport:
    """Atualiza todos os índices, faz merge com o cache existente e grava no disco."""
    cache = cache_store.load_cache(cache_path)
    now = datetime.now()
    report = RefreshReport(timestamp=now)

    for key, cfg in indices.items():
        previous = cache.series.get(key)
        entry = refresh_index(cfg, previous)
        cache.series[key] = entry
        if entry.fetch_status == "ok":
            report.ok.append(key)
        else:
            report.failed.append((key, entry.fetch_error or "erro desconhecido"))

    cache.last_attempt = now
    if report.ok:
        cache.last_success = now

    cache_store.save_cache(cache, cache_path)
    return report
