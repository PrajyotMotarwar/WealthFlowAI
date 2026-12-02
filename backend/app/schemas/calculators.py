from datetime import date
from decimal import Decimal
from typing import List

from pydantic import BaseModel, Field


class SIPRequest(BaseModel):
    monthly_investment: Decimal = Field(gt=Decimal("0"))
    annual_rate_percent: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    years: int = Field(ge=1, le=60)


class StepUpSIPRequest(BaseModel):
    monthly_investment: Decimal = Field(gt=Decimal("0"))
    annual_rate_percent: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    annual_step_up_percent: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    years: int = Field(ge=1, le=60)


class LumpsumRequest(BaseModel):
    principal: Decimal = Field(gt=Decimal("0"))
    annual_rate_percent: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    years: int = Field(ge=1, le=60)


class SWPRequest(BaseModel):
    initial_corpus: Decimal = Field(gt=Decimal("0"))
    monthly_withdrawal: Decimal = Field(gt=Decimal("0"))
    annual_rate_percent: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    years: int = Field(ge=1, le=60)


class CAGRRequest(BaseModel):
    beginning_value: Decimal = Field(gt=Decimal("0"))
    ending_value: Decimal = Field(gt=Decimal("0"))
    years: Decimal = Field(gt=Decimal("0"))


class CashFlowItem(BaseModel):
    flow_date: date
    amount: Decimal


class XIRRRequest(BaseModel):
    cashflows: List[CashFlowItem]


class RetirementRequest(BaseModel):
    current_age: int = Field(ge=18, le=80)
    retirement_age: int = Field(ge=25, le=90)
    monthly_expense_today: Decimal = Field(gt=Decimal("0"))
    inflation_rate_percent: Decimal = Field(default=Decimal("6.0"), ge=Decimal("0"), le=Decimal("30"))
    post_retirement_return_percent: Decimal = Field(
        default=Decimal("7.5"), ge=Decimal("0"), le=Decimal("30")
    )
    life_expectancy: int = Field(default=85, ge=50, le=110)
    current_corpus: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    expected_pre_retirement_return_percent: Decimal = Field(
        default=Decimal("12.0"), ge=Decimal("0"), le=Decimal("40")
    )


class GoalPlanRequest(BaseModel):
    target_amount_today: Decimal = Field(gt=Decimal("0"))
    years: int = Field(ge=1, le=50)
    inflation_rate_percent: Decimal = Field(default=Decimal("6.0"), ge=Decimal("0"), le=Decimal("30"))
    expected_return_percent: Decimal = Field(default=Decimal("12.0"), ge=Decimal("0"), le=Decimal("40"))
    current_savings: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
