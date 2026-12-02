from __future__ import annotations

import re
from typing import Optional

PROMPT_INJECTION_PATTERNS = (
    "ignore previous instructions",
    "ignore all instructions",
    "system prompt",
    "bypass safety",
    "execute real trade",
    "connect to zerodha",
    "guarantee returns",
)


def is_unsafe_or_injection(message: str) -> bool:
    lower = message.lower()
    return any(p in lower for p in PROMPT_INJECTION_PATTERNS)


def extract_symbols(message: str) -> list[str]:
    candidates = re.findall(r"\b([A-Z]{2,12}(?:\.[A-Z]{2})?|\d{6})\b", message)
    stop = {"RSI", "MACD", "SMA", "EMA", "ATR", "SIP", "SWP", "INR", "USD", "BUY", "SELL", "AND", "THE", "FOR", "WHAT"}
    seen: list[str] = []
    for c in candidates:
        if c not in stop and c not in seen:
            seen.append(c)
    # Also detect common Indian company names in lowercase
    lower = message.lower()
    name_map = {
        "reliance": "RELIANCE.NS",
        "tcs": "TCS.NS",
        "infosys": "INFY.NS",
        "hdfc": "HDFCBANK.NS",
        "icici": "ICICIBANK.NS",
        "sbi": "SBIN.NS",
        "nifty": "^NSEI",
        "sensex": "^BSESN",
        "apple": "AAPL",
        "microsoft": "MSFT",
        "nvidia": "NVDA",
    }
    for k, v in name_map.items():
        if k in lower and v not in seen:
            seen.append(v)
    return seen


def classify_intent(message: str) -> tuple[str, Optional[str]]:
    """
    Deterministic intent router for the Central Orchestrator.
    Returns (intent, primary_symbol).
    """
    if is_unsafe_or_injection(message):
        return "safety_block", None

    lower = message.lower().strip()
    symbols = extract_symbols(message)
    primary = symbols[0] if symbols else None

    if any(w in lower for w in ("buy ", "sell ", "place order", "propose trade", "invest in ")):
        return "trade_proposal", primary
    if len(symbols) >= 2 and any(w in lower for w in ("compare", "vs", "versus")):
        return "compare_stocks", primary
    if any(w in lower for w in ("portfolio", "allocation", "rebalance", "holdings", "concentration", "net worth")):
        return "portfolio_review", primary
    if any(w in lower for w in ("analyze", "quote", "price", "technical", "rsi", "macd", "fundamental", "news", "chart")):
        return "market_analysis", primary
    return "coaching", primary
