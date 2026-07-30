"""Matemática pura de cálculo do acumulado 12 meses — 100% testável sem rede."""

from __future__ import annotations

from .config import MONTHS_FOR_12M
from .models import Accumulated12MPoint, MonthlyPoint


def compute_accumulated_12m(
    monthly: list[MonthlyPoint], window: int = MONTHS_FOR_12M
) -> list[Accumulated12MPoint]:
    """Calcula o acumulado percentual para cada janela deslizante de `window` meses.

    `monthly` deve estar ordenado ascendente por data. Para cada janela de
    `window` meses consecutivos, compõe o fator multiplicativo
    `(1 + valor/100)` de cada mês e converte de volta para percentual:
        acumulado = (prod(1 + valor_i/100) - 1) * 100

    Se houver menos de `window` pontos, retorna lista vazia.
    """
    if len(monthly) < window:
        return []

    result: list[Accumulated12MPoint] = []
    for end in range(window, len(monthly) + 1):
        janela = monthly[end - window : end]
        fator = 1.0
        for ponto in janela:
            fator *= 1 + ponto.value / 100
        acumulado_pct = (fator - 1) * 100
        result.append(Accumulated12MPoint(date=janela[-1].date, value=acumulado_pct))

    return result


def latest_and_previous_12m(
    acc_series: list[Accumulated12MPoint],
) -> tuple[Accumulated12MPoint | None, Accumulated12MPoint | None]:
    """Retorna (mês atual, mês anterior) para exibir valor + delta no card."""
    current = acc_series[-1] if acc_series else None
    previous = acc_series[-2] if len(acc_series) >= 2 else None
    return current, previous
