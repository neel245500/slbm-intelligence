from datetime import datetime, date, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime, Date, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from app.database import Base

class Security(Base):
    __tablename__ = "securities"

    symbol = Column(String(50), primary_key=True) # e.g. "INFY", "RELIANCE", "TCS", "COFORGE"
    isin = Column(String(20), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=False)
    sector = Column(String(100), nullable=True)
    series = Column(String(10), default="EQ", nullable=False)
    is_slbm_eligible = Column(Boolean, default=True, nullable=False, index=True)
    lot_size = Column(Integer, default=1, nullable=False)
    tick_size = Column(Float, default=0.05, nullable=False)
    fno_eligible = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    contracts = relationship("SlbmContract", back_populates="security", cascade="all, delete-orphan")
    snapshots = relationship("SlbmMarketSnapshot", back_populates="security")
    underlying_snapshots = relationship("UnderlyingMarketSnapshot", back_populates="security")

class SlbmContract(Base):
    __tablename__ = "slbm_contracts"

    contract_id = Column(String(100), primary_key=True) # e.g. "COFORGE-26DEC-B"
    symbol = Column(String(50), ForeignKey("securities.symbol", ondelete="CASCADE"), nullable=False, index=True)
    contract_series = Column(String(10), default="B", nullable=False, index=True) # "A" or "B"
    contract_month = Column(String(20), nullable=False, index=True) # e.g. "DEC-2026", "JAN-2027"
    expiry_date = Column(Date, nullable=False, index=True)
    settlement_date = Column(Date, nullable=False)
    first_leg_settlement_date = Column(Date, nullable=True)
    reverse_leg_settlement_date = Column(Date, nullable=True)
    corporate_action_flag = Column(String(255), nullable=True) # Dividend, Split, Bonus warning
    is_active = Column(Boolean, default=True, nullable=False, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    security = relationship("Security", back_populates="contracts")
    snapshots = relationship("SlbmMarketSnapshot", back_populates="contract")
    opportunities = relationship("Opportunity", back_populates="contract")

class SlbmMarketSnapshot(Base):
    __tablename__ = "slbm_market_snapshots"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    contract_id = Column(String(100), ForeignKey("slbm_contracts.contract_id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = Column(String(50), ForeignKey("securities.symbol", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    
    # Official NSE SLBM fields
    best_bid_price = Column(Float, default=0.0, nullable=False)
    best_bid_qty = Column(Float, default=0.0, nullable=False)
    best_offer_price = Column(Float, default=0.0, nullable=False)
    best_offer_qty = Column(Float, default=0.0, nullable=False)
    ltp = Column(Float, default=0.0, nullable=False) # Lending fee per share
    spread = Column(Float, default=0.0, nullable=False)
    spread_pct = Column(Float, default=0.0, nullable=False)
    open_positions = Column(Float, default=0.0, nullable=False)
    volume = Column(Float, default=0.0, nullable=False)
    turnover = Column(Float, default=0.0, nullable=False)
    annualised_yield = Column(Float, default=0.0, nullable=False)
    
    is_simulated = Column(Boolean, default=False, nullable=False)
    data_source = Column(String(50), default="NSE_REPORT", nullable=False)

    contract = relationship("SlbmContract", back_populates="snapshots")
    security = relationship("Security", back_populates="snapshots")

    __table_args__ = (
        Index("ix_slbm_symbol_time", "symbol", "timestamp"),
    )

class UnderlyingMarketSnapshot(Base):
    __tablename__ = "underlying_market_snapshots"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    symbol = Column(String(50), ForeignKey("securities.symbol", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)
    prev_close = Column(Float, default=0.0, nullable=False)
    current_ltp = Column(Float, default=0.0, nullable=False)
    change_pct = Column(Float, default=0.0, nullable=False)
    volume = Column(Float, default=0.0, nullable=False)
    day_high = Column(Float, default=0.0, nullable=False)
    day_low = Column(Float, default=0.0, nullable=False)
    is_simulated = Column(Boolean, default=False, nullable=False)

    security = relationship("Security", back_populates="underlying_snapshots")

class SettlementCalendar(Base):
    __tablename__ = "settlement_calendar"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    settlement_date = Column(Date, nullable=False, index=True)
    contract_series = Column(String(10), default="B", nullable=False) # "A" or "B"
    contract_month = Column(String(20), nullable=False)
    cycle_type = Column(String(50), default="T+1_REGULAR", nullable=False) # First Leg or Reverse Leg
    holiday_flag = Column(Boolean, default=False, nullable=False)
    corporate_action_details = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
