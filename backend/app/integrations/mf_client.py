from __future__ import annotations

from decimal import Decimal
from typing import Any

import httpx


class MutualFundClient:
    """Indian Mutual Fund NAV & history adapter via api.mfapi.in."""

    BASE_URL = "https://api.mfapi.in/mf"

    def search(self, query: str) -> list[dict[str, Any]]:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(f"{self.BASE_URL}/search", params={"q": query})
        resp.raise_for_status()
        return resp.json() or []

    def get_scheme_nav(self, scheme_code: str) -> dict[str, Any]:
        with httpx.Client(timeout=10.0) as client:
            resp = client.get(f"{self.BASE_URL}/{scheme_code}")
        resp.raise_for_status()
        payload = resp.json()
        meta = payload.get("meta", {})
        data = payload.get("data", [])
        if not data:
            raise ValueError(f"No NAV data found for scheme {scheme_code}")

        latest = data[0]
        nav_dec = Decimal(str(latest["nav"]))
        return {
            "scheme_code": str(meta.get("scheme_code", scheme_code)),
            "scheme_name": meta.get("scheme_name", f"MF-{scheme_code}"),
            "fund_house": meta.get("fund_house", "Unknown"),
            "scheme_category": meta.get("scheme_category", "Mutual Fund"),
            "nav": str(nav_dec),
            "nav_date": latest["date"],
            "currency": "INR",
            "history": data[:365],
            "provider": "mfapi.in",
        }
