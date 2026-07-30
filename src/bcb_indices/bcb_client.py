"""Cliente HTTP puro da API SGS/BCB — sem regra de negócio, fácil de mockar."""

from __future__ import annotations

import time
from datetime import date, datetime, timedelta

import requests

from . import config
from .models import MonthlyPoint


class BCBAPIError(Exception):
    """Erro genérico ao consultar a API SGS/BCB."""


class BCBTimeoutError(BCBAPIError):
    """Timeout ou erro de conexão ao consultar a API."""


class BCBEmptyResponseError(BCBAPIError):
    """A API respondeu com sucesso, mas sem nenhum ponto de dado."""


class BCBUnexpectedFormatError(BCBAPIError):
    """O schema do JSON retornado não é o esperado."""


def fetch_raw_series(sgs_code: int, n: int = config.MONTHS_FETCHED) -> list[MonthlyPoint]:
    """Busca os últimos `n` meses da série `sgs_code` na API SGS/BCB.

    Usa o endpoint com intervalo de datas (o endpoint `/dados/ultimos/{n}` tem
    um limite de 20 registros imposto pela própria API do BCB). Faz retry com
    backoff exponencial em timeout/erro de conexão/5xx. Não faz retry em 4xx
    (indica código de série inválido).
    """
    data_inicial = _months_ago(n)
    data_final = date.today()
    url = config.SGS_BASE_URL.format(
        codigo=sgs_code,
        data_inicial=data_inicial.strftime("%d/%m/%Y"),
        data_final=data_final.strftime("%d/%m/%Y"),
    )

    last_exc: Exception | None = None
    for attempt in range(config.MAX_RETRIES):
        try:
            response = requests.get(url, timeout=config.REQUEST_TIMEOUT_SECONDS)
        except (requests.ConnectionError, requests.Timeout) as exc:
            last_exc = exc
            _sleep_backoff(attempt)
            continue

        if 400 <= response.status_code < 500:
            raise BCBAPIError(
                f"Código de série SGS inválido ou requisição rejeitada "
                f"(HTTP {response.status_code}) para sgs_code={sgs_code}"
            )
        if response.status_code >= 500:
            last_exc = BCBAPIError(f"HTTP {response.status_code} do servidor SGS/BCB")
            _sleep_backoff(attempt)
            continue

        return _parse_series(response.json())

    raise BCBTimeoutError(
        f"Falha ao buscar série sgs_code={sgs_code} após {config.MAX_RETRIES} tentativas: {last_exc}"
    ) from last_exc


def _sleep_backoff(attempt: int) -> None:
    time.sleep(config.BACKOFF_BASE_SECONDS**attempt)


def _months_ago(n: int, from_date: date | None = None) -> date:
    """Retorna a data de `n` meses atrás, com folga de alguns dias de margem."""
    base = from_date or date.today()
    return base - timedelta(days=int(n * 30.44) + 5)


def _parse_series(payload: object) -> list[MonthlyPoint]:
    if not isinstance(payload, list):
        raise BCBUnexpectedFormatError(f"Esperava uma lista JSON, recebeu {type(payload).__name__}")
    if not payload:
        raise BCBEmptyResponseError("A API retornou uma lista vazia de pontos")

    points: list[MonthlyPoint] = []
    for item in payload:
        try:
            raw_date = item["data"]
            raw_value = item["valor"]
            parsed_date = datetime.strptime(raw_date, "%d/%m/%Y").date()
            points.append(MonthlyPoint(date=parsed_date, value=float(raw_value)))
        except (KeyError, TypeError, ValueError) as exc:
            raise BCBUnexpectedFormatError(f"Item inesperado no payload da série: {item!r}") from exc

    points.sort(key=lambda p: p.date)
    return points
