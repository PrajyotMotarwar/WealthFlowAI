from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import httpx

from app.core.config import get_settings
from app.integrations.massive_client import RateLimitError


class EODHDClient:
    """EODHD adapter for fundamentals and backup daily history."""

    BASE_URL = "https://eodhd.com/api"

    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key if api_key is not None else get_settings().EODHD_API_KEY

    def get_daily_history(self, symbol: str, days: int = 180) -> list[dict[str, Any]]:
        if not self.api_key:
            raise ValueError("EODHD_API_KEY not configured")

        eod_symbol = symbol if "." in symbol else f"{symbol}.US"
        start_dt = (date.today() - timedelta(days=days)).isoformat()
        url = f"{self.BASE_URL}/eod/{eod_symbol}"
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params={"from": start_dt, "fmt": "json", "api_token": self.api_key})

        if resp.status_code == 429:
            raise RateLimitError("EODHD rate limit exceeded (HTTP 429)")
        resp.raise_for_status()
        data = resp.json()
        if not isinstance(data, list) or not data:
            raise ValueError(f"No EODHD history for {symbol}")

        return [
            {
                "date": row["date"],
                "open": round(float(row["open"]), 4),
                "high": round(float(row["high"]), 4),
                "low": round(float(row["low"]), 4),
                "close": round(float(row["close"]), 4),
                "volume": int(row.get("volume", 0)),
            }
            for row in data
        ]

    def get_fundamentals(self, symbol: str) -> dict[str, Any]:
        if not self.api_key:
            raise ValueError("EODHD_API_KEY not configured")

        eod_symbol = symbol if "." in symbol else f"{symbol}.US"
        url = f"{self.BASE_URL}/fundamentals/{eod_symbol}"
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(url, params={"fmt": "json", "api_token": self.api_key})

        if resp.status_code == 429:
            raise RateLimitError("EODHD rate limit exceeded (HTTP 429)")
        resp.raise_for_status()
        data = resp.json()
        general = data.get("General", {})
        highlights = data.get("Highlights", {})
        valuation = data.get("Valuation", {})
        return {
            "symbol": symbol,
            "sector": general.get("Sector", "Diversified"),
            "industry": general.get("Industry", "Unknown"),
            "pe_ratio": highlights.get("PERatio"),
            "pb_ratio": valuation.get("PriceBookMRQ"),
            "roe": highlights.get("ReturnOnEquityTTM"),
            "debt_to_equity": None,
            "profit_margin": highlights.get("ProfitMargin"),
            "revenue_growth": highlights.get("QuarterlyRevenueGrowthYOY"),
            "market_cap": highlights.get("MarketCapitalization"),
            "provider": "eodhd",
        }
