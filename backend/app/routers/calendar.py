from typing import List, Dict, Any
from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func, desc
from app.database import get_db
from app.models.market import SlbmContract, SlbmMarketSnapshot, SettlementCalendar, Security
from app.models.portfolio import ClientHolding
from app.models.opportunity import LiquidityMetric

router = APIRouter(prefix="/calendar", tags=["Contract Calendar"])

@router.get("/two-month")
async def get_two_month_calendar(
    db: AsyncSession = Depends(get_db)
):
    # Fetch distinct active contract months
    months_res = await db.execute(
        select(SlbmContract.contract_month)
        .where(SlbmContract.is_active == True)
        .distinct()
        .order_by(SlbmContract.contract_month.asc())
    )
    contract_months = months_res.scalars().all()

    calendar_data = []

    for month_str in contract_months:
        # Contracts in this month
        c_res = await db.execute(
            select(SlbmContract, SlbmMarketSnapshot, Security).join(
                SlbmMarketSnapshot, SlbmContract.contract_id == SlbmMarketSnapshot.contract_id
            ).join(
                Security, SlbmContract.symbol == Security.symbol
            ).where(
                and_(SlbmContract.contract_month == month_str, SlbmContract.is_active == True)
            ).order_by(
                SlbmContract.contract_series.desc(),
                SlbmMarketSnapshot.annualised_yield.desc()
            )
        )
        contracts_rows = c_res.all()

        month_contracts = []
        tot_eligible_holdings = 0.0
        tot_potential_income = 0.0

        for contract, snap, sec in contracts_rows:
            # Client holdings for this symbol
            h_res = await db.execute(
                select(func.sum(ClientHolding.available_quantity)).where(
                    and_(ClientHolding.symbol == contract.symbol, ClientHolding.available_quantity > 0)
                )
            )
            avail_qty = h_res.scalar_one_or_none() or 0.0
            tot_eligible_holdings += avail_qty

            est_income = avail_qty * snap.ltp
            tot_potential_income += est_income

            # Liquidity
            liq_res = await db.execute(
                select(LiquidityMetric.score).where(
                    LiquidityMetric.symbol == contract.symbol
                ).order_by(desc(LiquidityMetric.calculated_at)).limit(1)
            )
            liq_score = liq_res.scalar_one_or_none() or 65.0

            month_contracts.append({
                "contract_id": contract.contract_id,
                "symbol": contract.symbol,
                "security_name": sec.name,
                "contract_series": contract.contract_series,
                "expiry_date": contract.expiry_date.strftime("%Y-%m-%d"),
                "settlement_date": contract.settlement_date.strftime("%Y-%m-%d"),
                "lending_fee": snap.ltp,
                "best_bid": snap.best_bid_price,
                "best_offer": snap.best_offer_price,
                "annualised_yield": snap.annualised_yield,
                "liquidity_score": liq_score,
                "corporate_action_flag": contract.corporate_action_flag,
                "client_available_shares": avail_qty,
                "potential_income": round(est_income, 2)
            })

        calendar_data.append({
            "contract_month": month_str,
            "total_contracts": len(month_contracts),
            "series_b_contracts_count": len([c for c in month_contracts if c["contract_series"] == "B"]),
            "series_a_contracts_count": len([c for c in month_contracts if c["contract_series"] == "A"]),
            "total_client_eligible_shares": tot_eligible_holdings,
            "estimated_monthly_income": round(tot_potential_income, 2),
            "contracts": month_contracts
        })

    return calendar_data
