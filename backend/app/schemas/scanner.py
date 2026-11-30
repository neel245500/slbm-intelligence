from typing import Optional, List
from datetime import date
from pydantic import BaseModel
from app.models.opportunity import LiquidityCategory

class OpportunityScannerFilter(BaseModel):
    client_id: Optional[str] = None
    series: Optional[str] = None # "A", "B", or None for all
    contract_month: Optional[str] = None
    min_yield: Optional[float] = None
    min_liquidity_score: Optional[float] = None
    liquidity_category: Optional[LiquidityCategory] = None
    min_underlying_movement_pct: Optional[float] = None
    search: Optional[str] = None

class MatchedOpportunityResponse(BaseModel):
    id: str
    client_id: str
    client_code: str
    client_name: str
    symbol: str
    contract_id: str
    contract_series: str
    contract_month: str
    expiry_date: date
    
    # Holdings & matching
    total_holdings: float
    client_available_qty: float
    suggested_lending_qty: float
    
    # Financials
    lending_fee: float
    best_bid_price: float
    best_bid_qty: float
    best_offer_price: float
    best_offer_qty: float
    underlying_ltp: float
    underlying_change_pct: float
    annualised_yield: float
    expected_gross_income: float
    estimated_net_income: float
    
    # Liquidity
    liquidity_score: float
    liquidity_category: LiquidityCategory
    
    status: str

class SeriesBContractItem(BaseModel):
    contract_id: str
    symbol: str
    contract_month: str
    contract_series: str = "B"
    expiry_date: date
    settlement_date: date
    lending_fee: float
    best_bid_price: float
    best_bid_qty: float
    best_offer_price: float
    best_offer_qty: float
    underlying_ltp: float
    underlying_change_pct: float
    annualised_yield: float
    volume: float
    open_positions: float
    liquidity_score: float
    liquidity_category: LiquidityCategory
    corporate_action_flag: Optional[str] = None
    total_eligible_client_shares: float = 0.0
    matched_clients_count: int = 0
