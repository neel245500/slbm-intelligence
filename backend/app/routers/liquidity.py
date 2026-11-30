import json
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.database import get_db
from app.models.opportunity import LiquidityMetric, LiquidityCategory
from app.models.market import SlbmMarketSnapshot, UnderlyingMarketSnapshot, Security
from app.schemas.liquidity import LiquidityResponse
from app.services.liquidity_analyzer import LiquidityAnalyzer

router = APIRouter(prefix="/liquidity", tags=["Liquidity Analyzer"])

@router.get("", response_model=List[LiquidityResponse])
async def list_liquidity(
    category: Optional[LiquidityCategory] = Query(None),
    min_score: Optional[float] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    # Fetch distinct latest metric per symbol
    sec_res = await db.execute(select(Security.symbol).where(Security.is_slbm_eligible == True))
    symbols = sec_res.scalars().all()

    items = []
    for sym in symbols:
        m_res = await db.execute(
            select(LiquidityMetric)
            .where(LiquidityMetric.symbol == sym)
            .order_by(desc(LiquidityMetric.calculated_at)).limit(1)
        )
        metric = m_res.scalars().first()
        if not metric:
            metric = await LiquidityAnalyzer.analyze_and_record_metric(sym, None, db)

        if category and metric.category != category:
            continue
        if min_score is not None and metric.score < min_score:
            continue

        # Get latest snapshots
        s_res = await db.execute(
            select(SlbmMarketSnapshot)
            .where(SlbmMarketSnapshot.symbol == sym)
            .order_by(desc(SlbmMarketSnapshot.timestamp)).limit(1)
        )
        snap = s_res.scalars().first()

        u_res = await db.execute(
            select(UnderlyingMarketSnapshot)
            .where(UnderlyingMarketSnapshot.symbol == sym)
            .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
        )
        und = u_res.scalars().first()

        breakdown = json.loads(metric.breakdown_json) if metric.breakdown_json else {}

        items.append(
            LiquidityResponse(
                symbol=sym,
                contract_id=metric.contract_id,
                liquidity_score=metric.score,
                category=metric.category,
                demand_strength=metric.demand_strength,
                supply_strength=metric.supply_strength,
                spread_quality=metric.spread_quality,
                factors=breakdown,
                underlying_ltp=und.current_ltp if und else 0.0,
                best_bid_price=snap.best_bid_price if snap else 0.0,
                best_bid_qty=snap.best_bid_qty if snap else 0.0,
                best_offer_price=snap.best_offer_price if snap else 0.0,
                best_offer_qty=snap.best_offer_qty if snap else 0.0,
                spread_pct=snap.spread_pct if snap else 0.0,
                volume=snap.volume if snap else 0.0,
                open_positions=snap.open_positions if snap else 0.0,
                calculated_at=metric.calculated_at
            )
        )

    items.sort(key=lambda x: x.liquidity_score, reverse=True)
    return items

@router.get("/{symbol}", response_model=LiquidityResponse)
async def get_symbol_liquidity(
    symbol: str,
    db: AsyncSession = Depends(get_db)
):
    symbol = symbol.strip().upper()
    m_res = await db.execute(
        select(LiquidityMetric)
        .where(LiquidityMetric.symbol == symbol)
        .order_by(desc(LiquidityMetric.calculated_at)).limit(1)
    )
    metric = m_res.scalars().first()
    if not metric:
        metric = await LiquidityAnalyzer.analyze_and_record_metric(symbol, None, db)

    s_res = await db.execute(
        select(SlbmMarketSnapshot)
        .where(SlbmMarketSnapshot.symbol == symbol)
        .order_by(desc(SlbmMarketSnapshot.timestamp)).limit(1)
    )
    snap = s_res.scalars().first()

    u_res = await db.execute(
        select(UnderlyingMarketSnapshot)
        .where(UnderlyingMarketSnapshot.symbol == symbol)
        .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
    )
    und = u_res.scalars().first()

    breakdown = json.loads(metric.breakdown_json) if metric.breakdown_json else {}

    return LiquidityResponse(
        symbol=symbol,
        contract_id=metric.contract_id,
        liquidity_score=metric.score,
        category=metric.category,
        demand_strength=metric.demand_strength,
        supply_strength=metric.supply_strength,
        spread_quality=metric.spread_quality,
        factors=breakdown,
        underlying_ltp=und.current_ltp if und else 0.0,
        best_bid_price=snap.best_bid_price if snap else 0.0,
        best_bid_qty=snap.best_bid_qty if snap else 0.0,
        best_offer_price=snap.best_offer_price if snap else 0.0,
        best_offer_qty=snap.best_offer_qty if snap else 0.0,
        spread_pct=snap.spread_pct if snap else 0.0,
        volume=snap.volume if snap else 0.0,
        open_positions=snap.open_positions if snap else 0.0,
        calculated_at=metric.calculated_at
    )
