from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
import logging
from typing import Any, Optional

import pandas as pd
import yfinance as yf

logger = logging.getLogger(__name__)


def _safe_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        f = float(val)
        return None if pd.isna(f) else f
    except Exception:
        return None


def _df_to_records(df: Optional[pd.DataFrame], max_cols: int = 4) -> list[dict[str, Any]]:
    if df is None or df.empty:
        return []
    cols = list(df.columns)[:max_cols]
    rows: list[dict[str, Any]] = []
    for idx in df.index[:25]:
        entry: dict[str, Any] = {"metric": str(idx)}
        for col in cols:
            col_label = col.strftime("%Y-%m-%d") if hasattr(col, "strftime") else str(col)
            entry[col_label] = _safe_float(df.loc[idx, col])
        rows.append(entry)
    return rows


class YFinanceClient:
    """Default global & Indian market data adapter using yfinance."""

    def get_quote(self, symbol: str) -> dict[str, Any]:
        ticker = yf.Ticker(symbol)
        fast = getattr(ticker, "fast_info", None)
        price: Optional[float] = None
        prev_close: Optional[float] = None
        volume: Optional[int] = None
        market_cap: Optional[float] = None
        high_52w: Optional[float] = None
        low_52w: Optional[float] = None

        currency = "INR" if symbol.endswith((".NS", ".BO")) or symbol in ("^NSEI", "^BSESN", "^NSEBANK", "^INDIAVIX") else "USD"
        exchange = "NSE" if symbol.endswith(".NS") or symbol in ("^NSEI", "^NSEBANK", "^INDIAVIX") else (
            "BSE" if symbol.endswith(".BO") or symbol == "^BSESN" else "NASDAQ"
        )

        if fast is not None:
            try:
                price = _safe_float(fast.get("lastPrice") or fast.get("regularMarketPrice"))
                prev_close = _safe_float(fast.get("previousClose"))
                currency = fast.get("currency") or currency
                exchange = fast.get("exchange") or exchange
                vol_raw = fast.get("lastVolume")
                volume = int(vol_raw) if vol_raw is not None else None
                market_cap = _safe_float(fast.get("marketCap"))
                high_52w = _safe_float(fast.get("yearHigh"))
                low_52w = _safe_float(fast.get("yearLow"))
            except Exception:
                pass

        if price is None:
            hist = ticker.history(period="5d")
            if hist is None or hist.empty:
                raise ValueError(f"No quote data available from yfinance for {symbol}")
            price = float(hist["Close"].iloc[-1])
            prev_close = float(hist["Close"].iloc[-2]) if len(hist) > 1 else price
            if volume is None and "Volume" in hist:
                v = hist["Volume"].iloc[-1]
                volume = int(v) if pd.notna(v) else None

        price_dec = Decimal(str(round(price, 4)))
        prev_dec = Decimal(str(round(prev_close or price, 4)))
        change_dec = (price_dec - prev_dec).quantize(Decimal("0.0001"))
        change_pct = (
            ((price_dec - prev_dec) / prev_dec * Decimal("100")).quantize(Decimal("0.01"))
            if prev_dec > 0
            else Decimal("0.00")
        )
        return {
            "symbol": symbol,
            "price": str(price_dec),
            "previous_close": str(prev_dec),
            "change": str(change_dec),
            "change_percent": str(change_pct),
            "currency": currency,
            "exchange": exchange,
            "volume": volume,
            "market_cap": market_cap,
            "fifty_two_week_high": high_52w,
            "fifty_two_week_low": low_52w,
            "provider": "yfinance",
            "is_delayed": True,
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }

    def get_history(self, symbol: str, period: str = "6mo", interval: str = "1d") -> list[dict[str, Any]]:
        ticker = yf.Ticker(symbol)
        hist = ticker.history(period=period, interval=interval)
        if hist is None or hist.empty:
            raise ValueError(f"No history data from yfinance for {symbol}")

        is_intraday = interval in ("1m", "2m", "5m", "15m", "30m", "60m", "1h")
        rows: list[dict[str, Any]] = []
        for idx, row in hist.iterrows():
            ts = int(idx.timestamp()) if is_intraday else idx.strftime("%Y-%m-%d")
            rows.append(
                {
                    "date": ts,
                    "open": round(float(row["Open"]), 4),
                    "high": round(float(row["High"]), 4),
                    "low": round(float(row["Low"]), 4),
                    "close": round(float(row["Close"]), 4),
                    "volume": int(row["Volume"]) if pd.notna(row["Volume"]) else 0,
                }
            )
        return rows

    def get_fundamentals(self, symbol: str) -> dict[str, Any]:
        ticker = yf.Ticker(symbol)
        info = ticker.info or {}
        return {
            "symbol": symbol,
            "company_name": info.get("longName") or info.get("shortName") or symbol,
            "description": info.get("longBusinessSummary"),
            "sector": info.get("sector", "Diversified"),
            "industry": info.get("industry", "Unknown"),
            "website": info.get("website"),
            "pe_ratio": _safe_float(info.get("trailingPE")),
            "forward_pe": _safe_float(info.get("forwardPE")),
            "pb_ratio": _safe_float(info.get("priceToBook")),
            "eps": _safe_float(info.get("trailingEps")),
            "roe": _safe_float(info.get("returnOnEquity")),
            "roce": _safe_float(info.get("returnOnAssets")),
            "debt_to_equity": _safe_float(info.get("debtToEquity")),
            "profit_margin": _safe_float(info.get("profitMargins")),
            "revenue": _safe_float(info.get("totalRevenue")),
            "net_income": _safe_float(info.get("netIncomeToCommon")),
            "free_cash_flow": _safe_float(info.get("freeCashflow")),
            "revenue_growth": _safe_float(info.get("revenueGrowth")),
            "dividend_yield": _safe_float(info.get("dividendYield")),
            "market_cap": _safe_float(info.get("marketCap")),
            "fifty_two_week_high": _safe_float(info.get("fiftyTwoWeekHigh")),
            "fifty_two_week_low": _safe_float(info.get("fiftyTwoWeekLow")),
            "provider": "yfinance",
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }

    def get_financial_statements(self, symbol: str) -> dict[str, Any]:
        ticker = yf.Ticker(symbol)
        return {
            "symbol": symbol,
            "income_statement": _df_to_records(getattr(ticker, "financials", None)),
            "balance_sheet": _df_to_records(getattr(ticker, "balance_sheet", None)),
            "cash_flow": _df_to_records(getattr(ticker, "cashflow", None)),
            "quarterly_income": _df_to_records(getattr(ticker, "quarterly_financials", None)),
            "provider": "yfinance",
            "last_updated": datetime.now(timezone.utc).isoformat(),
        }
