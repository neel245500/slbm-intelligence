from typing import Optional
from datetime import datetime, date
from pydantic import BaseModel

class SecurityResponse(BaseModel):
    symbol: str
    isin: str
    name: str
    sector: Optional[str]
    series: str
    is_slbm_eligible: bool
    lot_size: int
    tick_size: float
    fno_eligible: bool

    class Config:
        from_attributes = True

class SlbmContractResponse(BaseModel):
    contract_id: str
    symbol: str
    contract_series: str
    contract_month: str
    expiry_date: date
    settlement_date: date
    first_leg_settlement_date: Optional[date]
    reverse_leg_settlement_date: Optional[date]
    corporate_action_flag: Optional[str]
    is_active: bool

    class Config:
        from_attributes = True

class SlbmMarketDataResponse(BaseModel):
    contract_id: str
    symbol: str
    contract_series: str
    contract_month: str
    expiry_date: date
    
    # Prices & Quantities
    best_bid_price: float
    best_bid_qty: float
    best_offer_price: float
    best_offer_qty: float
    ltp: float # Lending fee
    spread: float
    spread_pct: float
    open_positions: float
    volume: float
    turnover: float
    annualised_yield: float
    
    # Underlying info
    underlying_ltp: float
    underlying_prev_close: float
    underlying_change_pct: float
    
    # Freshness
    timestamp: datetime
    is_simulated: bool
    data_source: str

class SettlementCalendarResponse(BaseModel):
    id: str
    settlement_date: date
    contract_series: str
    contract_month: str
    cycle_type: str
    holiday_flag: bool
    corporate_action_details: Optional[str]
    notes: Optional[str]

    class Config:
        from_attributes = True
