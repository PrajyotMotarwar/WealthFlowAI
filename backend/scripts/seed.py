"""Seed script creating a demo user and multi-currency paper portfolio."""
from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.core.db import SessionLocal, init_db
from app.core.security import get_password_hash
from app.models.entities import Holding, Notification, Portfolio, SIPPlan, User


def seed_demo_data() -> None:
    init_db()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "demo@wealthflow.local").first()
        if user is None:
            user = User(
                email="demo@wealthflow.local",
                full_name="Aarav Mehta (Demo)",
                hashed_password=get_password_hash("demo1234"),
                risk_profile="moderate",
                risk_score=62,
            )
            db.add(user)
            db.flush()

            portfolio = Portfolio(
                user_id=user.id,
                name="Global Multi-Currency Paper Portfolio",
                base_currency="INR",
                virtual_cash_inr=Decimal("450000.0000"),
            )
            db.add(portfolio)
            db.flush()

            holdings = [
                Holding(
                    portfolio_id=portfolio.id,
                    symbol="RELIANCE.NS",
                    asset_type="EQUITY",
                    exchange="NSE",
                    currency="INR",
                    sector="Energy",
                    quantity=Decimal("50"),
                    avg_cost_original=Decimal("1280.00"),
                    avg_cost_inr=Decimal("1280.00"),
                ),
                Holding(
                    portfolio_id=portfolio.id,
                    symbol="TCS.NS",
                    asset_type="EQUITY",
                    exchange="NSE",
                    currency="INR",
                    sector="Technology",
                    quantity=Decimal("30"),
                    avg_cost_original=Decimal("3950.00"),
                    avg_cost_inr=Decimal("3950.00"),
                ),
                Holding(
                    portfolio_id=portfolio.id,
                    symbol="AAPL",
                    asset_type="EQUITY",
                    exchange="NASDAQ",
                    currency="USD",
                    sector="Technology",
                    quantity=Decimal("10"),
                    avg_cost_original=Decimal("215.00"),
                    avg_cost_inr=Decimal("18167.50"),
                ),
                Holding(
                    portfolio_id=portfolio.id,
                    symbol="MSFT",
                    asset_type="EQUITY",
                    exchange="NASDAQ",
                    currency="USD",
                    sector="Technology",
                    quantity=Decimal("4"),
                    avg_cost_original=Decimal("410.00"),
                    avg_cost_inr=Decimal("34645.00"),
                ),
                Holding(
                    portfolio_id=portfolio.id,
                    symbol="119551",
                    asset_type="MUTUAL_FUND",
                    exchange="AMFI",
                    currency="INR",
                    sector="Diversified Equity",
                    quantity=Decimal("1250.5000"),
                    avg_cost_original=Decimal("82.40"),
                    avg_cost_inr=Decimal("82.40"),
                ),
            ]
            db.add_all(holdings)

            sip = SIPPlan(
                portfolio_id=portfolio.id,
                plan_type="SIP",
                symbol="119551",
                asset_type="MUTUAL_FUND",
                scheme_code="119551",
                amount_inr=Decimal("15000.00"),
                step_up_percent=Decimal("10.00"),
                frequency="MONTHLY",
                day_of_month=5,
                next_run_date=date.today() + timedelta(days=5),
                is_active=True,
            )
            db.add(sip)

            notif = Notification(
                user_id=user.id,
                title="Welcome to WealthFlow AI (Paper Trading)",
                message=(
                    "Your multi-currency paper portfolio is initialized with ₹4,50,000 virtual cash "
                    "plus NSE, NASDAQ, and Indian Mutual Fund holdings."
                ),
                severity="INFO",
                category="SYSTEM",
            )
            db.add(notif)
            db.commit()
            print("Seeded demo user: demo@wealthflow.local / demo1234")
        else:
            print("Demo user already exists.")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo_data()
