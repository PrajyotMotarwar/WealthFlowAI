from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import logging
from typing import Any

from app.core.cache import CacheManager, get_cache
from app.integrations.eodhd_client import EODHDClient
from app.integrations.fx_client import FXClient
from app.integrations.massive_client import MassiveClient, RateLimitError
from app.integrations.mf_client import MutualFundClient
from app.integrations.news_client import NewsClient
from app.integrations.yf_client import YFinanceClient

logger = logging.getLogger(__name__)

# Curated Indian & Global symbol directory for instant search + symbol mapping
SYMBOL_DIRECTORY: list[dict[str, str]] = [
    {"symbol": "^NSEI", "name": "NIFTY 50 Index", "exchange": "NSE", "sector": "Index"},
    {"symbol": "^BSESN", "name": "S&P BSE SENSEX", "exchange": "BSE", "sector": "Index"},
    {"symbol": "^NSEBANK", "name": "NIFTY Bank Index", "exchange": "NSE", "sector": "Index"},
    {"symbol": "RELIANCE.NS", "name": "Reliance Industries Ltd", "exchange": "NSE", "sector": "Energy"},
    {"symbol": "TCS.NS", "name": "Tata Consultancy Services Ltd", "exchange": "NSE", "sector": "Technology"},
    {"symbol": "HDFCBANK.NS", "name": "HDFC Bank Ltd", "exchange": "NSE", "sector": "Financial Services"},
    {"symbol": "INFY.NS", "name": "Infosys Ltd", "exchange": "NSE", "sector": "Technology"},
    {"symbol": "ICICIBANK.NS", "name": "ICICI Bank Ltd", "exchange": "NSE", "sector": "Financial Services"},
    {"symbol": "HINDUNILVR.NS", "name": "Hindustan Unilever Ltd", "exchange": "NSE", "sector": "Consumer Defensive"},
    {"symbol": "ITC.NS", "name": "ITC Ltd", "exchange": "NSE", "sector": "Consumer Defensive"},
    {"symbol": "SBIN.NS", "name": "State Bank of India", "exchange": "NSE", "sector": "Financial Services"},
    {"symbol": "BHARTIARTL.NS", "name": "Bharti Airtel Ltd", "exchange": "NSE", "sector": "Telecom"},
    {"symbol": "LT.NS", "name": "Larsen & Toubro Ltd", "exchange": "NSE", "sector": "Industrials"},
    {"symbol": "TATAMOTORS.NS", "name": "Tata Motors Ltd", "exchange": "NSE", "sector": "Automotive"},
    {"symbol": "SUNPHARMA.NS", "name": "Sun Pharmaceutical Industries", "exchange": "NSE", "sector": "Healthcare"},
    {"symbol": "WIPRO.NS", "name": "Wipro Ltd", "exchange": "NSE", "sector": "Technology"},
    {"symbol": "MARUTI.NS", "name": "Maruti Suzuki India Ltd", "exchange": "NSE", "sector": "Automotive"},
    {"symbol": "AAPL", "name": "Apple Inc.", "exchange": "NASDAQ", "sector": "Technology"},
    {"symbol": "MSFT", "name": "Microsoft Corporation", "exchange": "NASDAQ", "sector": "Technology"},
    {"symbol": "NVDA", "name": "NVIDIA Corporation", "exchange": "NASDAQ", "sector": "Technology"},
    {"symbol": "GOOGL", "name": "Alphabet Inc.", "exchange": "NASDAQ", "sector": "Technology"},
    {"symbol": "AMZN", "name": "Amazon.com Inc.", "exchange": "NASDAQ", "sector": "Consumer Cyclical"},
]

INDIAN_MOVER_UNIVERSE = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "INFY.NS",
    "ICICIBANK.NS", "SBIN.NS", "ITC.NS", "BHARTIARTL.NS",
    "LT.NS", "SUNPHARMA.NS",
]

INDIAN_INDICES = [
    {"symbol": "^NSEI", "label": "NIFTY 50"},
    {"symbol": "^BSESN", "label": "SENSEX"},
    {"symbol": "^NSEBANK", "label": "NIFTY BANK"},
]

TIMEFRAME_INTERVAL_MAP = {
    "1d": ("1d", "5m"),
    "5d": ("5d", "15m"),
    "1mo": ("1mo", "1d"),
    "3mo": ("3mo", "1d"),
    "6mo": ("6mo", "1d"),
    "1y": ("1y", "1d"),
    "5y": ("5y", "1wk"),
    "max": ("max", "1mo"),
}


class MarketDataService:
    """Unified market data router with mandatory Redis caching and provider fallbacks."""

    def __init__(
        self,
        cache: CacheManager | None = None,
        yf_client: YFinanceClient | None = None,
        massive_client: MassiveClient | None = None,
        eodhd_client: EODHDClient | None = None,
        mf_client: MutualFundClient | None = None,
        fx_client: FXClient | None = None,
        news_client: NewsClient | None = None,
    ) -> None:
        self.cache = cache or get_cache()
        self.yf = yf_client or YFinanceClient()
        self.massive = massive_client or MassiveClient()
        self.eodhd = eodhd_client or EODHDClient()
        self.mf = mf_client or MutualFundClient()
        self.fx = fx_client or FXClient()
        self.news = news_client or NewsClient()

    def normalize_symbol(self, symbol: str, default_exchange: str = "NSE") -> str:
        s = symbol.strip().upper()
        if s in ("NIFTY", "NIFTY50", "NIFTY 50"):
            return "^NSEI"
        if s in ("SENSEX", "BSE SENSEX"):
            return "^BSESN"
        if s in ("BANKNIFTY", "NIFTY BANK", "NIFTYBANK"):
            return "^NSEBANK"
        if "." in s or s.startswith("^") or s.isdigit():
            return s
        # Check directory
        for entry in SYMBOL_DIRECTORY:
            if entry["symbol"].split(".")[0] == s:
                return entry["symbol"]
        return f"{s}.NS" if default_exchange.upper() == "NSE" else s

    def search_stocks(self, query: str, enrich_quotes: bool = True) -> list[dict[str, Any]]:
        q = query.strip().lower()
        if not q:
            return []

        matches = [
            item
            for item in SYMBOL_DIRECTORY
            if q in item["symbol"].lower() or q in item["name"].lower() or q in item["sector"].lower()
        ]
        # Allow direct ticker lookup if not in directory
        if not matches:
            candidate = query.strip().upper()
            matches = [{"symbol": candidate, "name": candidate, "exchange": "NSE/GLOBAL", "sector": "Unknown"}]

        results: list[dict[str, Any]] = []
        for item in matches[:10]:
            row = dict(item)
            if enrich_quotes:
                try:
                    quote = self.get_quote(item["symbol"])
                    row["price"] = quote.get("price")
                    row["change"] = quote.get("change")
                    row["change_percent"] = quote.get("change_percent")
                    row["currency"] = quote.get("currency")
                    row["is_delayed"] = quote.get("is_delayed", True)
                except Exception:
                    row["price"] = None
                    row["change_percent"] = None
            results.append(row)
        return results

    def get_quote(self, symbol: str) -> dict[str, Any]:
        key = f"quote:{symbol.upper()}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        quote = self.yf.get_quote(symbol)
        self.cache.set(key, quote, ttl_seconds=60)
        return quote

    def get_history(self, symbol: str, period: str = "6mo", interval: str | None = None) -> dict[str, Any]:
        mapped_period, mapped_interval = TIMEFRAME_INTERVAL_MAP.get(period, (period, interval or "1d"))
        eff_interval = interval or mapped_interval

        key = f"history:{symbol.upper()}:{mapped_period}:{eff_interval}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        is_us = "." not in symbol and not symbol.startswith("^") and eff_interval == "1d"
        provider = "yfinance"
        rows: list[dict[str, Any]] | None = None

        if is_us and self.massive.api_key:
            try:
                rows = self.massive.get_daily_history(symbol, days=180)
                provider = "massive"
            except RateLimitError:
                logger.warning("Massive hit HTTP 429 for %s; falling back to EODHD/yfinance", symbol)
            except Exception as exc:
                logger.warning("Massive failed for %s (%s); falling back", symbol, exc)

        if rows is None and is_us and self.eodhd.api_key:
            try:
                rows = self.eodhd.get_daily_history(symbol, days=180)
                provider = "eodhd"
            except RateLimitError:
                logger.warning("EODHD hit HTTP 429 for %s; falling back to yfinance", symbol)
            except Exception as exc:
                logger.warning("EODHD failed for %s (%s); falling back to yfinance", symbol, exc)

        if rows is None:
            rows = self.yf.get_history(symbol, period=mapped_period, interval=eff_interval)
            provider = "yfinance"

        result = {
            "symbol": symbol,
            "period": mapped_period,
            "interval": eff_interval,
            "provider": provider,
            "is_delayed": True,
            "last_updated": datetime.now(timezone.utc).isoformat(),
            "bars": rows,
        }
        self.cache.set(key, result, ttl_seconds=300)
        return result

    def get_market_overview(self) -> dict[str, Any]:
        key = "market:overview:in"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        indices: list[dict[str, Any]] = []
        for idx in INDIAN_INDICES:
            try:
                q = self.get_quote(idx["symbol"])
                indices.append({"label": idx["label"], **q})
            except Exception as exc:
                indices.append({"label": idx["label"], "symbol": idx["symbol"], "error": str(exc)})

        movers: list[dict[str, Any]] = []
        for sym in INDIAN_MOVER_UNIVERSE:
            try:
                q = self.get_quote(sym)
                meta = next((d for d in SYMBOL_DIRECTORY if d["symbol"] == sym), {})
                movers.append({"name": meta.get("name", sym), "sector": meta.get("sector", "Diversified"), **q})
            except Exception:
                continue

        sorted_movers = sorted(movers, key=lambda x: float(x.get("change_percent") or 0), reverse=True)
        gainers = [m for m in sorted_movers if float(m.get("change_percent") or 0) >= 0][:5]
        losers = list(reversed([m for m in sorted_movers if float(m.get("change_percent") or 0) < 0]))[:5]
        advances = sum(1 for m in movers if float(m.get("change_percent") or 0) >= 0)
        declines = len(movers) - advances

        overview = {
            "indices": indices,
            "top_gainers": gainers,
            "top_losers": losers,
            "breadth": {"advances": advances, "declines": declines, "total": len(movers)},
            "provider": "yfinance",
            "is_delayed": True,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
        self.cache.set(key, overview, ttl_seconds=120)
        return overview

    def get_fundamentals(self, symbol: str) -> dict[str, Any]:
        key = f"fundamentals:{symbol.upper()}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        if self.eodhd.api_key and "." not in symbol:
            try:
                data = self.eodhd.get_fundamentals(symbol)
                self.cache.set(key, data, ttl_seconds=86400)
                return data
            except Exception as exc:
                logger.warning("EODHD fundamentals failed for %s: %s", symbol, exc)

        data = self.yf.get_fundamentals(symbol)
        self.cache.set(key, data, ttl_seconds=86400)
        return data

    def get_financial_statements(self, symbol: str) -> dict[str, Any]:
        key = f"statements:{symbol.upper()}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        data = self.yf.get_financial_statements(symbol)
        self.cache.set(key, data, ttl_seconds=86400)
        return data

    def get_fx_rate(self, base: str, target: str = "INR") -> Decimal:
        key = f"fx:{base.upper()}:{target.upper()}"
        cached = self.cache.get(key)
        if cached is not None:
            return Decimal(str(cached["rate"]))

        rate = self.fx.get_rate(base, target)
        self.cache.set(key, {"rate": str(rate)}, ttl_seconds=1800)
        return rate

    def get_mf_nav(self, scheme_code: str) -> dict[str, Any]:
        key = f"mf:{scheme_code}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        data = self.mf.get_scheme_nav(scheme_code)
        self.cache.set(key, data, ttl_seconds=3600)
        return data

    def search_mf(self, query: str) -> list[dict[str, Any]]:
        key = f"mf_search:{query.lower().strip()}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        results = self.mf.search(query)
        self.cache.set(key, results[:25], ttl_seconds=3600)
        return results[:25]

    def get_news(self, symbol: str, limit: int = 8) -> list[dict[str, Any]]:
        key = f"news:{symbol.upper()}:{limit}"
        cached = self.cache.get(key)
        if cached is not None:
            return cached

        items = self.news.get_news(symbol, limit=limit)
        self.cache.set(key, items, ttl_seconds=600)
        return items


def get_market_data_service() -> MarketDataService:
    return MarketDataService()
