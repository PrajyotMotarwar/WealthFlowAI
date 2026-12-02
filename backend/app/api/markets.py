from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.engines.intelligence.fundamental_score import score_fundamentals
from app.engines.intelligence.mf_analysis import analyze_mutual_fund
from app.engines.intelligence.monitor import is_market_open
from app.engines.intelligence.sentiment import analyze_news_sentiment
from app.engines.intelligence.technicals import analyze_technicals
from app.integrations.market_data import get_market_data_service
from app.orchestrator.tools import compare_stocks, generate_mf_report, generate_stock_report

router = APIRouter(prefix="/api/markets", tags=["markets"])


@router.get("/overview")
def market_overview():
    mds = get_market_data_service()
    return mds.get_market_overview()


@router.get("/search")
def search_stocks(q: str = Query(min_length=1)):
    mds = get_market_data_service()
    return {"query": q, "results": mds.search_stocks(q)}


@router.get("/quote/{symbol}")
def get_quote(symbol: str):
    mds = get_market_data_service()
    try:
        norm = mds.normalize_symbol(symbol)
        return mds.get_quote(norm)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"Quote unavailable for {symbol}: {exc}")


@router.get("/history/{symbol}")
def get_history(symbol: str, period: str = "6mo", interval: str | None = None):
    mds = get_market_data_service()
    try:
        norm = mds.normalize_symbol(symbol)
        return mds.get_history(norm, period=period, interval=interval)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"History unavailable for {symbol}: {exc}")


@router.get("/technicals/{symbol}")
def get_technicals(
    symbol: str,
    period: str = "6mo",
    sma_period: int = Query(default=20, ge=5, le=200),
    ema_period: int = Query(default=50, ge=5, le=200),
    rsi_period: int = Query(default=14, ge=5, le=50),
    bb_period: int = Query(default=20, ge=5, le=100),
):
    mds = get_market_data_service()
    try:
        norm = mds.normalize_symbol(symbol)
        hist = mds.get_history(norm, period=period)
        return analyze_technicals(
            hist["bars"],
            sma_period=sma_period,
            ema_period=ema_period,
            rsi_period=rsi_period,
            bb_period=bb_period,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Technical analysis failed: {exc}")


@router.get("/statements/{symbol}")
def get_statements(symbol: str):
    mds = get_market_data_service()
    try:
        norm = mds.normalize_symbol(symbol)
        return mds.get_financial_statements(norm)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"Statements unavailable: {exc}")


@router.get("/news")
def get_market_news(symbol: str = "NIFTY", limit: int = 10):
    mds = get_market_data_service()
    articles = mds.get_news(symbol, limit=limit)
    sentiment = analyze_news_sentiment(symbol, articles)
    return {"symbol": symbol, "articles": articles, "sentiment": sentiment}


@router.get("/report/{symbol}")
def get_stock_report(symbol: str):
    return generate_stock_report(symbol)


@router.get("/compare")
def compare(symbols: str = Query(..., description="Comma-separated symbols")):
    sym_list = [s.strip() for s in symbols.split(",") if s.strip()]
    if len(sym_list) < 2:
        raise HTTPException(status_code=400, detail="Provide at least 2 symbols")
    return compare_stocks(sym_list)


@router.get("/fx")
def get_fx(base: str = "USD", target: str = "INR"):
    mds = get_market_data_service()
    try:
        rate = mds.get_fx_rate(base, target)
        return {"base": base.upper(), "target": target.upper(), "rate": str(rate)}
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/mf/search")
def search_mf(q: str = Query(min_length=2)):
    mds = get_market_data_service()
    return {"results": mds.search_mf(q)}


@router.get("/mf/{scheme_code}")
def get_mf_nav(scheme_code: str):
    mds = get_market_data_service()
    try:
        data = mds.get_mf_nav(scheme_code)
        analysis = analyze_mutual_fund(data)
        return {"nav_data": data, "analysis": analysis}
    except Exception as exc:
        raise HTTPException(status_code=404, detail=f"MF lookup failed: {exc}")


@router.get("/mf/{scheme_code}/report")
def get_mf_report(scheme_code: str):
    try:
        return generate_mf_report(scheme_code)
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/intelligence/{symbol}")
def get_intelligence(symbol: str):
    mds = get_market_data_service()
    norm = mds.normalize_symbol(symbol)
    try:
        hist = mds.get_history(norm, period="6mo", interval="1d")
        tech = analyze_technicals(hist["bars"])
    except Exception as exc:
        tech = {"error": str(exc)}

    try:
        fund = score_fundamentals(mds.get_fundamentals(norm))
        fund_raw = mds.get_fundamentals(norm)
    except Exception as exc:
        fund = {"error": str(exc)}
        fund_raw = {}

    articles = mds.get_news(norm, limit=6)
    sentiment = analyze_news_sentiment(norm, articles)

    return {
        "symbol": norm,
        "technicals": tech,
        "fundamentals": fund,
        "fundamentals_raw": fund_raw,
        "sentiment": sentiment,
        "news": articles,
    }


@router.get("/status")
def market_status():
    return {
        "nse_open": is_market_open("XNSE"),
        "nasdaq_open": is_market_open("XNAS"),
    }
