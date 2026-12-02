from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, getcontext
from typing import Iterable, Sequence

getcontext().prec = 28

TWO_PLACES = Decimal("0.01")
FOUR_PLACES = Decimal("0.0001")
HUNDRED = Decimal("100")
TWELVE = Decimal("12")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(TWO_PLACES, rounding=ROUND_HALF_UP)


def _q4(val: Decimal) -> Decimal:
    return val.quantize(FOUR_PLACES, rounding=ROUND_HALF_UP)


def calculate_sip(
    monthly_investment: Decimal,
    annual_rate_percent: Decimal,
    years: int,
) -> dict[str, Decimal | list[dict[str, Decimal | int]]]:
    """Deterministic monthly SIP future value using Decimal arithmetic."""
    if monthly_investment <= 0:
        raise ValueError("monthly_investment must be positive")
    if annual_rate_percent < 0:
        raise ValueError("annual_rate_percent cannot be negative")
    if years <= 0:
        raise ValueError("years must be positive")

    months = years * 12
    monthly_rate = (annual_rate_percent / HUNDRED) / TWELVE

    total_invested = monthly_investment * Decimal(months)
    if monthly_rate == 0:
        future_value = total_invested
    else:
        one_plus_r = Decimal("1") + monthly_rate
        factor = ((one_plus_r ** months) - Decimal("1")) / monthly_rate
        future_value = monthly_investment * factor * one_plus_r

    yearly_breakdown: list[dict[str, Decimal | int]] = []
    balance = Decimal("0")
    invested_so_far = Decimal("0")
    for m in range(1, months + 1):
        balance = (balance + monthly_investment) * (Decimal("1") + monthly_rate)
        invested_so_far += monthly_investment
        if m % 12 == 0:
            yearly_breakdown.append(
                {
                    "year": m // 12,
                    "invested": _q2(invested_so_far),
                    "value": _q2(balance),
                    "gain": _q2(balance - invested_so_far),
                }
            )

    fv_rounded = _q2(future_value)
    invested_rounded = _q2(total_invested)
    return {
        "total_invested": invested_rounded,
        "estimated_returns": _q2(fv_rounded - invested_rounded),
        "future_value": fv_rounded,
        "yearly_breakdown": yearly_breakdown,
    }


def calculate_step_up_sip(
    monthly_investment: Decimal,
    annual_rate_percent: Decimal,
    annual_step_up_percent: Decimal,
    years: int,
) -> dict[str, Decimal | list[dict[str, Decimal | int]]]:
    """Deterministic Step-Up SIP where monthly installment increases each year."""
    if monthly_investment <= 0 or years <= 0:
        raise ValueError("monthly_investment and years must be positive")
    if annual_rate_percent < 0 or annual_step_up_percent < 0:
        raise ValueError("Rates cannot be negative")

    monthly_rate = (annual_rate_percent / HUNDRED) / TWELVE
    step_up_factor = Decimal("1") + (annual_step_up_percent / HUNDRED)

    balance = Decimal("0")
    total_invested = Decimal("0")
    current_monthly = monthly_investment
    yearly_breakdown: list[dict[str, Decimal | int]] = []

    for yr in range(1, years + 1):
        for _ in range(12):
            balance = (balance + current_monthly) * (Decimal("1") + monthly_rate)
            total_invested += current_monthly
        yearly_breakdown.append(
            {
                "year": yr,
                "monthly_installment": _q2(current_monthly),
                "invested": _q2(total_invested),
                "value": _q2(balance),
                "gain": _q2(balance - total_invested),
            }
        )
        current_monthly = current_monthly * step_up_factor

    fv_rounded = _q2(balance)
    invested_rounded = _q2(total_invested)
    return {
        "total_invested": invested_rounded,
        "estimated_returns": _q2(fv_rounded - invested_rounded),
        "future_value": fv_rounded,
        "yearly_breakdown": yearly_breakdown,
    }


def calculate_lumpsum(
    principal: Decimal,
    annual_rate_percent: Decimal,
    years: int,
) -> dict[str, Decimal]:
    """Deterministic compound interest lumpsum calculation."""
    if principal <= 0 or years <= 0:
        raise ValueError("principal and years must be positive")
    if annual_rate_percent < 0:
        raise ValueError("annual_rate_percent cannot be negative")

    rate = annual_rate_percent / HUNDRED
    fv = principal * ((Decimal("1") + rate) ** years)
    fv_r = _q2(fv)
    p_r = _q2(principal)
    return {
        "principal": p_r,
        "estimated_returns": _q2(fv_r - p_r),
        "future_value": fv_r,
    }


def calculate_swp(
    initial_corpus: Decimal,
    monthly_withdrawal: Decimal,
    annual_rate_percent: Decimal,
    years: int,
) -> dict[str, Decimal | int | bool | list[dict[str, Decimal | int]]]:
    """Deterministic Systematic Withdrawal Plan simulation."""
    if initial_corpus <= 0 or monthly_withdrawal <= 0 or years <= 0:
        raise ValueError("initial_corpus, monthly_withdrawal, and years must be positive")
    if annual_rate_percent < 0:
        raise ValueError("annual_rate_percent cannot be negative")

    monthly_rate = (annual_rate_percent / HUNDRED) / TWELVE
    balance = initial_corpus
    total_withdrawn = Decimal("0")
    months_lasted = 0
    depleted = False
    yearly_breakdown: list[dict[str, Decimal | int]] = []

    for m in range(1, years * 12 + 1):
        balance = balance * (Decimal("1") + monthly_rate)
        if balance <= monthly_withdrawal:
            total_withdrawn += balance
            balance = Decimal("0")
            months_lasted = m
            depleted = True
            yearly_breakdown.append(
                {
                    "year": (m + 11) // 12,
                    "remaining_corpus": Decimal("0.00"),
                    "total_withdrawn": _q2(total_withdrawn),
                }
            )
            break
        balance -= monthly_withdrawal
        total_withdrawn += monthly_withdrawal
        months_lasted = m
        if m % 12 == 0:
            yearly_breakdown.append(
                {
                    "year": m // 12,
                    "remaining_corpus": _q2(balance),
                    "total_withdrawn": _q2(total_withdrawn),
                }
            )

    return {
        "initial_corpus": _q2(initial_corpus),
        "total_withdrawn": _q2(total_withdrawn),
        "final_corpus": _q2(balance),
        "months_lasted": months_lasted,
        "depleted": depleted,
        "yearly_breakdown": yearly_breakdown,
    }


def calculate_cagr(
    beginning_value: Decimal,
    ending_value: Decimal,
    years: Decimal,
) -> dict[str, Decimal]:
    """Deterministic Compound Annual Growth Rate in percent."""
    if beginning_value <= 0 or ending_value <= 0 or years <= 0:
        raise ValueError("beginning_value, ending_value, and years must be positive")

    ratio = ending_value / beginning_value
    # Decimal.ln() / exp() for arbitrary fractional years with full Decimal precision
    exponent = Decimal("1") / years
    cagr = (ratio.ln() * exponent).exp() - Decimal("1")
    return {
        "cagr_decimal": _q4(cagr),
        "cagr_percent": _q2(cagr * HUNDRED),
    }


def calculate_xirr(
    cashflows: Sequence[tuple[date, Decimal]],
    max_iterations: int = 200,
    tolerance: Decimal = Decimal("1e-9"),
) -> dict[str, Decimal]:
    """
    Deterministic XIRR using pure Decimal Newton-Raphson with bisection fallback.
    Cashflows are (date, amount) where outflows are negative and inflows are positive.
    """
    if len(cashflows) < 2:
        raise ValueError("At least two cashflows are required for XIRR")

    sorted_flows = sorted(cashflows, key=lambda x: x[0])
    amounts = [amt for _, amt in sorted_flows]
    if not (any(a < 0 for a in amounts) and any(a > 0 for a in amounts)):
        raise ValueError("XIRR requires at least one negative and one positive cashflow")

    d0 = sorted_flows[0][0]
    days_frac = [Decimal((d - d0).days) / Decimal("365") for d, _ in sorted_flows]

    def npv(rate: Decimal) -> Decimal:
        base = Decimal("1") + rate
        if base <= 0:
            return Decimal("Infinity")
        total = Decimal("0")
        ln_base = base.ln()
        for amt, t in zip(amounts, days_frac):
            total += amt * ((-t * ln_base).exp())
        return total

    def d_npv(rate: Decimal) -> Decimal:
        base = Decimal("1") + rate
        total = Decimal("0")
        ln_base = base.ln()
        for amt, t in zip(amounts, days_frac):
            if t == 0:
                continue
            total -= t * amt * ((-t * ln_base).exp()) / base
        return total

    # Newton-Raphson attempt
    rate = Decimal("0.10")
    for _ in range(max_iterations):
        f_val = npv(rate)
        if abs(f_val) < tolerance:
            return {"xirr_decimal": _q4(rate), "xirr_percent": _q2(rate * HUNDRED)}
        df_val = d_npv(rate)
        if df_val == 0:
            break
        next_rate = rate - f_val / df_val
        if next_rate <= Decimal("-0.9999"):
            break
        if abs(next_rate - rate) < tolerance:
            return {"xirr_decimal": _q4(next_rate), "xirr_percent": _q2(next_rate * HUNDRED)}
        rate = next_rate

    # Bisection fallback on [-0.99, 10.0]
    low = Decimal("-0.99")
    high = Decimal("10.0")
    f_low = npv(low)
    for _ in range(max_iterations):
        mid = (low + high) / Decimal("2")
        f_mid = npv(mid)
        if abs(f_mid) < tolerance or (high - low) < tolerance:
            return {"xirr_decimal": _q4(mid), "xirr_percent": _q2(mid * HUNDRED)}
        if (f_low > 0 and f_mid > 0) or (f_low < 0 and f_mid < 0):
            low = mid
            f_low = f_mid
        else:
            high = mid

    raise ValueError("XIRR calculation did not converge")


def calculate_retirement_plan(
    current_age: int,
    retirement_age: int,
    monthly_expense_today: Decimal,
    inflation_rate_percent: Decimal,
    post_retirement_return_percent: Decimal,
    life_expectancy: int = 85,
    current_corpus: Decimal = Decimal("0"),
    expected_pre_retirement_return_percent: Decimal = Decimal("12.0"),
) -> dict[str, Decimal | int]:
    """Deterministic retirement corpus and required monthly SIP calculation."""
    if retirement_age <= current_age:
        raise ValueError("retirement_age must be greater than current_age")
    if life_expectancy <= retirement_age:
        raise ValueError("life_expectancy must be greater than retirement_age")

    years_to_retire = retirement_age - current_age
    retirement_years = life_expectancy - retirement_age

    inflation = inflation_rate_percent / HUNDRED
    post_return = post_retirement_return_percent / HUNDRED
    pre_return = expected_pre_retirement_return_percent / HUNDRED

    # Monthly expense at retirement adjusted for inflation
    monthly_expense_at_retire = monthly_expense_today * ((Decimal("1") + inflation) ** years_to_retire)
    annual_expense_at_retire = monthly_expense_at_retire * TWELVE

    # Real rate of return post retirement
    real_rate = ((Decimal("1") + post_return) / (Decimal("1") + inflation)) - Decimal("1")
    if abs(real_rate) < Decimal("1e-7"):
        required_corpus = annual_expense_at_retire * Decimal(retirement_years)
    else:
        # Present value of an inflation-adjusted annuity due
        pv_factor = (Decimal("1") - ((Decimal("1") + real_rate) ** (-retirement_years))) / real_rate
        required_corpus = annual_expense_at_retire * pv_factor * (Decimal("1") + real_rate)

    # Future value of existing corpus
    fv_current_corpus = current_corpus * ((Decimal("1") + pre_return) ** years_to_retire)
    corpus_gap = max(Decimal("0"), required_corpus - fv_current_corpus)

    # Required monthly SIP to bridge corpus_gap
    months = years_to_retire * 12
    monthly_pre_rate = pre_return / TWELVE
    if corpus_gap == 0:
        required_monthly_sip = Decimal("0")
    elif monthly_pre_rate == 0:
        required_monthly_sip = corpus_gap / Decimal(months)
    else:
        one_plus_r = Decimal("1") + monthly_pre_rate
        sip_factor = (((one_plus_r ** months) - Decimal("1")) / monthly_pre_rate) * one_plus_r
        required_monthly_sip = corpus_gap / sip_factor

    return {
        "years_to_retirement": years_to_retire,
        "retirement_duration_years": retirement_years,
        "monthly_expense_at_retirement": _q2(monthly_expense_at_retire),
        "required_corpus": _q2(required_corpus),
        "projected_existing_corpus": _q2(fv_current_corpus),
        "corpus_gap": _q2(corpus_gap),
        "required_monthly_sip": _q2(required_monthly_sip),
    }


def calculate_goal_plan(
    target_amount_today: Decimal,
    years: int,
    inflation_rate_percent: Decimal,
    expected_return_percent: Decimal,
    current_savings: Decimal = Decimal("0"),
) -> dict[str, Decimal]:
    """Deterministic inflation-adjusted goal planning calculator."""
    if target_amount_today <= 0 or years <= 0:
        raise ValueError("target_amount_today and years must be positive")

    inflation = inflation_rate_percent / HUNDRED
    annual_return = expected_return_percent / HUNDRED

    inflation_adjusted_target = target_amount_today * ((Decimal("1") + inflation) ** years)
    fv_savings = current_savings * ((Decimal("1") + annual_return) ** years)
    shortfall = max(Decimal("0"), inflation_adjusted_target - fv_savings)

    months = years * 12
    monthly_rate = annual_return / TWELVE
    if shortfall == 0:
        required_monthly_sip = Decimal("0")
    elif monthly_rate == 0:
        required_monthly_sip = shortfall / Decimal(months)
    else:
        one_plus_r = Decimal("1") + monthly_rate
        sip_factor = (((one_plus_r ** months) - Decimal("1")) / monthly_rate) * one_plus_r
        required_monthly_sip = shortfall / sip_factor

    return {
        "target_amount_today": _q2(target_amount_today),
        "inflation_adjusted_target": _q2(inflation_adjusted_target),
        "projected_current_savings": _q2(fv_savings),
        "shortfall": _q2(shortfall),
        "required_monthly_sip": _q2(required_monthly_sip),
    }
