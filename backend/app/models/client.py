import enum
from datetime import datetime, timezone
import uuid
from sqlalchemy import Column, String, Float, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship
from app.database import Base

class ClientStatus(str, enum.Enum):
    ACTIVE = "active"
    ARCHIVED = "archived"
    SUSPENDED = "suspended"

class PermissionLevel(str, enum.Enum):
    OWNER = "owner"
    READ_WRITE = "read_write"
    READ_ONLY = "read_only"

class Client(Base):
    __tablename__ = "clients"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    client_code = Column(String(50), unique=True, nullable=False, index=True) # e.g. "CLI-001"
    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    demat_account_no = Column(String(100), nullable=True)
    custodian_name = Column(String(100), nullable=True) # e.g. "HDFC Custody", "ICICI Bank", "Orbis"
    status = Column(Enum(ClientStatus), default=ClientStatus.ACTIVE, nullable=False, index=True)
    approved_lending_limit = Column(Float, default=100000000.0, nullable=False) # INR limit for lending
    haircut_preference_pct = Column(Float, default=10.0, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc), nullable=False)

    # Relationships
    permissions = relationship("ClientPermission", back_populates="client", cascade="all, delete-orphan")
    holdings = relationship("ClientHolding", back_populates="client", cascade="all, delete-orphan")
    opportunities = relationship("Opportunity", back_populates="client", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="client", cascade="all, delete-orphan")
    executed_transactions = relationship("ExecutedLendingTransaction", back_populates="client", cascade="all, delete-orphan")

class ClientPermission(Base):
    __tablename__ = "client_permissions"

    id = Column(String(64), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = Column(String(64), ForeignKey("profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(String(64), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    permission_level = Column(Enum(PermissionLevel), default=PermissionLevel.READ_WRITE, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("Profile", back_populates="permissions")
    client = relationship("Client", back_populates="permissions")
