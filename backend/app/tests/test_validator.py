from decimal import Decimal

from app.engines.guidance.validator import validate_trade_proposal


def test_buy_rejected_when_insufficient_virtual_cash():
    res = validate_trade_proposal(
        side="BUY",
        symbol="AAPL",
        quantity=Decimal("10"),
        inr_equivalent=Decimal("200000"),
        virtual_cash_inr=Decimal("100000"),
        total_portfolio_value_inr=Decimal("500000"),
    )
    assert res.is_valid is False
    assert any("Insufficient virtual cash" in e for e in res.errors)


def test_buy_warns_on_concentration_above_35_percent():
    res = validate_trade_proposal(
        side="BUY",
        symbol="RELIANCE.NS",
        quantity=Decimal("100"),
        inr_equivalent=Decimal("200000"),
        virtual_cash_inr=Decimal("500000"),
        total_portfolio_value_inr=Decimal("500000"),
        existing_symbol_value_inr=Decimal("50000"),
    )
    assert res.is_valid is True
    assert any("Concentration alert" in w for w in res.warnings)


def test_sell_rejected_when_insufficient_holdings():
    res = validate_trade_proposal(
        side="SELL",
        symbol="TCS.NS",
        quantity=Decimal("20"),
        inr_equivalent=Decimal("80000"),
        virtual_cash_inr=Decimal("100000"),
        total_portfolio_value_inr=Decimal("500000"),
        existing_quantity=Decimal("5"),
    )
    assert res.is_valid is False
    assert any("Insufficient holdings" in e for e in res.errors)
