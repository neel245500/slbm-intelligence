from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from app.models.opportunity import LiquidityCategory

class LiquidityFactorBreakdown(BaseModel):
    factor_name: str
    weight_pct: float
    raw_value: float
    unit: str
    score_contribution: float
    description: str

class LiquidityResponse(BaseModel):
    symbol: str
    contract_id: Optional[str] = None
    contract_series: Optional[str] = "B"
    liquidity_score: float # 0 - 100
    category: LiquidityCategory
    demand_strength: float # 0 - 100
    supply_strength: float # 0 - 100
    spread_quality: float  # 0 - 100
    factors: Dict[str, Any]
    underlying_ltp: float
    best_bid_price: float
    best_bid_qty: float
    best_offer_price: float
    best_offer_qty: float
    spread_pct: float
    volume: float
    open_positions: float
    calculated_at: datetime
