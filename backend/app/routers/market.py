from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, or_, func
from app.database import get_db
from app.models.market import Security, SlbmContract, SlbmMarketSnapshot, UnderlyingMarketSnapshot
from app.schemas.market import SlbmMarketDataResponse, SecurityResponse
from app.services.nse_service import NseService

router = APIRouter(prefix="/market", tags=["NSE SLBM Market Watch"])

@router.get("/freshness")
async def get_data_freshness():
    return NseService.get_freshness_status()

@router.get("/watch", response_model=List[SlbmMarketDataResponse])
async def get_market_watch(
    series: Optional[str] = Query(None), # "A" or "B"
    symbol: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    subq = select(func.max(SlbmMarketSnapshot.id).label("max_id")).group_by(SlbmMarketSnapshot.contract_id).subquery()
    query = select(SlbmContract, SlbmMarketSnapshot, Security).join(
        SlbmMarketSnapshot, SlbmContract.contract_id == SlbmMarketSnapshot.contract_id
    ).join(
        subq, SlbmMarketSnapshot.id == subq.c.max_id
    ).join(
        Security, SlbmContract.symbol == Security.symbol
    ).where(SlbmContract.is_active == True)

    if series:
        query = query.where(SlbmContract.contract_series == series.strip().upper())

    if symbol:
        query = query.where(SlbmContract.symbol == symbol.strip().upper())

    if search:
        s = f"%{search.strip()}%"
        query = query.where(or_(SlbmContract.symbol.ilike(s), Security.name.ilike(s)))

    query = query.order_by(SlbmContract.contract_series.desc(), SlbmContract.symbol.asc())
    res = await db.execute(query)
    rows = res.all()

    watch_list = []
    for contract, snap, sec in rows:
        # Get underlying price
        und_res = await db.execute(
            select(UnderlyingMarketSnapshot)
            .where(UnderlyingMarketSnapshot.symbol == contract.symbol)
            .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
        )
        und = und_res.scalars().first()

        und_ltp = und.current_ltp if und else 0.0
        und_prev = und.prev_close if und else 0.0
        und_chg = und.change_pct if und else 0.0

        watch_list.append(
            SlbmMarketDataResponse(
                contract_id=contract.contract_id,
                symbol=contract.symbol,
                contract_series=contract.contract_series,
                contract_month=contract.contract_month,
                expiry_date=contract.expiry_date,
                best_bid_price=snap.best_bid_price,
                best_bid_qty=snap.best_bid_qty,
                best_offer_price=snap.best_offer_price,
                best_offer_qty=snap.best_offer_qty,
                ltp=snap.ltp,
                spread=snap.spread,
                spread_pct=snap.spread_pct,
                open_positions=snap.open_positions,
                volume=snap.volume,
                turnover=snap.turnover,
                annualised_yield=snap.annualised_yield,
                underlying_ltp=und_ltp,
                underlying_prev_close=und_prev,
                underlying_change_pct=und_chg,
                timestamp=snap.timestamp,
                is_simulated=snap.is_simulated,
                data_source=snap.data_source
            )
        )
    return watch_list

@router.get("/securities", response_model=List[SecurityResponse])
async def list_securities(
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(Security).order_by(Security.symbol.asc()))
    return [SecurityResponse.model_validate(s) for s in res.scalars().all()]
