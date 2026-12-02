from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Any

import httpx

from app.core.config import get_settings

logger = logging.getLogger(__name__)


class NewsClient:
    """Financial news adapter supporting Finnhub and Marketaux."""

    def get_news(self, symbol: str, limit: int = 8) -> list[dict[str, Any]]:
        settings = get_settings()
        clean_sym = symbol.split(".")[0].upper()

        if settings.FINNHUB_API_KEY:
            try:
                end_dt = date.today().isoformat()
                start_dt = (date.today() - timedelta(days=14)).isoformat()
                with httpx.Client(timeout=8.0) as client:
                    resp = client.get(
                        "https://finnhub.io/api/v1/company-news",
                        params={
                            "symbol": clean_sym,
                            "from": start_dt,
                            "to": end_dt,
                            "token": settings.FINNHUB_API_KEY,
                        },
                    )
                resp.raise_for_status()
                items = resp.json() or []
                return [
                    {
                        "title": item.get("headline", ""),
                        "source": item.get("source", "Finnhub"),
                        "url": item.get("url", ""),
                        "published_at": str(item.get("datetime", "")),
                        "summary": item.get("summary", ""),
                    }
                    for item in items[:limit]
                ]
            except Exception as exc:
                logger.warning("Finnhub news fetch failed for %s: %s", symbol, exc)

        if settings.MARKETAUX_API_KEY:
            try:
                with httpx.Client(timeout=8.0) as client:
                    resp = client.get(
                        "https://api.marketaux.com/v1/news/all",
                        params={
                            "symbols": clean_sym,
                            "limit": limit,
                            "api_token": settings.MARKETAUX_API_KEY,
                        },
                    )
                resp.raise_for_status()
                items = (resp.json() or {}).get("data", [])
                return [
                    {
                        "title": item.get("title", ""),
                        "source": item.get("source", "Marketaux"),
                        "url": item.get("url", ""),
                        "published_at": item.get("published_at", ""),
                        "summary": item.get("description", ""),
                    }
                    for item in items[:limit]
                ]
            except Exception as exc:
                logger.warning("Marketaux news fetch failed for %s: %s", symbol, exc)

        # Fallback: return empty list if no news API keys are configured
        return []
