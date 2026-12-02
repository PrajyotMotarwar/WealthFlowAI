from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

import pandas as pd
from sqlalchemy.orm import Session

from app.engines.guidance.coach import MANDATORY_DISCLAIMER
from app.engines.intelligence.fundamental_score import score_fundamentals
from app.engines.intelligence.mf_analysis import analyze_mutual_fund
from app.engines.intelligence.sentiment import analyze_news_sentiment
from app.engines.intelligence.technicals import analyze_technicals
from app.engines.strategy.allocation import compute_allocation
from app.engines.strategy.risk_metrics import compute_risk_metrics
from app.engines.strategy.valuation import valuate_portfolio
from app.integrations.market_data import MarketDataService, get_market_data_service
from app.models.entities import Portfolio


# --- Market Tools ---
def get_stock_quote(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    norm = svc.normalize_symbol(symbol)
    return svc.get_quote(norm)


def get_stock_price(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    q = get_stock_quote(symbol, mds)
    return {"symbol": q["symbol"], "price": q["price"], "currency": q["currency"], "last_updated": q.get("last_updated")}


def get_stock_volume(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    q = get_stock_quote(symbol, mds)
    return {"symbol": q["symbol"], "volume": q.get("volume"), "last_updated": q.get("last_updated")}


def get_historical_prices(symbol: str, timeframe: str = "6mo", mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    return svc.get_history(svc.normalize_symbol(symbol), period=timeframe)


def get_market_indices(mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    return svc.get_market_overview()


# --- Technical Analysis Tools ---
def _get_tech(symbol: str, period: int = 20, rsi_period: int = 14, mds: MarketDataService | None = None) -> dict[str, Any]:
    hist = get_historical_prices(symbol, "6mo", mds)
    return analyze_technicals(hist["bars"], sma_period=period, ema_period=period, rsi_period=rsi_period)


def calculate_rsi(symbol: str, period: int = 14, mds: MarketDataService | None = None) -> dict[str, Any]:
    t = _get_tech(symbol, rsi_period=period, mds=mds)
    return {"symbol": symbol, "rsi": t["rsi_14"], "signals": t["signals"]}


def calculate_macd(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    t = _get_tech(symbol, mds=mds)
    return {"symbol": symbol, "macd": t["macd"], "macd_signal": t["macd_signal"], "bias": t["technical_bias"]}


def calculate_sma(symbol: str, period: int = 20, mds: MarketDataService | None = None) -> dict[str, Any]:
    t = _get_tech(symbol, period=period, mds=mds)
    return {"symbol": symbol, f"sma_{period}": t["sma"], "last_close": t["last_close"]}


def calculate_ema(symbol: str, period: int = 50, mds: MarketDataService | None = None) -> dict[str, Any]:
    t = _get_tech(symbol, period=period, mds=mds)
    return {"symbol": symbol, f"ema_{period}": t["ema"], "last_close": t["last_close"]}


def calculate_bollinger_bands(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    t = _get_tech(symbol, mds=mds)
    return {"symbol": symbol, "bb_upper": t["bb_upper"], "bb_lower": t["bb_lower"], "last_close": t["last_close"]}


def calculate_atr(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    t = _get_tech(symbol, mds=mds)
    return {"symbol": symbol, "atr_14": t["atr_14"]}


# --- Fundamental Tools ---
def get_company_profile(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    f = svc.get_fundamentals(svc.normalize_symbol(symbol))
    return {
        "symbol": f["symbol"],
        "company_name": f.get("company_name"),
        "sector": f.get("sector"),
        "industry": f.get("industry"),
        "description": f.get("description"),
        "website": f.get("website"),
    }


def get_company_fundamentals(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    raw = svc.get_fundamentals(svc.normalize_symbol(symbol))
    return {"raw": raw, "score": score_fundamentals(raw)}


def get_financial_statements(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    return svc.get_financial_statements(svc.normalize_symbol(symbol))


def get_valuation_metrics(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    f = svc.get_fundamentals(svc.normalize_symbol(symbol))
    return {
        "symbol": f["symbol"],
        "pe_ratio": f.get("pe_ratio"),
        "forward_pe": f.get("forward_pe"),
        "pb_ratio": f.get("pb_ratio"),
        "eps": f.get("eps"),
        "market_cap": f.get("market_cap"),
    }


def get_dividend_information(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    f = svc.get_fundamentals(svc.normalize_symbol(symbol))
    return {"symbol": f["symbol"], "dividend_yield": f.get("dividend_yield")}


# --- News Tools ---
def get_company_news(symbol: str, mds: MarketDataService | None = None) -> list[dict[str, Any]]:
    svc = mds or get_market_data_service()
    return svc.get_news(svc.normalize_symbol(symbol), limit=6)


def get_market_news(mds: MarketDataService | None = None) -> list[dict[str, Any]]:
    svc = mds or get_market_data_service()
    return svc.get_news("NIFTY", limit=8)


def analyze_news_sentiment_tool(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    articles = get_company_news(symbol, mds)
    return analyze_news_sentiment(symbol, articles)


# --- Portfolio Tools ---
def get_user_portfolio_tool(db: Session, portfolio: Portfolio, mds: MarketDataService | None = None) -> dict[str, Any]:
    return valuate_portfolio(portfolio, market_data=mds)


def calculate_portfolio_allocation_tool(valuation: dict[str, Any]) -> dict[str, Any]:
    return compute_allocation(valuation)


def calculate_portfolio_returns_tool(valuation: dict[str, Any]) -> dict[str, Any]:
    total_cost = Decimal(str(valuation["total_cost_inr"]))
    pnl = Decimal(str(valuation["total_unrealized_pnl_inr"]))
    pct = ((pnl / total_cost) * Decimal("100")).quantize(Decimal("0.01")) if total_cost > 0 else Decimal("0.00")
    return {"total_cost_inr": str(total_cost), "unrealized_pnl_inr": str(pnl), "return_percent": str(pct)}


def calculate_portfolio_risk_tool(portfolio: Portfolio, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    frames: list[pd.Series] = []
    for h in portfolio.holdings:
        if h.asset_type == "MUTUAL_FUND" or h.quantity <= 0:
            continue
        try:
            hist = svc.get_history(h.symbol, period="1y")
            bars = hist.get("bars", [])
            if bars:
                df = pd.DataFrame(bars)
                df["date"] = pd.to_datetime(df["date"])
                frames.append(df.set_index("date")["close"].pct_change())
        except Exception:
            continue
    if not frames:
        return compute_risk_metrics(pd.Series(dtype=float))
    return compute_risk_metrics(pd.concat(frames, axis=1).mean(axis=1))


def analyze_portfolio_tool(db: Session, portfolio: Portfolio, mds: MarketDataService | None = None) -> dict[str, Any]:
    val = get_user_portfolio_tool(db, portfolio, mds)
    alloc = calculate_portfolio_allocation_tool(val)
    ret = calculate_portfolio_returns_tool(val)
    risk = calculate_portfolio_risk_tool(portfolio, mds)
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "valuation": val,
        "allocation": alloc,
        "returns": ret,
        "risk": risk,
        "disclaimer": MANDATORY_DISCLAIMER,
    }


# --- Research & Report Tools ---
def compare_stocks(symbols: list[str], mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    comparisons: list[dict[str, Any]] = []
    for sym in symbols[:4]:
        norm = svc.normalize_symbol(sym)
        entry: dict[str, Any] = {"symbol": norm}
        try:
            entry["quote"] = svc.get_quote(norm)
        except Exception as exc:
            entry["quote_error"] = str(exc)
        try:
            entry["fundamentals"] = svc.get_fundamentals(norm)
        except Exception:
            entry["fundamentals"] = {}
        comparisons.append(entry)
    return {"symbols": [c["symbol"] for c in comparisons], "items": comparisons, "disclaimer": MANDATORY_DISCLAIMER}


def generate_stock_analysis(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    norm = svc.normalize_symbol(symbol)
    quote = {}
    tech = {}
    fund_raw = {}
    fund_score = {}
    news: list[dict[str, Any]] = []
    sentiment = {}

    try:
        quote = svc.get_quote(norm)
    except Exception as exc:
        quote = {"error": str(exc)}
    try:
        hist = svc.get_history(norm, period="6mo")
        tech = analyze_technicals(hist["bars"])
    except Exception as exc:
        tech = {"error": str(exc)}
    try:
        fund_raw = svc.get_fundamentals(norm)
        fund_score = score_fundamentals(fund_raw)
    except Exception as exc:
        fund_raw = {"error": str(exc)}
    try:
        news = svc.get_news(norm, limit=5)
        sentiment = analyze_news_sentiment(norm, news)
    except Exception:
        sentiment = {"sentiment": "NEUTRAL", "summary": "News unavailable."}

    return {
        "symbol": norm,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "company_overview": {
            "name": fund_raw.get("company_name", norm),
            "sector": fund_raw.get("sector", "Unavailable"),
            "industry": fund_raw.get("industry", "Unavailable"),
            "description": fund_raw.get("description", "Business description unavailable."),
        },
        "price_overview": quote,
        "technical_analysis": {k: v for k, v in tech.items() if k != "series"},
        "fundamental_analysis": fund_raw,
        "fundamental_score": fund_score,
        "recent_news": news,
        "sentiment": sentiment,
        "scenarios": {
            "bullish": "Sustained earnings growth and technical momentum above key moving averages.",
            "neutral": "Range-bound consolidation around current valuation multiples.",
            "bearish": "Margin compression, sector headwinds, or breakdown below support levels.",
        },
        "sources": [quote.get("provider", "yfinance")],
        "limitations": "Market data may be delayed; past performance does not guarantee future returns.",
        "disclaimer": MANDATORY_DISCLAIMER,
    }


def generate_stock_report(symbol: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    return generate_stock_analysis(symbol, mds)


def generate_mf_report(scheme_code: str, mds: MarketDataService | None = None) -> dict[str, Any]:
    svc = mds or get_market_data_service()
    nav_data = svc.get_mf_nav(scheme_code)
    analysis = analyze_mutual_fund(nav_data)
    return {
        "scheme_code": scheme_code,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "nav_data": {k: v for k, v in nav_data.items() if k != "history"},
        "analysis": analysis,
        "sources": ["mfapi.in"],
        "disclaimer": MANDATORY_DISCLAIMER,
    }
