from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class HoldingRead(BaseModel):
    id: int
    symbol: str
    asset_type: str
    exchange: str
    currency: str
    sector: str
    quantity: Decimal
    avg_cost_original: Decimal
    avg_cost_inr: Decimal
    updated_at: datetime

    model_config = {"from_attributes": True}


class OrderCreateProposal(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)
    asset_type: str = Field(default="EQUITY")
    side: str = Field(pattern="^(BUY|SELL)$")
    quantity: Decimal = Field(gt=Decimal("0"))
    exchange_identifier: str = Field(default="NSE")
    idempotency_key: Optional[str] = None
    notes: Optional[str] = None


class OrderRead(BaseModel):
    id: int
    portfolio_id: int
    idempotency_key: str
    symbol: str
    asset_type: str
    side: str
    quantity: Decimal
    unit_price_original: Decimal
    original_currency: str
    original_amount: Decimal
    exchange_rate_used: Decimal
    inr_equivalent: Decimal
    exchange_identifier: str
    status: str
    is_paper: bool
    notes: Optional[str] = None
    created_at: datetime
    executed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class PortfolioRead(BaseModel):
    id: int
    name: str
    base_currency: str
    virtual_cash_inr: Decimal
    holdings: list[HoldingRead] = []

    model_config = {"from_attributes": True}


class SIPPlanCreate(BaseModel):
    plan_type: str = Field(default="SIP", pattern="^(SIP|SWP)$")
    symbol: str = Field(min_length=1, max_length=64)
    asset_type: str = Field(default="MUTUAL_FUND")
    scheme_code: Optional[str] = None
    amount_inr: Decimal = Field(gt=Decimal("0"))
    step_up_percent: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0"), le=Decimal("100"))
    frequency: str = Field(default="MONTHLY", pattern="^(DAILY|WEEKLY|MONTHLY)$")
    day_of_month: int = Field(default=1, ge=1, le=28)
    next_run_date: Optional[date] = None


class SIPPlanRead(BaseModel):
    id: int
    portfolio_id: int
    plan_type: str
    symbol: str
    asset_type: str
    scheme_code: Optional[str] = None
    amount_inr: Decimal
    step_up_percent: Decimal
    frequency: str
    day_of_month: int
    next_run_date: date
    is_active: bool
    total_installments_executed: int
    created_at: datetime

    model_config = {"from_attributes": True}
