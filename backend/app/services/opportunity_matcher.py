from datetime import datetime, timezone
import logging
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from app.models.client import Client, ClientStatus
from app.models.portfolio import ClientHolding
from app.models.market import Security, SlbmContract, SlbmMarketSnapshot, UnderlyingMarketSnapshot
from app.models.opportunity import Opportunity, OpportunityStatus, LiquidityMetric, LiquidityCategory
from app.services.lending_calculator import LendingCalculator

logger = logging.getLogger("slbm.opportunity_matcher")

class OpportunityMatcher:
    @classmethod
    async def match_all_client_opportunities(cls, db: AsyncSession) -> List[Opportunity]:
        """
        Executes cross-sectional portfolio-to-SLBM matching engine:
        Client Portfolio x SLBM Eligible Securities x Series B & A x Yield x Liquidity
        """
        # Fetch active clients
        clients_res = await db.execute(select(Client).where(Client.status == ClientStatus.ACTIVE))
        clients = clients_res.scalars().all()

        matched_list: List[Opportunity] = []

        for client in clients:
            # Fetch client's holdings with available quantity > 0
            holdings_stmt = select(ClientHolding).where(
                and_(ClientHolding.client_id == client.id, ClientHolding.available_quantity > 0)
            )
            holdings_res = await db.execute(holdings_stmt)
            holdings = holdings_res.scalars().all()

            for holding in holdings:
                symbol = holding.symbol
                
                # Check security eligibility
                sec_res = await db.execute(select(Security).where(Security.symbol == symbol))
                sec = sec_res.scalars().first()
                if not sec or not sec.is_slbm_eligible:
                    continue

                # Fetch active contracts for this symbol
                contracts_stmt = select(SlbmContract).where(
                    and_(SlbmContract.symbol == symbol, SlbmContract.is_active == True)
                ).order_by(
                    SlbmContract.contract_series.desc(), # 'B' series prioritized
                    SlbmContract.expiry_date.asc()
                )
                contracts_res = await db.execute(contracts_stmt)
                contracts = contracts_res.scalars().all()

                # Get underlying snapshot
                und_stmt = select(UnderlyingMarketSnapshot).where(
                    UnderlyingMarketSnapshot.symbol == symbol
                ).order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
                und_res = await db.execute(und_stmt)
                und_snap = und_res.scalars().first()

                underlying_price = und_snap.current_ltp if und_snap else 1000.0
                underlying_chg = und_snap.change_pct if und_snap else 0.0

                # Get liquidity metric
                liq_stmt = select(LiquidityMetric).where(
                    LiquidityMetric.symbol == symbol
                ).order_by(desc(LiquidityMetric.calculated_at)).limit(1)
                liq_res = await db.execute(liq_stmt)
                liq_metric = liq_res.scalars().first()

                liq_score = liq_metric.score if liq_metric else 65.0
                liq_cat = liq_metric.category if liq_metric else LiquidityCategory.MEDIUM

                for contract in contracts:
                    # Get latest SLBM market snapshot
                    snap_stmt = select(SlbmMarketSnapshot).where(
                        SlbmMarketSnapshot.contract_id == contract.contract_id
                    ).order_by(desc(SlbmMarketSnapshot.timestamp)).limit(1)
                    snap_res = await db.execute(snap_stmt)
                    slbm_snap = snap_res.scalars().first()

                    if not slbm_snap:
                        continue

                    best_bid_p = slbm_snap.best_bid_price
                    best_bid_q = slbm_snap.best_bid_qty
                    best_offer_p = slbm_snap.best_offer_price
                    lending_fee = slbm_snap.ltp or best_bid_p
                    ann_yield = slbm_snap.annualised_yield

                    # Strict Constraint: Never recommend lending more shares than available
                    # Cap by client available qty, best bid depth, and approved client limit
                    max_limit_shares = (client.approved_lending_limit / underlying_price) if underlying_price > 0 else holding.available_quantity
                    suggested_qty = min(holding.available_quantity, max_limit_shares)
                    if best_bid_q > 0:
                        suggested_qty = min(suggested_qty, best_bid_q)

                    suggested_qty = round(suggested_qty, 0)
                    if suggested_qty <= 0:
                        continue

                    # Calculate income
                    today = datetime.now(timezone.utc).date()
                    tenor = max(1, (contract.expiry_date - today).days)
                    income_calc = LendingCalculator.calculate(
                        quantity=suggested_qty,
                        lending_fee_per_share=lending_fee,
                        underlying_price=underlying_price,
                        tenor_days=tenor
                    )

                    # Insert or update Opportunity
                    opp_stmt = select(Opportunity).where(
                        and_(Opportunity.client_id == client.id, Opportunity.contract_id == contract.contract_id)
                    )
                    opp_res = await db.execute(opp_stmt)
                    opp = opp_res.scalars().first()

                    if not opp:
                        opp = Opportunity(
                            client_id=client.id,
                            symbol=symbol,
                            contract_id=contract.contract_id,
                            client_available_qty=holding.available_quantity,
                            suggested_lending_qty=suggested_qty,
                            lending_fee=lending_fee,
                            best_bid_price=best_bid_p,
                            best_offer_price=best_offer_p,
                            underlying_ltp=underlying_price,
                            underlying_change_pct=underlying_chg,
                            annualised_yield=ann_yield,
                            expected_gross_income=income_calc["gross_income"],
                            estimated_net_income=income_calc["estimated_net_income"],
                            liquidity_score=liq_score,
                            liquidity_category=liq_cat,
                            status=OpportunityStatus.ACTIVE
                        )
                        db.add(opp)
                    else:
                        opp.client_available_qty = holding.available_quantity
                        opp.suggested_lending_qty = suggested_qty
                        opp.lending_fee = lending_fee
                        opp.best_bid_price = best_bid_p
                        opp.best_offer_price = best_offer_p
                        opp.underlying_ltp = underlying_price
                        opp.underlying_change_pct = underlying_chg
                        opp.annualised_yield = ann_yield
                        opp.expected_gross_income = income_calc["gross_income"]
                        opp.estimated_net_income = income_calc["estimated_net_income"]
                        opp.liquidity_score = liq_score
                        opp.liquidity_category = liq_cat
                        opp.updated_at = datetime.now(timezone.utc)

                    matched_list.append(opp)

        await db.commit()
        logger.info(f"Matched {len(matched_list)} client lending opportunities.")
        return matched_list
