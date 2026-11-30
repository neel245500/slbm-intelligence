import enum
from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Float, DateTime, Enum, ForeignKey, Text, UniqueConstraint, Index
from sqlalchemy.orm import relationship
from app.database import Base

class OpportunityStatus(str, enum.Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    EXECUTED = "executed"
    DISMISSED = "dismissed"

class LiquidityCategory(str, enum.Enum):
    HIGH = "HIGH"       # 80 - 100
    MEDIUM = "MEDIUM"   # 50 - 79
    LOW = "LOW"         # 0 - 49

class Opportunity(Base):
    __tablename__ = "opportunities"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id = Column(String(64), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = Column(String(50), ForeignKey("securities.symbol", ondelete="CASCADE"), nullable=False, index=True)
    contract_id = Column(String(100), ForeignKey("slbm_contracts.contract_id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Quantities
    client_available_qty = Column(Float, default=0.0, nullable=False)
    suggested_lending_qty = Column(Float, default=0.0, nullable=False) # Capped by available, market capacity, client limit
    
    # Financial metrics
    lending_fee = Column(Float, default=0.0, nullable=False) # per share
    best_bid_price = Column(Float, default=0.0, nullable=False)
    best_offer_price = Column(Float, default=0.0, nullable=False)
    underlying_ltp = Column(Float, default=0.0, nullable=False)
    underlying_change_pct = Column(Float, default=0.0, nullable=False)
    annualised_yield = Column(Float, default=0.0, nullable=False)
    
    # Income estimates
    expected_gross_income = Column(Float, default=0.0, nullable=False)
    estimated_net_income = Column(Float, default=0.0, nullable=False)
    
    # Liquidity score & category
    liquidity_score = Column(Float, default=0.0, nullable=False)
    liquidity_category = Column(Enum(LiquidityCategory), default=LiquidityCategory.MEDIUM, nullable=False)
    
    status = Column(Enum(OpportunityStatus), default=OpportunityStatus.ACTIVE, nullable=False, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        UniqueConstraint('client_id', 'contract_id', name='uq_client_contract_opp'),
        Index('ix_opp_client_status', 'client_id', 'status'),
    )

    client = relationship("Client", back_populates="opportunities")
    contract = relationship("SlbmContract", back_populates="opportunities")

class LiquidityMetric(Base):
    __tablename__ = "liquidity_metrics"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    symbol = Column(String(50), nullable=False, index=True)
    contract_id = Column(String(100), nullable=True, index=True)
    score = Column(Float, default=0.0, nullable=False) # 0 - 100
    category = Column(Enum(LiquidityCategory), default=LiquidityCategory.MEDIUM, nullable=False)
    demand_strength = Column(Float, default=0.0, nullable=False) # 0 - 100
    supply_strength = Column(Float, default=0.0, nullable=False) # 0 - 100
    spread_quality = Column(Float, default=0.0, nullable=False)  # 0 - 100
    breakdown_json = Column(Text, nullable=True) # Full explainable weights breakdown
    calculated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

class ExecutedLendingTransaction(Base):
    __tablename__ = "executed_lending_transactions"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id = Column(String(64), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = Column(String(50), nullable=False, index=True)
    contract_id = Column(String(100), nullable=False)
    lent_quantity = Column(Float, default=0.0, nullable=False)
    lending_fee = Column(Float, default=0.0, nullable=False)
    transaction_date = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    recall_date = Column(DateTime, nullable=True)
    gross_income = Column(Float, default=0.0, nullable=False)
    net_income = Column(Float, default=0.0, nullable=False)
    status = Column(String(50), default="ACTIVE", nullable=False) # "ACTIVE", "RECALLED", "SETTLED"
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    client = relationship("Client", back_populates="executed_transactions")
