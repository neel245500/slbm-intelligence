import enum
from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Integer, Float, DateTime, Enum, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from app.database import Base

class UploadStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class PortfolioUpload(Base):
    __tablename__ = "portfolio_uploads"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    uploaded_by = Column(String(64), ForeignKey("profiles.id", ondelete="SET NULL"), nullable=True, index=True)
    filename = Column(String(255), nullable=False)
    file_format = Column(String(10), nullable=False) # 'XLSX', 'XLS', 'CSV'
    status = Column(Enum(UploadStatus), default=UploadStatus.COMPLETED, nullable=False)
    total_rows = Column(Integer, default=0, nullable=False)
    valid_rows = Column(Integer, default=0, nullable=False)
    error_count = Column(Integer, default=0, nullable=False)
    summary_json = Column(Text, nullable=True) # Stores client counts, symbol counts, etc.
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False, index=True)

    uploader = relationship("Profile", back_populates="uploads")
    holdings = relationship("ClientHolding", back_populates="last_upload")
    history_records = relationship("HoldingHistory", back_populates="upload")

class ClientHolding(Base):
    __tablename__ = "client_holdings"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_id = Column(String(64), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = Column(String(50), nullable=False, index=True) # e.g. "INFY", "RELIANCE"
    isin = Column(String(20), nullable=True, index=True)   # e.g. "INE009A01021"
    
    # Crucial requirement: separate total holdings and available lending quantity
    quantity = Column(Float, default=0.0, nullable=False) # Total shares held
    available_quantity = Column(Float, default=0.0, nullable=False) # Free & unencumbered shares available for lending
    lent_quantity = Column(Float, default=0.0, nullable=False) # Currently lent in SLBM
    average_purchase_price = Column(Float, default=0.0, nullable=False)
    
    last_upload_id = Column(String(64), ForeignKey("portfolio_uploads.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    __table_args__ = (
        UniqueConstraint('client_id', 'symbol', name='uq_client_symbol_holding'),
    )

    client = relationship("Client", back_populates="holdings")
    last_upload = relationship("PortfolioUpload", back_populates="holdings")

class HoldingHistory(Base):
    __tablename__ = "holding_history"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    upload_id = Column(String(64), ForeignKey("portfolio_uploads.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(String(64), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    symbol = Column(String(50), nullable=False)
    isin = Column(String(20), nullable=True)
    prev_quantity = Column(Float, default=0.0, nullable=False)
    new_quantity = Column(Float, default=0.0, nullable=False)
    change_quantity = Column(Float, default=0.0, nullable=False)
    prev_available_quantity = Column(Float, default=0.0, nullable=False)
    new_available_quantity = Column(Float, default=0.0, nullable=False)
    recorded_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    upload = relationship("PortfolioUpload", back_populates="history_records")
