from __future__ import annotations

from decimal import Decimal
from typing import Any

import numpy as np
import pandas as pd
from scipy.optimize import minimize

try:
    from pypfopt import EfficientFrontier, expected_returns, risk_models  # type: ignore
except ImportError:  # pragma: no cover
    EfficientFrontier = None  # type: ignore


MAX_SINGLE_WEIGHT = 0.35


def optimize_portfolio_weights(price_df: pd.DataFrame) -> dict[str, Any]:
    """
    Mean-variance portfolio optimization with a strict 35% max weight cap per asset.
    Uses PyPortfolioOpt when available, with SciPy SLSQP fallback.
    """
    if price_df.empty or price_df.shape[1] < 2:
        raise ValueError("At least 2 assets with price history are required for optimization")

    clean_df = price_df.dropna(how="any")
    if len(clean_df) < 20:
        raise ValueError("At least 20 aligned price observations are required")

    symbols = list(clean_df.columns)
    n = len(symbols)
    effective_cap = max(MAX_SINGLE_WEIGHT, 1.0 / n)

    if EfficientFrontier is not None:
        mu = expected_returns.mean_historical_return(clean_df)
        cov = risk_models.sample_cov(clean_df)
        ef = EfficientFrontier(mu, cov, weight_bounds=(0.0, effective_cap))
        ef.max_sharpe()
        cleaned = ef.clean_weights()
        exp_ret, ann_vol, sharpe = ef.portfolio_performance()
        weights = {k: str(Decimal(str(round(v, 4)))) for k, v in cleaned.items()}
        return {
            "weights": weights,
            "expected_annual_return_percent": str(Decimal(str(round(exp_ret * 100, 2)))),
            "expected_annual_volatility_percent": str(Decimal(str(round(ann_vol * 100, 2)))),
            "sharpe_ratio": str(Decimal(str(round(sharpe, 2)))),
            "max_weight_cap": str(Decimal(str(round(effective_cap, 2)))),
        }

    # SciPy SLSQP fallback
    rets = clean_df.pct_change().dropna()
    mu = rets.mean().values * 252
    cov = rets.cov().values * 252

    def neg_sharpe(w: np.ndarray) -> float:
        p_ret = float(np.dot(w, mu))
        p_vol = float(np.sqrt(np.dot(w.T, np.dot(cov, w))))
        return -(p_ret / p_vol) if p_vol > 1e-9 else 0.0

    bounds = tuple((0.0, effective_cap) for _ in range(n))
    constraints = ({"type": "eq", "fun": lambda w: np.sum(w) - 1.0},)
    init_w = np.array([1.0 / n] * n)
    res = minimize(neg_sharpe, init_w, method="SLSQP", bounds=bounds, constraints=constraints)
    opt_w = res.x if res.success else init_w
    p_ret = float(np.dot(opt_w, mu))
    p_vol = float(np.sqrt(np.dot(opt_w.T, np.dot(cov, opt_w))))
    sharpe = p_ret / p_vol if p_vol > 1e-9 else 0.0

    weights = {sym: str(Decimal(str(round(float(w), 4)))) for sym, w in zip(symbols, opt_w)}
    return {
        "weights": weights,
        "expected_annual_return_percent": str(Decimal(str(round(p_ret * 100, 2)))),
        "expected_annual_volatility_percent": str(Decimal(str(round(p_vol * 100, 2)))),
        "sharpe_ratio": str(Decimal(str(round(sharpe, 2)))),
        "max_weight_cap": str(Decimal(str(round(effective_cap, 2)))),
    }
