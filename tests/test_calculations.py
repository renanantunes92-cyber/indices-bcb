from datetime import date

import pytest

from src.bcb_indices.calculations import compute_accumulated_12m, latest_and_previous_12m
from src.bcb_indices.models import Accumulated12MPoint, MonthlyPoint


def _monthly_points(values: list[float]) -> list[MonthlyPoint]:
    return [MonthlyPoint(date=date(2024, (i % 12) + 1, 1), value=v) for i, v in enumerate(values)]


def test_returns_empty_when_fewer_than_12_months():
    points = _monthly_points([0.5] * 11)
    assert compute_accumulated_12m(points) == []


def test_exact_12_months_window_matches_expected_compound():
    points = _monthly_points([1.0] * 12)
    result = compute_accumulated_12m(points)
    assert len(result) == 1
    # (1.01^12 - 1) * 100
    expected = ((1.01**12) - 1) * 100
    assert result[0].value == pytest.approx(expected)
    assert result[0].date == points[-1].date


def test_sliding_window_produces_one_point_per_extra_month():
    points = _monthly_points([0.5] * 13)
    result = compute_accumulated_12m(points)
    assert len(result) == 2
    assert result[0].date == points[11].date
    assert result[1].date == points[12].date


def test_handles_negative_values():
    points = _monthly_points([-1.0] * 12)
    result = compute_accumulated_12m(points)
    expected = ((0.99**12) - 1) * 100
    assert result[0].value == pytest.approx(expected)


def test_latest_and_previous_12m_with_two_points():
    acc = [
        Accumulated12MPoint(date=date(2026, 5, 1), value=4.0),
        Accumulated12MPoint(date=date(2026, 6, 1), value=4.5),
    ]
    current, previous = latest_and_previous_12m(acc)
    assert current.value == 4.5
    assert previous.value == 4.0


def test_latest_and_previous_12m_with_one_point():
    acc = [Accumulated12MPoint(date=date(2026, 6, 1), value=4.5)]
    current, previous = latest_and_previous_12m(acc)
    assert current.value == 4.5
    assert previous is None


def test_latest_and_previous_12m_empty():
    current, previous = latest_and_previous_12m([])
    assert current is None
    assert previous is None
