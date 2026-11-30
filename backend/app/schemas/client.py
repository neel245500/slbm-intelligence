from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel
from app.models.client import ClientStatus

class ClientCreate(BaseModel):
    client_code: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    demat_account_no: Optional[str] = None
    custodian_name: Optional[str] = "HDFC Custody"
    approved_lending_limit: Optional[float] = 100000000.0
    haircut_preference_pct: Optional[float] = 10.0

class ClientUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    demat_account_no: Optional[str] = None
    custodian_name: Optional[str] = None
    status: Optional[ClientStatus] = None
    approved_lending_limit: Optional[float] = None
    haircut_preference_pct: Optional[float] = None

class ClientHoldingSummary(BaseModel):
    symbol: str
    isin: Optional[str]
    quantity: float
    available_quantity: float
    lent_quantity: float
    average_purchase_price: float
    current_market_price: Optional[float] = 0.0
    total_value: Optional[float] = 0.0

class ClientResponse(BaseModel):
    id: str
    client_code: str
    name: str
    email: Optional[str]
    phone: Optional[str]
    demat_account_no: Optional[str]
    custodian_name: Optional[str]
    status: ClientStatus
    approved_lending_limit: float
    haircut_preference_pct: float
    created_at: datetime
    updated_at: datetime
    
    # Aggregated metrics
    total_stocks_count: Optional[int] = 0
    total_portfolio_value: Optional[float] = 0.0
    total_available_value: Optional[float] = 0.0
    active_opportunities_count: Optional[int] = 0

    class Config:
        from_attributes = True

class ClientDetailResponse(ClientResponse):
    holdings: List[ClientHoldingSummary] = []
