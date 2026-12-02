from __future__ import annotations

from typing import Any

import pandas as pd

from app.financial.portfolio_optimizer import optimize_portfolio_weights
from app.integrations.market_data import MarketDataService, get_market_data_service


def run_portfolio_optimization(
    symbols: list[str],
    market_data: MarketDataService | None = None,
) -> dict[str, Any]:
    """Fetch historical closes for symbols and compute optimal weights (<= 35% cap)."""
    mds = market_data or get_market_data_service()
    series_map: dict[str, pd.Series] = {}

    for sym in symbols:
        hist = mds.get_history(sym, period="1y", interval="1d")
        bars = hist.get("bars", [])
        if bars:
            df = pd.DataFrame(bars)
            df["date"] = pd.to_datetime(df["date"])
            series_map[sym] = df.set_index("date")["close"]

    price_df = pd.DataFrame(series_map)
    return optimize_portfolio_weights(price_df)
