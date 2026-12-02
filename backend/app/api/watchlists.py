from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.db import get_db
from app.integrations.market_data import get_market_data_service
from app.models.entities import User, Watchlist, WatchlistItem
from app.schemas.research import WatchlistCreate, WatchlistItemAdd, WatchlistRead, WatchlistRename

router = APIRouter(prefix="/api/watchlists", tags=["watchlists"])


@router.get("")
def list_watchlists(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lists = db.query(Watchlist).filter(Watchlist.user_id == user.id).order_by(Watchlist.id.asc()).all()
    if not lists:
        default_wl = Watchlist(user_id=user.id, name="My Watchlist")
        db.add(default_wl)
        db.flush()
        for pos, sym in enumerate(["RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "AAPL"]):
            db.add(WatchlistItem(watchlist_id=default_wl.id, symbol=sym, exchange="NSE" if sym.endswith(".NS") else "NASDAQ", position=pos))
        db.commit()
        db.refresh(default_wl)
        lists = [default_wl]

    mds = get_market_data_service()
    output = []
    for wl in lists:
        enriched_items = []
        for item in wl.items:
            row = {
                "id": item.id,
                "symbol": item.symbol,
                "exchange": item.exchange,
                "position": item.position,
                "price": None,
                "change": None,
                "change_percent": None,
                "currency": "INR" if item.symbol.endswith((".NS", ".BO")) else "USD",
            }
            try:
                q = mds.get_quote(item.symbol)
                row["price"] = q.get("price")
                row["change"] = q.get("change")
                row["change_percent"] = q.get("change_percent")
                row["currency"] = q.get("currency", row["currency"])
            except Exception:
                pass
            enriched_items.append(row)
        output.append({"id": wl.id, "name": wl.name, "created_at": wl.created_at, "items": enriched_items})
    return output


@router.post("", response_model=WatchlistRead)
def create_watchlist(
    payload: WatchlistCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wl = Watchlist(user_id=user.id, name=payload.name.strip())
    db.add(wl)
    db.commit()
    db.refresh(wl)
    return wl


@router.patch("/{watchlist_id}", response_model=WatchlistRead)
def rename_watchlist(
    watchlist_id: int,
    payload: WatchlistRename,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if wl is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    wl.name = payload.name.strip()
    db.commit()
    db.refresh(wl)
    return wl


@router.delete("/{watchlist_id}")
def delete_watchlist(
    watchlist_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if wl is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    db.delete(wl)
    db.commit()
    return {"status": "deleted"}


@router.post("/{watchlist_id}/items")
def add_watchlist_item(
    watchlist_id: int,
    payload: WatchlistItemAdd,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if wl is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")

    mds = get_market_data_service()
    norm_sym = mds.normalize_symbol(payload.symbol, default_exchange=payload.exchange)
    existing = (
        db.query(WatchlistItem)
        .filter(WatchlistItem.watchlist_id == wl.id, WatchlistItem.symbol == norm_sym)
        .first()
    )
    if existing is not None:
        return existing

    item = WatchlistItem(
        watchlist_id=wl.id,
        symbol=norm_sym,
        exchange=payload.exchange.upper(),
        position=len(wl.items),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.delete("/{watchlist_id}/items/{symbol}")
def remove_watchlist_item(
    watchlist_id: int,
    symbol: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    wl = db.query(Watchlist).filter(Watchlist.id == watchlist_id, Watchlist.user_id == user.id).first()
    if wl is None:
        raise HTTPException(status_code=404, detail="Watchlist not found")
    item = (
        db.query(WatchlistItem)
        .filter(WatchlistItem.watchlist_id == wl.id, WatchlistItem.symbol == symbol.upper())
        .first()
    )
    if item is None:
        raise HTTPException(status_code=404, detail="Symbol not in watchlist")
    db.delete(item)
    db.commit()
    return {"status": "removed"}
