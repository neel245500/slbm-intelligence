import enum
from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Float, Boolean, DateTime, Enum, ForeignKey, Date, Index
from sqlalchemy.orm import relationship
from app.database import Base

class AlertSeverity(str, enum.Enum):
    LEVEL_1 = "LEVEL_1" # >= 0.50%
    LEVEL_2 = "LEVEL_2" # >= 1.00%
    LEVEL_3 = "LEVEL_3" # >= 2.00%
    INFO = "INFO"

class AlertType(str, enum.Enum):
    PRICE_MOVEMENT = "PRICE_MOVEMENT"
    SERIES_B = "SERIES_B"
    LIQUIDITY = "LIQUIDITY"
    EXPIRY = "EXPIRY"

class MovementDirection(str, enum.Enum):
    UP = "UP"
    DOWN = "DOWN"
    FLAT = "FLAT"

class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id = Column(String(64), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = Column(String(50), nullable=False, index=True)
    alert_type = Column(Enum(AlertType), default=AlertType.PRICE_MOVEMENT, nullable=False, index=True)
    severity = Column(Enum(AlertSeverity), default=AlertSeverity.LEVEL_1, nullable=False, index=True)
    
    # Holdings Context
    client_holdings = Column(Float, default=0.0, nullable=False)
    available_shares = Column(Float, default=0.0, nullable=False)
    
    # Price Movement Details
    prev_close = Column(Float, default=0.0, nullable=False)
    current_underlying_ltp = Column(Float, default=0.0, nullable=False)
    movement_pct = Column(Float, default=0.0, nullable=False) # e.g. +1.25%
    movement_direction = Column(Enum(MovementDirection), default=MovementDirection.UP, nullable=False)
    
    # SLBM Contract Snapshot at Alert Time
    slbm_ltp = Column(Float, default=0.0, nullable=False)
    best_bid = Column(Float, default=0.0, nullable=False)
    best_offer = Column(Float, default=0.0, nullable=False)
    spread_pct = Column(Float, default=0.0, nullable=False)
    annualised_yield = Column(Float, default=0.0, nullable=False)
    volume = Column(Float, default=0.0, nullable=False)
    open_positions = Column(Float, default=0.0, nullable=False)
    liquidity_score = Column(Float, default=0.0, nullable=False)
    contract_series = Column(String(10), default="B", nullable=False)
    contract_expiry = Column(Date, nullable=True)
    
    # State tracking
    is_read = Column(Boolean, default=False, nullable=False, index=True)
    notified_telegram = Column(Boolean, default=False, nullable=False)
    notified_email = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    __table_args__ = (
        Index('ix_alerts_client_unread', 'client_id', 'is_read'),
        Index('ix_alerts_created_desc', 'created_at'),
    )

    client = relationship("Client", back_populates="alerts")

class NotificationPreference(Base):
    __tablename__ = "notification_preferences"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(64), ForeignKey("profiles.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)
    telegram_bot_token = Column(String(255), nullable=True)
    telegram_chat_id = Column(String(100), nullable=True)
    telegram_enabled = Column(Boolean, default=False, nullable=False)
    email_enabled = Column(Boolean, default=True, nullable=False)
    min_alert_level = Column(Enum(AlertSeverity), default=AlertSeverity.LEVEL_1, nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("Profile", back_populates="notification_pref")
