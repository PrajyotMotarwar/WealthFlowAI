from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import httpx

from app.core.config import get_settings


class RateLimitError(Exception):
    """Raised when an upstream market data API returns HTTP 429."""


class MassiveClient:
    """Massive / Polygon.io adapter for US daily OHLCV history."""

    BASE_URL = "https://api.polygon.io"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else get_settings().MASSIVE_API_KEY

    def get_daily_history(self, symbol: str, days: int = 180) -> list[dict[str, Any]]:
        if not self.api_key:
            raise ValueError("MASSIVE_API_KEY not configured")

        end_dt = date.today()
        start_dt = end_dt - timedelta(days=days)
        url = (
            f"{self.BASE_URL}/v2/aggs/ticker/{symbol}/range/1/day/"
            f"{start_dt.isoformat()}/{end_dt.isoformat()}"
        )
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params={"adjusted": "true", "sort": "asc", "apiKey": self.api_key})

        if resp.status_code == 429:
            raise RateLimitError("Massive/Polygon rate limit exceeded (HTTP 429)")
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results") or []
        if not results:
            raise ValueError(f"No results from Massive/Polygon for {symbol}")

        rows: list[dict[str, Any]] = []
        for bar in results:
            ts_sec = bar["t"] / 1000
            dt_str = date.fromtimestamp(ts_sec).isoformat()
            rows.append(
                {
                    "date": dt_str,
                    "open": round(float(bar["o"]), 4),
                    "high": round(float(bar["h"]), 4),
                    "low": round(float(bar["l"]), 4),
                    "close": round(float(bar["c"]), 4),
                    "volume": int(bar.get("v", 0)),
                }
            )
        return rows
