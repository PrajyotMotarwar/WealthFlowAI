from __future__ import annotations

from decimal import Decimal
from typing import Any

import numpy as np
import pandas as pd

try:
    import pandas_ta as ta  # type: ignore
except ImportError:  # pragma: no cover
    ta = None


def _clean_num(val: Any) -> float | None:
    if val is None or pd.isna(val):
        return None
    return round(float(val), 4)


def analyze_technicals(
    bars: list[dict[str, Any]],
    sma_period: int = 20,
    ema_period: int = 50,
    rsi_period: int = 14,
    bb_period: int = 20,
) -> dict[str, Any]:
    """
    Compute deterministic technical indicators & chart overlay series:
    SMA, EMA, RSI, MACD(12,26,9), Bollinger Bands, and ATR(14).
    """
    if len(bars) < 20:
        raise ValueError("At least 20 OHLCV bars are required for technical analysis")

    df = pd.DataFrame(bars)
    close = df["close"].astype(float)
    high = df["high"].astype(float)
    low = df["low"].astype(float)

    sma_s = close.rolling(sma_period).mean()
    ema_s = close.ewm(span=ema_period, adjust=False).mean()

    if ta is not None:
        rsi_s = ta.rsi(close, length=rsi_period)
        macd_df = ta.macd(close, fast=12, slow=26, signal=9)
        bb_df = ta.bbands(close, length=bb_period, std=2)
        atr_s = ta.atr(high, low, close, length=14)
        macd_s = macd_df.iloc[:, 0] if macd_df is not None else pd.Series(0.0, index=df.index)
        macd_sig_s = macd_df.iloc[:, 2] if macd_df is not None and macd_df.shape[1] > 2 else pd.Series(0.0, index=df.index)
        bb_upper_s = bb_df.iloc[:, 2] if bb_df is not None and bb_df.shape[1] > 2 else sma_s
        bb_lower_s = bb_df.iloc[:, 0] if bb_df is not None else sma_s
    else:
        delta = close.diff()
        gain = delta.clip(lower=0).rolling(rsi_period).mean()
        loss = (-delta.clip(upper=0)).rolling(rsi_period).mean()
        rs = gain / loss.replace(0, 1e-9)
        rsi_s = 100 - (100 / (1 + rs))
        ema12 = close.ewm(span=12, adjust=False).mean()
        ema26 = close.ewm(span=26, adjust=False).mean()
        macd_s = ema12 - ema26
        macd_sig_s = macd_s.ewm(span=9, adjust=False).mean()
        std_bb = close.rolling(bb_period).std()
        ma_bb = close.rolling(bb_period).mean()
        bb_upper_s = ma_bb + 2 * std_bb
        bb_lower_s = ma_bb - 2 * std_bb
        tr = pd.concat(
            [high - low, (high - close.shift()).abs(), (low - close.shift()).abs()],
            axis=1,
        ).max(axis=1)
        atr_s = tr.rolling(14).mean()

    last_close = float(close.iloc[-1])
    rsi_val = _clean_num(rsi_s.iloc[-1]) or 50.0
    sma_val = _clean_num(sma_s.iloc[-1]) or last_close
    ema_val = _clean_num(ema_s.iloc[-1]) or last_close
    macd_val = _clean_num(macd_s.iloc[-1]) or 0.0
    macd_signal = _clean_num(macd_sig_s.iloc[-1]) or 0.0
    bb_upper = _clean_num(bb_upper_s.iloc[-1]) or last_close
    bb_lower = _clean_num(bb_lower_s.iloc[-1]) or last_close
    atr_val = _clean_num(atr_s.iloc[-1]) or 0.0

    signals: list[str] = []
    if rsi_val < 30:
        signals.append(f"RSI({rsi_period}) Oversold (<30)")
    elif rsi_val > 70:
        signals.append(f"RSI({rsi_period}) Overbought (>70)")
    else:
        signals.append(f"RSI({rsi_period}) Neutral ({rsi_val:.1f})")

    if last_close > sma_val:
        signals.append(f"Price above SMA({sma_period})")
    else:
        signals.append(f"Price below SMA({sma_period})")

    if macd_val > macd_signal:
        signals.append("MACD Bullish Crossover")
    else:
        signals.append("MACD Bearish Momentum")

    bias = "BULLISH" if (last_close > ema_val and macd_val > macd_signal) else (
        "BEARISH" if (last_close < ema_val and macd_val < macd_signal) else "NEUTRAL"
    )

    series = []
    for i in range(len(df)):
        series.append(
            {
                "date": df["date"].iloc[i],
                "sma": _clean_num(sma_s.iloc[i]),
                "ema": _clean_num(ema_s.iloc[i]),
                "bb_upper": _clean_num(bb_upper_s.iloc[i]),
                "bb_lower": _clean_num(bb_lower_s.iloc[i]),
                "rsi": _clean_num(rsi_s.iloc[i]),
                "macd": _clean_num(macd_s.iloc[i]),
                "macd_signal": _clean_num(macd_sig_s.iloc[i]),
            }
        )

    return {
        "last_close": str(Decimal(str(round(last_close, 4)))),
        "sma": str(Decimal(str(round(sma_val, 4)))),
        "ema": str(Decimal(str(round(ema_val, 4)))),
        "ema_20": str(Decimal(str(round(sma_val, 4)))),
        "ema_50": str(Decimal(str(round(ema_val, 4)))),
        "rsi_14": str(Decimal(str(round(rsi_val, 2)))),
        "macd": str(Decimal(str(round(macd_val, 4)))),
        "macd_signal": str(Decimal(str(round(macd_signal, 4)))),
        "bb_upper": str(Decimal(str(round(bb_upper, 4)))),
        "bb_lower": str(Decimal(str(round(bb_lower, 4)))),
        "atr_14": str(Decimal(str(round(atr_val, 4)))),
        "technical_bias": bias,
        "signals": signals,
        "series": series,
    }
