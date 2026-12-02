from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import numpy as np
import pandas as pd

try:
    import quantstats as qs  # type: ignore
except ImportError:  # pragma: no cover
    qs = None


def compute_risk_metrics(
    returns_series: pd.Series,
    benchmark_returns: pd.Series | None = None,
) -> dict[str, Any]:
    """
    Compute portfolio risk metrics: Sharpe, Sortino, Max Drawdown, Annualized Volatility,
    95% Daily Historical VaR, Beta (if benchmark provided), and drawdown series.
    """
    clean = returns_series.dropna().astype(float)
    if len(clean) < 10:
        return {
            "sharpe": "0.00",
            "sortino": "0.00",
            "max_drawdown_percent": "0.00",
            "annualized_volatility_percent": "0.00",
            "var_95_daily_percent": "0.00",
            "beta": None,
            "drawdown_series": [],
            "assumptions": "Insufficient historical return observations (<10 days).",
        }

    if qs is not None:
        sharpe = float(qs.stats.sharpe(clean))
        sortino = float(qs.stats.sortino(clean))
        max_dd = float(qs.stats.max_drawdown(clean)) * 100.0
        vol = float(qs.stats.volatility(clean)) * 100.0
    else:
        mean_ret = float(clean.mean()) * 252
        vol_dec = float(clean.std()) * np.sqrt(252)
        sharpe = mean_ret / vol_dec if vol_dec > 0 else 0.0
        downside = clean[clean < 0]
        down_std = float(downside.std()) * np.sqrt(252) if len(downside) > 0 else 0.0
        sortino = mean_ret / down_std if down_std > 0 else 0.0
        cum = (1.0 + clean).cumprod()
        peak = cum.cummax()
        max_dd = float(((cum - peak) / peak).min()) * 100.0
        vol = vol_dec * 100.0

    cum = (1.0 + clean).cumprod()
    peak = cum.cummax()
    dd_series_raw = ((cum - peak) / peak) * 100.0
    dd_series = [
        {"date": idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx), "drawdown_percent": round(float(v), 2)}
        for idx, v in dd_series_raw.tail(90).items()
    ]

    beta_val = None
    if benchmark_returns is not None and len(benchmark_returns.dropna()) >= 10:
        aligned = pd.concat([clean, benchmark_returns.astype(float)], axis=1).dropna()
        if len(aligned) >= 10:
            var_b = float(aligned.iloc[:, 1].var())
            if var_b > 0:
                cov = float(aligned.iloc[:, 0].cov(aligned.iloc[:, 1]))
                beta_val = str(Decimal(str(round(cov / var_b, 2))))

    var_95 = float(np.percentile(clean, 5)) * 100.0
    return {
        "sharpe": str(Decimal(str(round(sharpe, 2)))),
        "sortino": str(Decimal(str(round(sortino, 2)))),
        "max_drawdown_percent": str(Decimal(str(round(max_dd, 2)))),
        "annualized_volatility_percent": str(Decimal(str(round(vol, 2)))),
        "var_95_daily_percent": str(Decimal(str(round(var_95, 2)))),
        "beta": beta_val,
        "drawdown_series": dd_series,
        "assumptions": "252 trading days/year; historical daily returns; past volatility does not guarantee future risk.",
    }


def compute_correlation_matrix(returns_df: pd.DataFrame) -> dict[str, Any]:
    if returns_df.empty or returns_df.shape[1] < 2:
        return {"symbols": list(returns_df.columns), "matrix": []}
    corr = returns_df.corr().round(2)
    symbols = list(corr.columns)
    matrix = []
    for r_sym in symbols:
        row = {"symbol": r_sym}
        for c_sym in symbols:
            val = corr.loc[r_sym, c_sym]
            row[c_sym] = 0.0 if pd.isna(val) else float(val)
        matrix.append(row)
    return {"symbols": symbols, "matrix": matrix}


def run_scenario_simulation(
    valuation: dict[str, Any],
    scenario_type: str,
    shock_percent: Decimal,
    target: str | None = None,
) -> dict[str, Any]:
    """
    Hypothetical stress-test simulation (NOT a prediction).
    scenario_type: MARKET_SHOCK | SECTOR_SHOCK | HOLDING_SHOCK
    """
    total_before = Decimal(str(valuation["total_value_inr"]))
    cash_inr = Decimal(str(valuation["virtual_cash_inr"]))
    impacted_holdings: list[dict[str, Any]] = []
    total_holdings_after = Decimal("0.00")

    for h in valuation.get("holdings", []):
        mv = Decimal(str(h["market_value_inr"]))
        apply_shock = False
        if scenario_type == "MARKET_SHOCK":
            apply_shock = True
        elif scenario_type == "SECTOR_SHOCK" and target:
            apply_shock = h.get("sector", "").lower() == target.lower()
        elif scenario_type == "HOLDING_SHOCK" and target:
            apply_shock = h.get("symbol", "").upper() == target.upper()

        factor = (Decimal("1") + (shock_percent / Decimal("100"))) if apply_shock else Decimal("1")
        mv_after = max(Decimal("0.00"), (mv * factor).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
        total_holdings_after += mv_after
        impacted_holdings.append(
            {
                "symbol": h["symbol"],
                "sector": h.get("sector", "Diversified"),
                "before_inr": str(mv),
                "after_inr": str(mv_after),
                "delta_inr": str(mv_after - mv),
                "shock_applied": apply_shock,
            }
        )

    total_after = (cash_inr + total_holdings_after).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    delta_total = total_after - total_before
    delta_pct = (
        ((delta_total / total_before) * Decimal("100")).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if total_before > 0
        else Decimal("0.00")
    )

    return {
        "is_simulation": True,
        "disclaimer": "Hypothetical stress-test simulation only, not a market prediction.",
        "scenario_type": scenario_type,
        "target": target,
        "shock_percent": str(shock_percent),
        "portfolio_before_inr": str(total_before),
        "portfolio_after_inr": str(total_after),
        "estimated_impact_inr": str(delta_total),
        "estimated_impact_percent": str(delta_pct),
        "holdings": impacted_holdings,
    }
