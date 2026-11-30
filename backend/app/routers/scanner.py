from typing import List, Optional
from datetime import date
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc, func
from app.database import get_db
from app.models.client import Client
from app.models.portfolio import ClientHolding
from app.models.market import SlbmContract, SlbmMarketSnapshot, UnderlyingMarketSnapshot
from app.models.opportunity import Opportunity, LiquidityMetric, LiquidityCategory
from app.schemas.scanner import SeriesBContractItem, MatchedOpportunityResponse, OpportunityScannerFilter

router = APIRouter(prefix="/scanner", tags=["Scanner Modules"])

@router.get("/series-b", response_model=List[SeriesBContractItem])
async def get_series_b_scanner(
    contract_month: Optional[str] = Query(None),
    min_yield: Optional[float] = Query(None),
    max_spread_pct: Optional[float] = Query(None),
    min_liquidity: Optional[float] = Query(None),
    search: Optional[str] = Query(None),
    series: Optional[str] = Query("B"), # Default Series B, can pass "A" or "ALL"
    db: AsyncSession = Depends(get_db)
):
    subq = select(func.max(SlbmMarketSnapshot.id).label("max_id")).group_by(SlbmMarketSnapshot.contract_id).subquery()
    query = select(SlbmContract, SlbmMarketSnapshot).join(
        SlbmMarketSnapshot, SlbmContract.contract_id == SlbmMarketSnapshot.contract_id
    ).join(
        subq, SlbmMarketSnapshot.id == subq.c.max_id
    ).where(SlbmContract.is_active == True)

    if series and series.upper() != "ALL":
        query = query.where(SlbmContract.contract_series == series.upper())

    if contract_month:
        query = query.where(SlbmContract.contract_month == contract_month.upper())

    if search:
        s = f"%{search.strip()}%"
        query = query.where(SlbmContract.symbol.ilike(s))

    query = query.order_by(SlbmMarketSnapshot.annualised_yield.desc(), SlbmContract.expiry_date.asc())
    res = await db.execute(query)
    rows = res.all()

    items = []
    for contract, snap in rows:
        if min_yield is not None and snap.annualised_yield < min_yield:
            continue
        if max_spread_pct is not None and snap.spread_pct > max_spread_pct:
            continue

        # Get underlying LTP
        und_res = await db.execute(
            select(UnderlyingMarketSnapshot)
            .where(UnderlyingMarketSnapshot.symbol == contract.symbol)
            .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
        )
        und = und_res.scalars().first()
        und_ltp = und.current_ltp if und else 0.0
        und_chg = und.change_pct if und else 0.0

        # Get liquidity
        liq_res = await db.execute(
            select(LiquidityMetric)
            .where(LiquidityMetric.symbol == contract.symbol)
            .order_by(desc(LiquidityMetric.calculated_at)).limit(1)
        )
        liq = liq_res.scalars().first()
        liq_score = liq.score if liq else 65.0
        liq_cat = liq.category if liq else LiquidityCategory.MEDIUM

        if min_liquidity is not None and liq_score < min_liquidity:
            continue

        # Aggregate client portfolio available holdings for this security across all active clients
        holdings_res = await db.execute(
            select(
                func.sum(ClientHolding.available_quantity),
                func.count(ClientHolding.client_id)
            ).where(
                and_(ClientHolding.symbol == contract.symbol, ClientHolding.available_quantity > 0)
            )
        )
        tot_shares, client_cnt = holdings_res.first()

        items.append(
            SeriesBContractItem(
                contract_id=contract.contract_id,
                symbol=contract.symbol,
                contract_month=contract.contract_month,
                contract_series=contract.contract_series,
                expiry_date=contract.expiry_date,
                settlement_date=contract.settlement_date,
                lending_fee=snap.ltp,
                best_bid_price=snap.best_bid_price,
                best_bid_qty=snap.best_bid_qty,
                best_offer_price=snap.best_offer_price,
                best_offer_qty=snap.best_offer_qty,
                underlying_ltp=und_ltp,
                underlying_change_pct=und_chg,
                annualised_yield=snap.annualised_yield,
                volume=snap.volume,
                open_positions=snap.open_positions,
                liquidity_score=liq_score,
                liquidity_category=liq_cat,
                corporate_action_flag=contract.corporate_action_flag,
                total_eligible_client_shares=tot_shares or 0.0,
                matched_clients_count=client_cnt or 0
            )
        )
    return items

@router.post("/opportunities", response_model=List[MatchedOpportunityResponse])
async def scan_opportunities(
    filters: OpportunityScannerFilter,
    db: AsyncSession = Depends(get_db)
):
    query = select(Opportunity, Client, SlbmContract).join(
        Client, Opportunity.client_id == Client.id
    ).join(
        SlbmContract, Opportunity.contract_id == SlbmContract.contract_id
    ).where(Opportunity.status == "active")

    if filters.client_id:
        query = query.where(Opportunity.client_id == filters.client_id)

    if filters.series:
        query = query.where(SlbmContract.contract_series == filters.series.upper())

    if filters.contract_month:
        query = query.where(SlbmContract.contract_month == filters.contract_month.upper())

    if filters.min_yield is not None:
        query = query.where(Opportunity.annualised_yield >= filters.min_yield)

    if filters.min_liquidity_score is not None:
        query = query.where(Opportunity.liquidity_score >= filters.min_liquidity_score)

    if filters.liquidity_category:
        query = query.where(Opportunity.liquidity_category == filters.liquidity_category)

    if filters.search:
        s = f"%{filters.search.strip()}%"
        query = query.where(or_(Opportunity.symbol.ilike(s), Client.name.ilike(s), Client.client_code.ilike(s)))

    query = query.order_by(Opportunity.expected_gross_income.desc(), Opportunity.annualised_yield.desc())
    res = await db.execute(query)
    rows = res.all()

    results = []
    for opp, client, contract in rows:
        # Get holding total qty
        h_res = await db.execute(
            select(ClientHolding.quantity).where(
                and_(ClientHolding.client_id == client.id, ClientHolding.symbol == opp.symbol)
            )
        )
        total_holdings = h_res.scalar_one_or_none() or opp.client_available_qty

        # Get snapshot for best bids
        s_res = await db.execute(
            select(SlbmMarketSnapshot).where(
                SlbmMarketSnapshot.contract_id == opp.contract_id
            ).order_by(desc(SlbmMarketSnapshot.timestamp)).limit(1)
        )
        snap = s_res.scalars().first()

        results.append(
            MatchedOpportunityResponse(
                id=opp.id,
                client_id=client.id,
                client_code=client.client_code,
                client_name=client.name,
                symbol=opp.symbol,
                contract_id=opp.contract_id,
                contract_series=contract.contract_series,
                contract_month=contract.contract_month,
                expiry_date=contract.expiry_date,
                total_holdings=total_holdings,
                client_available_qty=opp.client_available_qty,
                suggested_lending_qty=opp.suggested_lending_qty,
                lending_fee=opp.lending_fee,
                best_bid_price=opp.best_bid_price,
                best_bid_qty=snap.best_bid_qty if snap else 0.0,
                best_offer_price=opp.best_offer_price,
                best_offer_qty=snap.best_offer_qty if snap else 0.0,
                underlying_ltp=opp.underlying_ltp,
                underlying_change_pct=opp.underlying_change_pct,
                annualised_yield=opp.annualised_yield,
                expected_gross_income=opp.expected_gross_income,
                estimated_net_income=opp.estimated_net_income,
                liquidity_score=opp.liquidity_score,
                liquidity_category=opp.liquidity_category,
                status=opp.status.value
            )
        )
    return results
