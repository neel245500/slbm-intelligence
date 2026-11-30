from typing import Optional
from pydantic import BaseModel

class LendingIncomeCalculateRequest(BaseModel):
    symbol: str
    quantity: float
    lending_fee: float # Lending fee per share in INR
    underlying_price: float # Current stock price
    tenor_days: int = 30 # Days to settlement
    custody_charges_bps: Optional[float] = 2.0
    transaction_fee_bps: Optional[float] = 5.0
    gst_pct: Optional[float] = 18.0
    haircut_pct: Optional[float] = 10.0

class LendingIncomeCalculateResponse(BaseModel):
    symbol: str
    quantity: float
    underlying_price: float
    total_market_value: float
    effective_collateral_value: float # after haircut
    lending_fee_per_share: float
    gross_income: float
    custody_charges: float
    transaction_fees: float
    gst_amount: float
    total_deductions: float
    estimated_net_income: float
    annualised_yield_pct: float
    tenor_days: int
    disclaimer: str = "Expected lending income is an estimate based on current market parameters and is not guaranteed. Final returns depend on order matching, tenure, borrower recall, and prevailing clearing corporation charges."
