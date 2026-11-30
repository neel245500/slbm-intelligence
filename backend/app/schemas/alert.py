from typing import Optional
from datetime import datetime, date
from pydantic import BaseModel
from app.models.alert import AlertSeverity, AlertType, MovementDirection

class AlertResponse(BaseModel):
    id: str
    client_id: str
    client_name: Optional[str] = None
    client_code: Optional[str] = None
    symbol: str
    alert_type: AlertType
    severity: AlertSeverity
    client_holdings: float
    available_shares: float
    prev_close: float
    current_underlying_ltp: float
    movement_pct: float
    movement_direction: MovementDirection
    slbm_ltp: float
    best_bid: float
    best_offer: float
    spread_pct: float
    annualised_yield: float
    volume: float
    open_positions: float
    liquidity_score: float
    contract_series: str
    contract_expiry: Optional[date]
    is_read: bool
    notified_telegram: bool
    notified_email: bool
    created_at: datetime

    class Config:
        from_attributes = True

class AlertFilterRequest(BaseModel):
    client_id: Optional[str] = None
    symbol: Optional[str] = None
    severity: Optional[AlertSeverity] = None
    alert_type: Optional[AlertType] = None
    is_read: Optional[bool] = None

class NotificationPrefRequest(BaseModel):
    telegram_bot_token: Optional[str] = None
    telegram_chat_id: Optional[str] = None
    telegram_enabled: Optional[bool] = None
    email_enabled: Optional[bool] = None
    min_alert_level: Optional[AlertSeverity] = None

class NotificationPrefResponse(BaseModel):
    user_id: str
    telegram_chat_id: Optional[str]
    telegram_enabled: bool
    email_enabled: bool
    min_alert_level: AlertSeverity
    has_bot_token: bool

    class Config:
        from_attributes = True
