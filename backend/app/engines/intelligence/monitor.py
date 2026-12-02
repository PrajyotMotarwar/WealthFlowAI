from __future__ import annotations

import logging
from datetime import datetime, time, timedelta, timezone
from decimal import Decimal
from typing import Any

import pandas as pd

logger = logging.getLogger(__name__)


def is_market_open(exchange_code: str = "XNSE") -> bool:
    """Check if an exchange (e.g., XNSE/XBOM, XNAS) is currently open."""
    code = "XBOM" if exchange_code == "XNSE" else exchange_code
    try:
        import exchange_calendars as xcals

        cal = xcals.get_calendar(code)
        now_utc = pd.Timestamp(datetime.now(timezone.utc))
        return bool(cal.is_open_on_minute(now_utc))
    except Exception:
        # Deterministic IST (UTC+5:30) fallback for Indian exchanges
        if exchange_code in ("XNSE", "XBOM", "NSE", "BSE"):
            ist_now = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
            if ist_now.weekday() >= 5:
                return False
            return time(9, 15) <= ist_now.time() <= time(15, 30)
        return False


def detect_market_drop(quote: dict[str, Any], threshold_percent: Decimal = Decimal("-2.0")) -> bool:
    """Return True if a holding or benchmark has dropped below threshold_percent."""
    change_pct = Decimal(str(quote.get("change_percent", "0")))
    return change_pct <= threshold_percent
