from __future__ import annotations

from contextlib import asynccontextmanager
import logging

from apscheduler.schedulers.background import BackgroundScheduler
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import alerts, auth, calculators, markets, orchestrator, orders, portfolio, watchlists
from app.core.cache import get_cache
from app.core.config import get_settings
from app.core.db import SessionLocal, init_db
from app.engines.execution.sip_scheduler import run_due_sip_swp_plans, run_market_monitor_job

logger = logging.getLogger(__name__)
settings = get_settings()
scheduler = BackgroundScheduler()


def _scheduled_market_check() -> None:
    db = SessionLocal()
    try:
        run_market_monitor_job(db)
    except Exception as exc:
        logger.warning("Scheduled market check error: %s", exc)
    finally:
        db.close()


def _scheduled_sip_swp_run() -> None:
    db = SessionLocal()
    try:
        run_due_sip_swp_plans(db)
    except Exception as exc:
        logger.warning("Scheduled SIP/SWP run error: %s", exc)
    finally:
        db.close()


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if not scheduler.running:
        scheduler.add_job(_scheduled_market_check, "interval", minutes=15, id="market_check_15m", replace_existing=True)
        scheduler.add_job(_scheduled_sip_swp_run, "cron", hour=10, minute=0, id="daily_sip_swp_10am", replace_existing=True)
        scheduler.start()
    try:
        yield
    finally:
        if scheduler.running:
            scheduler.shutdown(wait=False)


app = FastAPI(
    title=settings.APP_NAME,
    description="Local-first multi-agent Paper Trading & Financial Coaching Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(calculators.router)
app.include_router(markets.router)
app.include_router(portfolio.router)
app.include_router(orders.router)
app.include_router(orchestrator.router)
app.include_router(watchlists.router)
app.include_router(alerts.router)


@app.get("/health")
def health():
    cache = get_cache()
    return {
        "status": "ok",
        "paper_trading_only": True,
        "redis_connected": cache.is_redis_connected,
        "llm_provider": settings.LLM_PROVIDER,
    }
