from datetime import date
from decimal import Decimal

import pytest

from app.financial.calculators import (
    calculate_cagr,
    calculate_goal_plan,
    calculate_lumpsum,
    calculate_retirement_plan,
    calculate_sip,
    calculate_step_up_sip,
    calculate_swp,
    calculate_xirr,
)


def test_calculate_sip_precision():
    res = calculate_sip(
        monthly_investment=Decimal("10000"),
        annual_rate_percent=Decimal("12"),
        years=10,
    )
    assert res["total_invested"] == Decimal("1200000.00")
    assert res["future_value"] == Decimal("2323390.76")
    assert res["estimated_returns"] == Decimal("1123390.76")
    assert len(res["yearly_breakdown"]) == 10


def test_calculate_sip_zero_rate():
    res = calculate_sip(
        monthly_investment=Decimal("5000"),
        annual_rate_percent=Decimal("0"),
        years=2,
    )
    assert res["total_invested"] == Decimal("120000.00")
    assert res["future_value"] == Decimal("120000.00")


def test_calculate_step_up_sip():
    base = calculate_sip(Decimal("10000"), Decimal("12"), 5)
    step = calculate_step_up_sip(Decimal("10000"), Decimal("12"), Decimal("10"), 5)
    assert step["total_invested"] > base["total_invested"]
    assert step["future_value"] > base["future_value"]


def test_calculate_lumpsum():
    res = calculate_lumpsum(Decimal("100000"), Decimal("10"), 3)
    assert res["future_value"] == Decimal("133100.00")
    assert res["estimated_returns"] == Decimal("33100.00")


def test_calculate_swp_sustainable():
    res = calculate_swp(
        initial_corpus=Decimal("5000000"),
        monthly_withdrawal=Decimal("25000"),
        annual_rate_percent=Decimal("8"),
        years=10,
    )
    assert res["depleted"] is False
    assert res["months_lasted"] == 120
    assert res["final_corpus"] > Decimal("5000000.00")


def test_calculate_swp_depletes():
    res = calculate_swp(
        initial_corpus=Decimal("100000"),
        monthly_withdrawal=Decimal("20000"),
        annual_rate_percent=Decimal("6"),
        years=5,
    )
    assert res["depleted"] is True
    assert res["final_corpus"] == Decimal("0.00")
    assert res["months_lasted"] < 12


def test_calculate_cagr():
    res = calculate_cagr(Decimal("100000"), Decimal("200000"), Decimal("5"))
    assert res["cagr_percent"] == Decimal("14.87")


def test_calculate_xirr_exact_annual():
    flows = [
        (date(2024, 1, 1), Decimal("-100000")),
        (date(2025, 1, 1), Decimal("112000")),
    ]
    res = calculate_xirr(flows)
    # 366 days in 2024 (leap year) -> ~11.97%
    assert Decimal("11.90") <= res["xirr_percent"] <= Decimal("12.05")


def test_calculate_xirr_requires_opposite_signs():
    with pytest.raises(ValueError):
        calculate_xirr([(date(2024, 1, 1), Decimal("-100")), (date(2025, 1, 1), Decimal("-100"))])


def test_calculate_retirement_and_goal():
    ret = calculate_retirement_plan(
        current_age=30,
        retirement_age=60,
        monthly_expense_today=Decimal("60000"),
        inflation_rate_percent=Decimal("6"),
        post_retirement_return_percent=Decimal("7.5"),
        life_expectancy=85,
        current_corpus=Decimal("500000"),
        expected_pre_retirement_return_percent=Decimal("12"),
    )
    assert ret["years_to_retirement"] == 30
    assert ret["required_corpus"] > Decimal("0")
    assert ret["required_monthly_sip"] > Decimal("0")

    goal = calculate_goal_plan(
        target_amount_today=Decimal("2000000"),
        years=10,
        inflation_rate_percent=Decimal("6"),
        expected_return_percent=Decimal("12"),
        current_savings=Decimal("200000"),
    )
    assert goal["inflation_adjusted_target"] > Decimal("2000000")
    assert goal["required_monthly_sip"] > Decimal("0")
