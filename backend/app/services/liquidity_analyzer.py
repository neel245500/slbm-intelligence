import json
from datetime import datetime, timezone
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
from app.models.market import SlbmMarketSnapshot, UnderlyingMarketSnapshot
from app.models.opportunity import LiquidityMetric, LiquidityCategory

class LiquidityAnalyzer:
    WEIGHTS = {
        "bid_depth": 0.20,       # Best bid quantity depth
        "offer_depth": 0.15,     # Best offer quantity depth
        "spread_tightness": 0.20, # Tightness of bid-offer spread %
        "slbm_volume": 0.15,     # Active lending market volume
        "open_interest": 0.10,   # Open positions / commitment
        "turnover": 0.10,        # Daily turnover value
        "underlying_volume": 0.10 # Cash market underlying liquidity buffer
    }

    @classmethod
    def calculate_score(
        cls,
        bid_qty: float,
        offer_qty: float,
        spread_pct: float,
        slbm_vol: float,
        open_pos: float,
        turnover: float,
        underlying_vol: float
    ) -> Dict[str, Any]:
        """
        Computes an explainable 0 to 100 score across all institutional factors.
        """
        # 1. Bid Depth Score (scale up to 100,000 shares)
        bid_score = min(100.0, (bid_qty / 50000.0) * 100.0) if bid_qty > 0 else 0.0

        # 2. Offer Depth Score (scale up to 100,000 shares)
        offer_score = min(100.0, (offer_qty / 50000.0) * 100.0) if offer_qty > 0 else 0.0

        # 3. Spread Tightness Score (0% spread = 100, >= 20% spread = 0)
        if spread_pct <= 0:
            spread_score = 100.0
        elif spread_pct >= 20.0:
            spread_score = 10.0
        else:
            spread_score = max(0.0, (1.0 - (spread_pct / 20.0)) * 100.0)

        # 4. SLBM Volume Score (scale up to 100,000 shares)
        vol_score = min(100.0, (slbm_vol / 50000.0) * 100.0) if slbm_vol > 0 else 10.0

        # 5. Open Positions Score (scale up to 200,000 shares)
        oi_score = min(100.0, (open_pos / 100000.0) * 100.0) if open_pos > 0 else 10.0

        # 6. Turnover Score (scale up to ₹5,000,000)
        turnover_score = min(100.0, (turnover / 2500000.0) * 100.0) if turnover > 0 else 10.0

        # 7. Underlying Volume Score (scale up to 1,000,000 shares)
        und_score = min(100.0, (underlying_vol / 500000.0) * 100.0) if underlying_vol > 0 else 20.0

        total_score = (
            bid_score * cls.WEIGHTS["bid_depth"] +
            offer_score * cls.WEIGHTS["offer_depth"] +
            spread_score * cls.WEIGHTS["spread_tightness"] +
            vol_score * cls.WEIGHTS["slbm_volume"] +
            oi_score * cls.WEIGHTS["open_interest"] +
            turnover_score * cls.WEIGHTS["turnover"] +
            und_score * cls.WEIGHTS["underlying_volume"]
        )
        total_score = round(max(0.0, min(100.0, total_score)), 1)

        # Classification
        if total_score >= 80.0:
            category = LiquidityCategory.HIGH
        elif total_score >= 50.0:
            category = LiquidityCategory.MEDIUM
        else:
            category = LiquidityCategory.LOW

        demand_strength = round(bid_score, 1)
        supply_strength = round(offer_score, 1)
        spread_quality = round(spread_score, 1)

        breakdown = {
            "bid_depth": {"weight": cls.WEIGHTS["bid_depth"], "score": round(bid_score, 1), "value": bid_qty},
            "offer_depth": {"weight": cls.WEIGHTS["offer_depth"], "score": round(offer_score, 1), "value": offer_qty},
            "spread_tightness": {"weight": cls.WEIGHTS["spread_tightness"], "score": round(spread_score, 1), "value": spread_pct},
            "slbm_volume": {"weight": cls.WEIGHTS["slbm_volume"], "score": round(vol_score, 1), "value": slbm_vol},
            "open_interest": {"weight": cls.WEIGHTS["open_interest"], "score": round(oi_score, 1), "value": open_pos},
            "turnover": {"weight": cls.WEIGHTS["turnover"], "score": round(turnover_score, 1), "value": turnover},
            "underlying_volume": {"weight": cls.WEIGHTS["underlying_volume"], "score": round(und_score, 1), "value": underlying_vol}
        }

        return {
            "score": total_score,
            "category": category,
            "demand_strength": demand_strength,
            "supply_strength": supply_strength,
            "spread_quality": spread_quality,
            "breakdown": breakdown
        }

    @classmethod
    async def analyze_and_record_metric(
        cls,
        symbol: str,
        contract_id: Optional[str],
        db: AsyncSession
    ) -> LiquidityMetric:
        # Fetch latest snapshots
        slbm_stmt = select(SlbmMarketSnapshot).where(
            SlbmMarketSnapshot.symbol == symbol
        ).order_by(desc(SlbmMarketSnapshot.timestamp)).limit(1)
        slbm_res = await db.execute(slbm_stmt)
        slbm_snap = slbm_res.scalars().first()

        und_stmt = select(UnderlyingMarketSnapshot).where(
            UnderlyingMarketSnapshot.symbol == symbol
        ).order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
        und_res = await db.execute(und_stmt)
        und_snap = und_res.scalars().first()

        bid_qty = slbm_snap.best_bid_qty if slbm_snap else 0.0
        offer_qty = slbm_snap.best_offer_qty if slbm_snap else 0.0
        spread_pct = slbm_snap.spread_pct if slbm_snap else 10.0
        slbm_vol = slbm_snap.volume if slbm_snap else 0.0
        open_pos = slbm_snap.open_positions if slbm_snap else 0.0
        turnover = slbm_snap.turnover if slbm_snap else 0.0
        und_vol = und_snap.volume if und_snap else 0.0

        res = cls.calculate_score(bid_qty, offer_qty, spread_pct, slbm_vol, open_pos, turnover, und_vol)

        metric = LiquidityMetric(
            symbol=symbol,
            contract_id=contract_id or (slbm_snap.contract_id if slbm_snap else None),
            score=res["score"],
            category=res["category"],
            demand_strength=res["demand_strength"],
            supply_strength=res["supply_strength"],
            spread_quality=res["spread_quality"],
            breakdown_json=json.dumps(res["breakdown"]),
            calculated_at=datetime.now(timezone.utc)
        )
        db.add(metric)
        await db.commit()
        await db.refresh(metric)
        return metric

    @classmethod
    async def recalculate_all_liquidity_metrics(cls, db: AsyncSession) -> list[LiquidityMetric]:
        from app.models.market import Security
        sec_res = await db.execute(select(Security.symbol))
        symbols = [r[0] for r in sec_res.all()]
        metrics = []
        for sym in symbols:
            m = await cls.analyze_and_record_metric(sym, None, db)
            metrics.append(m)
        return metrics

