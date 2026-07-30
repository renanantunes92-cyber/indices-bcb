from datetime import date, datetime, timedelta

from src.bcb_indices import cache_store
from src.bcb_indices.models import Accumulated12MPoint, CacheData, IndiceCacheEntry, MonthlyPoint


def _sample_cache() -> CacheData:
    entry = IndiceCacheEntry(
        label="IPCA (IBGE)",
        sgs_code=433,
        monthly=[MonthlyPoint(date=date(2026, 6, 1), value=0.16)],
        accumulated_12m=[Accumulated12MPoint(date=date(2026, 6, 1), value=4.87)],
        fetch_status="ok",
        fetch_error=None,
        fetched_at=datetime(2026, 7, 29, 6, 0, 0),
    )
    return CacheData(
        last_attempt=datetime(2026, 7, 29, 6, 0, 0),
        last_success=datetime(2026, 7, 29, 6, 0, 0),
        series={"IPCA": entry},
    )


def test_load_cache_missing_file_returns_empty(tmp_path):
    result = cache_store.load_cache(tmp_path / "does_not_exist.json")
    assert result.series == {}
    assert result.last_success is None


def test_load_cache_corrupted_file_returns_empty(tmp_path):
    path = tmp_path / "cache.json"
    path.write_text("{not valid json", encoding="utf-8")
    result = cache_store.load_cache(path)
    assert result.series == {}


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "cache.json"
    original = _sample_cache()
    cache_store.save_cache(original, path)

    loaded = cache_store.load_cache(path)

    assert loaded.last_success == original.last_success
    assert loaded.series["IPCA"].label == "IPCA (IBGE)"
    assert loaded.series["IPCA"].monthly[0].value == 0.16
    assert loaded.series["IPCA"].accumulated_12m[0].value == 4.87
    assert loaded.series["IPCA"].fetch_status == "ok"


def test_save_cache_does_not_leave_tmp_file(tmp_path):
    path = tmp_path / "cache.json"
    cache_store.save_cache(_sample_cache(), path)
    assert path.exists()
    assert not path.with_suffix(".json.tmp").exists()


def test_is_stale_true_when_never_succeeded():
    assert cache_store.is_stale(CacheData()) is True


def test_is_stale_false_when_recent():
    data = CacheData(last_success=datetime.now())
    assert cache_store.is_stale(data, max_age=timedelta(hours=30)) is False


def test_is_stale_true_when_old():
    data = CacheData(last_success=datetime.now() - timedelta(hours=48))
    assert cache_store.is_stale(data, max_age=timedelta(hours=30)) is True
