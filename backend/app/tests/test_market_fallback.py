from app.core.cache import CacheManager
from app.integrations.market_data import MarketDataService
from app.integrations.massive_client import RateLimitError


class _RateLimitedMassive:
    api_key = "test-key"

    def get_daily_history(self, symbol: str, days: int = 180):
        raise RateLimitError("HTTP 429")


class _StubEODHD:
    api_key = "test-eodhd"

    def get_daily_history(self, symbol: str, days: int = 180):
        return [{"date": "2026-01-01", "open": 100, "high": 105, "low": 99, "close": 104, "volume": 1000}]


class _StubYF:
    def get_history(self, symbol: str, period: str = "6mo", interval: str = "1d"):
        return [{"date": "2026-01-01", "open": 100, "high": 101, "low": 99, "close": 100, "volume": 500}]


def test_massive_429_falls_back_to_eodhd_and_caches():
    cache = CacheManager(redis_url="redis://127.0.0.1:6399/0")
    mds = MarketDataService(
        cache=cache,
        massive_client=_RateLimitedMassive(),
        eodhd_client=_StubEODHD(),
        yf_client=_StubYF(),
    )
    res = mds.get_history("AAPL")
    assert res["provider"] == "eodhd"
    assert len(res["bars"]) == 1

    # Second call served from cache
    res_cached = mds.get_history("AAPL")
    assert res_cached == res
