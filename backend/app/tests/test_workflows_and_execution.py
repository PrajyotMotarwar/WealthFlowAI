from decimal import Decimal
import uuid

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.db import Base
from app.engines.execution.paper_broker import execute_approved_order, propose_paper_order
from app.engines.guidance.coach import MANDATORY_DISCLAIMER, generate_coaching_response
from app.models.entities import Portfolio, User
from app.orchestrator.workflows import resume_orchestrator_turn, run_orchestrator_turn


class _FakeMarketData:
    def get_quote(self, symbol: str):
        return {
            "symbol": symbol,
            "price": "100.00",
            "currency": "USD" if "." not in symbol else "INR",
            "exchange": "NASDAQ" if "." not in symbol else "NSE",
        }

    def get_fx_rate(self, base: str, target: str = "INR"):
        return Decimal("84.00") if base == "USD" else Decimal("1.00")


def test_langgraph_interrupt_and_resume_approval():
    thread_id = f"test-{uuid.uuid4().hex}"
    res1 = run_orchestrator_turn(
        thread_id=thread_id,
        message="Buy 2 shares of AAPL",
        user_id=1,
        portfolio_id=1,
        trade_proposal={"symbol": "AAPL", "side": "BUY", "quantity": "2"},
    )
    assert res1["status"] == "INTERRUPTED"
    assert res1["interrupt"]["type"] == "TRADE_APPROVAL_REQUIRED"

    res2 = resume_orchestrator_turn(thread_id=thread_id, approved=True, reason="Confirmed")
    assert res2["status"] == "COMPLETED"
    assert res2["execution_result"]["status"] == "APPROVED_FOR_EXECUTION"
    assert MANDATORY_DISCLAIMER in res2["response"]


def test_idempotent_paper_order_execution():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()

    user = User(email="t@example.com", full_name="Tester", hashed_password="x")
    db.add(user)
    db.flush()
    portfolio = Portfolio(user_id=user.id, virtual_cash_inr=Decimal("100000.0000"))
    db.add(portfolio)
    db.commit()

    fake_mds = _FakeMarketData()
    proposal = propose_paper_order(
        db=db,
        user=user,
        portfolio=portfolio,
        symbol="AAPL",
        side="BUY",
        quantity=Decimal("2"),
        idempotency_key="idem-123",
        market_data=fake_mds,
    )
    order = proposal["order"]
    assert order.status == "PENDING_APPROVAL"
    assert order.original_currency == "USD"
    assert order.original_amount == Decimal("200.0000")
    assert order.exchange_rate_used == Decimal("84.00000000")
    assert order.inr_equivalent == Decimal("16800.0000")

    executed_1 = execute_approved_order(db=db, order_id=order.id, user_id=user.id)
    assert executed_1.status == "EXECUTED"
    db.refresh(portfolio)
    assert portfolio.virtual_cash_inr == Decimal("83200.0000")

    # Idempotent replay must not double-debit cash
    executed_2 = execute_approved_order(db=db, order_id=order.id, user_id=user.id)
    assert executed_2.status == "EXECUTED"
    db.refresh(portfolio)
    assert portfolio.virtual_cash_inr == Decimal("83200.0000")


def test_coach_always_includes_disclaimer():
    reply = generate_coaching_response("What is rupee cost averaging?")
    assert reply.endswith(MANDATORY_DISCLAIMER)
