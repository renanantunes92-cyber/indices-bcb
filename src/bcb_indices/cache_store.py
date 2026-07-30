"""Persistência do cache em JSON, com escrita atômica e leitura tolerante a falhas."""

from __future__ import annotations

import json
import os
from datetime import date, datetime, timedelta
from pathlib import Path

from . import config
from .models import Accumulated12MPoint, CacheData, IndiceCacheEntry, MonthlyPoint


def load_cache(path: Path = config.CACHE_PATH) -> CacheData:
    """Lê o cache do disco. Tolera arquivo ausente ou corrompido, retornando cache vazio."""
    if not path.exists():
        return CacheData()

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return CacheData()

    try:
        return _from_dict(raw)
    except (KeyError, TypeError, ValueError):
        return CacheData()


def save_cache(data: CacheData, path: Path = config.CACHE_PATH) -> None:
    """Grava o cache atomicamente: escreve em .tmp e faz os.replace() para o destino final."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(json.dumps(_to_dict(data), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp_path, path)


def is_stale(data: CacheData, max_age: timedelta = config.CACHE_STALE_AFTER) -> bool:
    if data.last_success is None:
        return True
    return datetime.now(data.last_success.tzinfo) - data.last_success > max_age


def _to_dict(data: CacheData) -> dict:
    return {
        "last_attempt": data.last_attempt.isoformat() if data.last_attempt else None,
        "last_success": data.last_success.isoformat() if data.last_success else None,
        "series": {key: _entry_to_dict(entry) for key, entry in data.series.items()},
    }


def _entry_to_dict(entry: IndiceCacheEntry) -> dict:
    return {
        "label": entry.label,
        "sgs_code": entry.sgs_code,
        "monthly": [{"date": p.date.isoformat(), "value": p.value} for p in entry.monthly],
        "accumulated_12m": [
            {"date": p.date.isoformat(), "value": p.value} for p in entry.accumulated_12m
        ],
        "fetch_status": entry.fetch_status,
        "fetch_error": entry.fetch_error,
        "fetched_at": entry.fetched_at.isoformat() if entry.fetched_at else None,
    }


def _from_dict(raw: dict) -> CacheData:
    return CacheData(
        last_attempt=_parse_datetime(raw.get("last_attempt")),
        last_success=_parse_datetime(raw.get("last_success")),
        series={key: _entry_from_dict(value) for key, value in raw.get("series", {}).items()},
    )


def _entry_from_dict(raw: dict) -> IndiceCacheEntry:
    return IndiceCacheEntry(
        label=raw["label"],
        sgs_code=raw["sgs_code"],
        monthly=[
            MonthlyPoint(date=date.fromisoformat(p["date"]), value=p["value"])
            for p in raw.get("monthly", [])
        ],
        accumulated_12m=[
            Accumulated12MPoint(date=date.fromisoformat(p["date"]), value=p["value"])
            for p in raw.get("accumulated_12m", [])
        ],
        fetch_status=raw.get("fetch_status", "never_fetched"),
        fetch_error=raw.get("fetch_error"),
        fetched_at=_parse_datetime(raw.get("fetched_at")),
    )


def _parse_datetime(value: str | None) -> datetime | None:
    return datetime.fromisoformat(value) if value else None
