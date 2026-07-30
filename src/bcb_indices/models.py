"""Dataclasses compartilhadas entre os módulos do bcb_indices."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime


@dataclass(frozen=True)
class IndiceConfig:
    key: str
    label: str
    sgs_code: int
    fonte: str


@dataclass(frozen=True)
class MonthlyPoint:
    date: date
    value: float


@dataclass(frozen=True)
class Accumulated12MPoint:
    date: date
    value: float


@dataclass
class IndiceCacheEntry:
    label: str
    sgs_code: int
    monthly: list[MonthlyPoint] = field(default_factory=list)
    accumulated_12m: list[Accumulated12MPoint] = field(default_factory=list)
    fetch_status: str = "never_fetched"  # "ok" | "error" | "never_fetched"
    fetch_error: str | None = None
    fetched_at: datetime | None = None

    @property
    def accumulated_12m_current(self) -> Accumulated12MPoint | None:
        return self.accumulated_12m[-1] if self.accumulated_12m else None

    @property
    def accumulated_12m_previous(self) -> Accumulated12MPoint | None:
        return self.accumulated_12m[-2] if len(self.accumulated_12m) >= 2 else None


@dataclass
class CacheData:
    last_attempt: datetime | None = None
    last_success: datetime | None = None
    series: dict[str, IndiceCacheEntry] = field(default_factory=dict)


@dataclass
class RefreshReport:
    ok: list[str] = field(default_factory=list)
    failed: list[tuple[str, str]] = field(default_factory=list)  # (key, error)
    timestamp: datetime | None = None
