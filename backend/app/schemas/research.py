from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class WatchlistCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class WatchlistRename(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class WatchlistItemAdd(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)
    exchange: str = Field(default="NSE", max_length=32)


class WatchlistItemRead(BaseModel):
    id: int
    symbol: str
    exchange: str
    position: int
    added_at: datetime

    model_config = {"from_attributes": True}


class WatchlistRead(BaseModel):
    id: int
    name: str
    created_at: datetime
    items: list[WatchlistItemRead] = []

    model_config = {"from_attributes": True}


class PortfolioCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    base_currency: str = Field(default="INR", max_length=8)


class PortfolioRename(BaseModel):
    name: str = Field(min_length=1, max_length=120)


class TransactionCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)
    asset_type: str = Field(default="EQUITY")
    exchange: str = Field(default="NSE")
    currency: str = Field(default="INR")
    sector: str = Field(default="Diversified")
    side: str = Field(pattern="^(BUY|SELL)$")
    quantity: Decimal = Field(gt=Decimal("0"))
    price_per_unit: Decimal = Field(gt=Decimal("0"))
    fees: Decimal = Field(default=Decimal("0"), ge=Decimal("0"))
    transaction_date: date
    notes: Optional[str] = None


class TransactionRead(BaseModel):
    id: int
    portfolio_id: int
    symbol: str
    asset_type: str
    exchange: str
    currency: str
    sector: str
    side: str
    quantity: Decimal
    price_per_unit: Decimal
    fees: Decimal
    transaction_date: date
    notes: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class AlertCreate(BaseModel):
    symbol: str = Field(min_length=1, max_length=64)
    alert_type: str = Field(
        default="PRICE_ABOVE",
        pattern="^(PRICE_ABOVE|PRICE_BELOW|CHANGE_PCT_ABOVE|CHANGE_PCT_BELOW|PORTFOLIO_LOSS_PCT)$",
    )
    threshold: Decimal


class AlertUpdate(BaseModel):
    threshold: Optional[Decimal] = None
    is_active: Optional[bool] = None


class AlertRead(BaseModel):
    id: int
    symbol: str
    alert_type: str
    threshold: Decimal
    is_active: bool
    triggered_at: Optional[datetime] = None
    last_triggered_value: Optional[Decimal] = None
    created_at: datetime

    model_config = {"from_attributes": True}
