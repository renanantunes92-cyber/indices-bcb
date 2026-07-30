from datetime import date, datetime
from unittest.mock import patch

from src.bcb_indices import bcb_client, data_service
from src.bcb_indices.models import IndiceCacheEntry, IndiceConfig, MonthlyPoint

TEST_INDICES = {
    "IPCA": IndiceConfig("IPCA", "IPCA (IBGE)", 433, "IBGE via SGS/BCB"),
    "IGPM": IndiceConfig("IGPM", "IGP-M (FGV)", 189, "FGV via SGS/BCB"),
}


def _monthly(values):
    return [MonthlyPoint(date=date(2025, (i % 12) + 1, 1), value=v) for i, v in enumerate(values)]


def test_refresh_index_success_computes_accumulated():
    cfg = TEST_INDICES["IPCA"]
    with patch.object(bcb_client, "fetch_raw_series", return_value=_monthly([1.0] * 12)):
        entry = data_service.refresh_index(cfg, previous=None)

    assert entry.fetch_status == "ok"
    assert len(entry.accumulated_12m) == 1
    assert entry.fetch_error is None


def test_refresh_index_failure_preserves_previous_data():
    cfg = TEST_INDICES["IPCA"]
    previous = IndiceCacheEntry(
        label=cfg.label,
        sgs_code=cfg.sgs_code,
        monthly=_monthly([0.5] * 12),
        accumulated_12m=[],
        fetch_status="ok",
        fetch_error=None,
        fetched_at=datetime(2026, 7, 1),
    )
    with patch.object(bcb_client, "fetch_raw_series", side_effect=bcb_client.BCBTimeoutError("timeout")):
        entry = data_service.refresh_index(cfg, previous=previous)

    assert entry.fetch_status == "error"
    assert entry.monthly == previous.monthly  # dado antigo preservado
    assert "timeout" in entry.fetch_error


def test_refresh_index_failure_without_previous_marks_never_fetched():
    cfg = TEST_INDICES["IPCA"]
    with patch.object(bcb_client, "fetch_raw_series", side_effect=bcb_client.BCBTimeoutError("timeout")):
        entry = data_service.refresh_index(cfg, previous=None)

    assert entry.fetch_status == "never_fetched"
    assert entry.monthly == []


def test_refresh_all_partial_failure(tmp_path):
    cache_path = tmp_path / "cache.json"

    def fake_fetch(sgs_code, n=36):
        if sgs_code == 433:  # IPCA ok
            return _monthly([1.0] * 12)
        raise bcb_client.BCBTimeoutError("fora do ar")

    with patch.object(bcb_client, "fetch_raw_series", side_effect=fake_fetch):
        report = data_service.refresh_all(indices=TEST_INDICES, cache_path=cache_path)

    assert report.ok == ["IPCA"]
    assert report.failed == [("IGPM", "fora do ar")]
    assert cache_path.exists()


def test_refresh_all_total_failure_still_saves_cache(tmp_path):
    cache_path = tmp_path / "cache.json"
    with patch.object(bcb_client, "fetch_raw_series", side_effect=bcb_client.BCBTimeoutError("fora do ar")):
        report = data_service.refresh_all(indices=TEST_INDICES, cache_path=cache_path)

    assert report.ok == []
    assert len(report.failed) == 2
    assert cache_path.exists()
