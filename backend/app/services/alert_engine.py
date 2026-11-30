import asyncio
from datetime import datetime, timezone
import logging
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc
from app.models.client import Client
from app.models.portfolio import ClientHolding
from app.models.market import UnderlyingMarketSnapshot, SlbmMarketSnapshot, SlbmContract
from app.models.opportunity import LiquidityMetric
from app.models.alert import Alert, AlertSeverity, AlertType, MovementDirection
from app.services.notification_service import NotificationService

logger = logging.getLogger("slbm.alert_engine")

class AlertEngine:
    @staticmethod
    def calculate_change_pct(current_ltp: float, prev_close: float) -> float:
        if prev_close <= 0:
            return 0.0
        return round(((current_ltp - prev_close) / prev_close) * 100, 2)

    @staticmethod
    def determine_severity(abs_change_pct: float) -> Optional[AlertSeverity]:
        if abs_change_pct >= 2.00:
            return AlertSeverity.LEVEL_3
        elif abs_change_pct >= 1.00:
            return AlertSeverity.LEVEL_2
        elif abs_change_pct >= 0.50:
            return AlertSeverity.LEVEL_1
        return None

    @classmethod
    async def evaluate_holdings_for_alerts(cls, db: AsyncSession) -> List[Alert]:
        """
        Scans all client holdings against the latest underlying market price changes,
        evaluates against thresholds, handles deduplication & upgrade logic,
        and saves new/upgraded alerts.
        """
        # Fetch all holdings with client info
        holdings_stmt = select(ClientHolding, Client).join(Client, ClientHolding.client_id == Client.id)
        holdings_res = await db.execute(holdings_stmt)
        client_holdings = holdings_res.all()

        generated_alerts: List[Alert] = []

        for holding, client in client_holdings:
            symbol = holding.symbol
            
            # Get latest underlying snapshot
            und_stmt = select(UnderlyingMarketSnapshot).where(
                UnderlyingMarketSnapshot.symbol == symbol
            ).order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
            und_res = await db.execute(und_stmt)
            und_snap = und_res.scalars().first()

            if not und_snap or und_snap.prev_close <= 0:
                continue

            change_pct = cls.calculate_change_pct(und_snap.current_ltp, und_snap.prev_close)
            abs_change = abs(change_pct)
            severity = cls.determine_severity(abs_change)

            if not severity:
                # No threshold crossed (e.g. < 0.50%)
                continue

            direction = MovementDirection.UP if change_pct > 0 else (
                MovementDirection.DOWN if change_pct < 0 else MovementDirection.FLAT
            )

            # Check existing alerts for this client and symbol in the current trading session
            existing_stmt = select(Alert).where(
                and_(
                    Alert.client_id == client.id,
                    Alert.symbol == symbol,
                    Alert.alert_type == AlertType.PRICE_MOVEMENT
                )
            ).order_by(desc(Alert.created_at)).limit(1)
            existing_res = await db.execute(existing_stmt)
            latest_alert = existing_res.scalars().first()

            # Deduplication & Upgrade logic:
            severity_rank = {
                AlertSeverity.LEVEL_1: 1,
                AlertSeverity.LEVEL_2: 2,
                AlertSeverity.LEVEL_3: 3
            }

            if latest_alert:
                prev_rank = severity_rank.get(latest_alert.severity, 0)
                curr_rank = severity_rank.get(severity, 0)

                # If same severity and same direction, don't duplicate continuously
                if curr_rank <= prev_rank and latest_alert.movement_direction == direction:
                    continue

            # Fetch active SLBM contract (prefer Series B) & snapshot for rich alert context
            contract_stmt = select(SlbmContract, SlbmMarketSnapshot).join(
                SlbmMarketSnapshot, SlbmContract.contract_id == SlbmMarketSnapshot.contract_id
            ).where(
                and_(SlbmContract.symbol == symbol, SlbmContract.is_active == True)
            ).order_by(
                SlbmContract.contract_series.desc(), # 'B' comes before 'A' in reverse order
                desc(SlbmMarketSnapshot.timestamp)
            ).limit(1)
            contract_res = await db.execute(contract_stmt)
            contract_row = contract_res.first()

            slbm_ltp = 0.0
            best_bid = 0.0
            best_offer = 0.0
            spread_pct = 0.0
            ann_yield = 0.0
            volume = 0.0
            open_positions = 0.0
            contract_series = "B"
            contract_expiry = None

            if contract_row:
                c_obj, s_obj = contract_row
                slbm_ltp = s_obj.ltp
                best_bid = s_obj.best_bid_price
                best_offer = s_obj.best_offer_price
                spread_pct = s_obj.spread_pct
                ann_yield = s_obj.annualised_yield
                volume = s_obj.volume
                open_positions = s_obj.open_positions
                contract_series = c_obj.contract_series
                contract_expiry = c_obj.expiry_date

            # Fetch liquidity score
            liq_stmt = select(LiquidityMetric.score).where(
                LiquidityMetric.symbol == symbol
            ).order_by(desc(LiquidityMetric.calculated_at)).limit(1)
            liq_res = await db.execute(liq_stmt)
            liquidity_score = liq_res.scalar_one_or_none() or 65.0

            # Create full context alert
            new_alert = Alert(
                client_id=client.id,
                symbol=symbol,
                alert_type=AlertType.PRICE_MOVEMENT,
                severity=severity,
                client_holdings=holding.quantity,
                available_shares=holding.available_quantity,
                prev_close=und_snap.prev_close,
                current_underlying_ltp=und_snap.current_ltp,
                movement_pct=change_pct,
                movement_direction=direction,
                slbm_ltp=slbm_ltp,
                best_bid=best_bid,
                best_offer=best_offer,
                spread_pct=spread_pct,
                annualised_yield=ann_yield,
                volume=volume,
                open_positions=open_positions,
                liquidity_score=liquidity_score,
                contract_series=contract_series,
                contract_expiry=contract_expiry,
                is_read=False,
                notified_telegram=False,
                notified_email=False
            )
            db.add(new_alert)
            generated_alerts.append(new_alert)

        if generated_alerts:
            await db.commit()
            for al in generated_alerts:
                await db.refresh(al)
                # Dispatch notification (in-app, Telegram, email)
                asyncio.create_task(NotificationService.dispatch_alert(al, db))

        return generated_alerts
