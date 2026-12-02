from __future__ import annotations

import logging
from decimal import Decimal

import httpx

logger = logging.getLogger(__name__)

# Conservative static fallback rates if external FX API is unreachable offline
FALLBACK_RATES_TO_INR: dict[str, Decimal] = {
    "INR": Decimal("1.0000"),
    "USD": Decimal("84.5000"),
    "EUR": Decimal("91.2000"),
    "GBP": Decimal("107.4000"),
    "JPY": Decimal("0.5500"),
    "SGD": Decimal("63.1000"),
}


class FXClient:
    """Foreign exchange rate adapter using Frankfurter API v2 (api.frankfurter.dev)."""

    BASE_URL = "https://api.frankfurter.dev/v1/latest"

    def get_rate(self, base: str, target: str = "INR") -> Decimal:
        base_u = base.upper()
        target_u = target.upper()
        if base_u == target_u:
            return Decimal("1.00000000")

        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.get(self.BASE_URL, params={"base": base_u, "symbols": target_u})
            resp.raise_for_status()
            data = resp.json()
            rate_val = data.get("rates", {}).get(target_u)
            if rate_val is not None:
                return Decimal(str(rate_val))
        except Exception as exc:
            logger.warning("Frankfurter FX API failed (%s -> %s): %s; using fallback", base_u, target_u, exc)

        if target_u == "INR" and base_u in FALLBACK_RATES_TO_INR:
            return FALLBACK_RATES_TO_INR[base_u]
        if base_u == "INR" and target_u in FALLBACK_RATES_TO_INR:
            return (Decimal("1") / FALLBACK_RATES_TO_INR[target_u]).quantize(Decimal("0.00000001"))
        if base_u in FALLBACK_RATES_TO_INR and target_u in FALLBACK_RATES_TO_INR:
            return (FALLBACK_RATES_TO_INR[base_u] / FALLBACK_RATES_TO_INR[target_u]).quantize(
                Decimal("0.00000001")
            )
        raise ValueError(f"Unsupported FX pair {base_u}/{target_u}")
