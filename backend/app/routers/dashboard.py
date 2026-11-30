from typing import Dict, Any, List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, desc
from app.database import get_db
from app.models.client import Client, ClientStatus
from app.models.portfolio import ClientHolding
from app.models.market import Security, SlbmContract, SlbmMarketSnapshot, UnderlyingMarketSnapshot
from app.models.opportunity import Opportunity, LiquidityMetric, LiquidityCategory
from app.models.alert import Alert, AlertSeverity

router = APIRouter(prefix="/dashboard", tags=["Dashboard Analytics"])

@router.get("/overview")
async def get_dashboard_overview(
    db: AsyncSession = Depends(get_db)
) -> Dict[str, Any]:
    # 1. KPI Aggregates
    client_cnt_res = await db.execute(select(func.count(Client.id)).where(Client.status == ClientStatus.ACTIVE))
    total_clients = client_cnt_res.scalar_one()

    stocks_cnt_res = await db.execute(select(func.count(func.distinct(ClientHolding.symbol))))
    total_portfolio_stocks = stocks_cnt_res.scalar_one()

    shares_cnt_res = await db.execute(select(func.sum(ClientHolding.quantity)))
    total_shares_held = shares_cnt_res.scalar_one() or 0.0

    avail_shares_res = await db.execute(select(func.sum(ClientHolding.available_quantity)))
    total_available_shares = avail_shares_res.scalar_one() or 0.0

    slbm_eligible_res = await db.execute(select(func.count(Security.symbol)).where(Security.is_slbm_eligible == True))
    total_slbm_eligible = slbm_eligible_res.scalar_one()

    active_opp_res = await db.execute(select(func.count(Opportunity.id)).where(Opportunity.status == "active"))
    active_opportunities = active_opp_res.scalar_one()

    liq_subq = select(func.max(LiquidityMetric.id).label("max_id")).group_by(LiquidityMetric.symbol).subquery()
    high_liq_res = await db.execute(
        select(func.count(LiquidityMetric.id))
        .join(liq_subq, LiquidityMetric.id == liq_subq.c.max_id)
        .where(LiquidityMetric.category == LiquidityCategory.HIGH)
    )
    high_liquidity_stocks = high_liq_res.scalar_one()

    alerts_res = await db.execute(select(func.count(Alert.id)))
    alerts_generated = alerts_res.scalar_one()

    # 2. SLBM Opportunity Overview (0.5%, 1%, 2% counts, Series B opps)
    alerts_05_res = await db.execute(select(func.count(Alert.id)).where(Alert.severity == AlertSeverity.LEVEL_1))
    alerts_05 = alerts_05_res.scalar_one()

    alerts_10_res = await db.execute(select(func.count(Alert.id)).where(Alert.severity == AlertSeverity.LEVEL_2))
    alerts_10 = alerts_10_res.scalar_one()

    alerts_20_res = await db.execute(select(func.count(Alert.id)).where(Alert.severity == AlertSeverity.LEVEL_3))
    alerts_20 = alerts_20_res.scalar_one()

    series_b_opp_res = await db.execute(
        select(func.count(Opportunity.id)).join(
            SlbmContract, Opportunity.contract_id == SlbmContract.contract_id
        ).where(
            and_(Opportunity.status == "active", SlbmContract.contract_series == "B")
        )
    )
    series_b_opps = series_b_opp_res.scalar_one()

    # 3. Top Portfolio Stocks
    top_stocks_res = await db.execute(
        select(ClientHolding.symbol, func.sum(ClientHolding.quantity).label("total_qty"))
        .group_by(ClientHolding.symbol)
        .order_by(desc("total_qty"))
        .limit(6)
    )
    top_stocks = [{"symbol": row[0], "quantity": float(row[1])} for row in top_stocks_res.all()]

    # 4. Client-wise portfolio distribution
    client_dist_res = await db.execute(
        select(Client.name, Client.client_code, func.sum(ClientHolding.quantity).label("total_qty"))
        .join(ClientHolding, Client.id == ClientHolding.client_id)
        .group_by(Client.id, Client.name, Client.client_code)
        .order_by(desc("total_qty"))
        .limit(5)
    )
    client_distribution = [
        {"name": row[0], "client_code": row[1], "quantity": float(row[2])}
        for row in client_dist_res.all()
    ]

    # 5. Liquidity Category Distribution for charts
    liq_dist_res = await db.execute(
        select(Opportunity.liquidity_category, func.count(Opportunity.id))
        .where(Opportunity.status == "active")
        .group_by(Opportunity.liquidity_category)
    )
    liquidity_distribution = [
        {"category": row[0].value, "count": row[1]}
        for row in liq_dist_res.all()
    ]

    # 6. Recent Alerts (Top 6)
    recent_alerts_res = await db.execute(
        select(Alert, Client).join(Client, Alert.client_id == Client.id).order_by(desc(Alert.created_at)).limit(6)
    )
    recent_alerts = []
    for a, c in recent_alerts_res.all():
        recent_alerts.append({
            "id": a.id,
            "client_name": c.name,
            "client_code": c.client_code,
            "symbol": a.symbol,
            "severity": a.severity.value,
            "movement_pct": a.movement_pct,
            "movement_direction": a.movement_direction.value,
            "current_ltp": a.current_underlying_ltp,
            "slbm_ltp": a.slbm_ltp,
            "annualised_yield": a.annualised_yield,
            "created_at": a.created_at.isoformat()
        })

    # 7. Chart analytics trends (computed from real live NSE SLBM snapshots)
    subq = select(func.max(SlbmMarketSnapshot.id).label("max_id")).group_by(SlbmMarketSnapshot.contract_id).subquery()
    snap_res = await db.execute(
        select(
            SlbmContract.symbol,
            SlbmContract.contract_series,
            func.sum(SlbmMarketSnapshot.volume).label("vol"),
            func.avg(SlbmMarketSnapshot.annualised_yield).label("avg_yield")
        )
        .join(SlbmMarketSnapshot, SlbmContract.contract_id == SlbmMarketSnapshot.contract_id)
        .join(subq, SlbmMarketSnapshot.id == subq.c.max_id)
        .group_by(SlbmContract.symbol, SlbmContract.contract_series)
    )
    symbol_stats: Dict[str, Dict[str, float]] = {}
    for sym, series, vol, avg_y in snap_res.all():
        if sym not in symbol_stats:
            symbol_stats[sym] = {"day": sym, "series_b_volume": 0.0, "series_a_volume": 0.0, "average_yield": 0.0, "_cnt": 0}
        if series == "B":
            symbol_stats[sym]["series_b_volume"] += float(vol or 0.0)
        else:
            symbol_stats[sym]["series_a_volume"] += float(vol or 0.0)
        symbol_stats[sym]["average_yield"] += float(avg_y or 0.0)
        symbol_stats[sym]["_cnt"] += 1

    volume_trends = []
    for s_data in symbol_stats.values():
        cnt = max(1, s_data.pop("_cnt"))
        s_data["average_yield"] = round(s_data["average_yield"] / cnt, 2)
        volume_trends.append(s_data)
    volume_trends.sort(key=lambda x: x["series_b_volume"] + x["series_a_volume"], reverse=True)
    volume_trends = volume_trends[:8]

    return {
        "kpis": {
            "total_clients": total_clients,
            "total_portfolio_stocks": total_portfolio_stocks,
            "total_shares_held": total_shares_held,
            "total_available_shares": total_available_shares,
            "total_slbm_eligible_stocks": total_slbm_eligible,
            "active_opportunities": active_opportunities,
            "high_liquidity_stocks": high_liquidity_stocks,
            "alerts_generated": alerts_generated,
            "series_b_opportunities": series_b_opps,
            "alerts_05_pct": alerts_05,
            "alerts_10_pct": alerts_10,
            "alerts_20_pct": alerts_20
        },
        "top_stocks": top_stocks,
        "client_distribution": client_distribution,
        "liquidity_distribution": liquidity_distribution,
        "recent_alerts": recent_alerts,
        "volume_trends": volume_trends
    }
