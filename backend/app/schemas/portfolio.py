from typing import Optional, List, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from app.models.portfolio import UploadStatus

class HoldingItem(BaseModel):
    client_id_or_code: str
    symbol: str
    isin: Optional[str] = None
    quantity: float
    available_quantity: float
    average_purchase_price: Optional[float] = 0.0

class CreateHoldingRequest(BaseModel):
    client_id: str
    symbol: str
    isin: Optional[str] = None
    quantity: float
    available_quantity: float
    average_purchase_price: Optional[float] = 0.0

class UpdateHoldingRequest(BaseModel):
    quantity: Optional[float] = None
    available_quantity: Optional[float] = None
    average_purchase_price: Optional[float] = None
    isin: Optional[str] = None

class HoldingResponse(BaseModel):
    id: str
    client_id: str
    client_code: Optional[str] = None
    client_name: Optional[str] = None
    symbol: str
    isin: Optional[str] = None
    quantity: float
    available_quantity: float
    lent_quantity: float
    average_purchase_price: float
    current_market_price: Optional[float] = 0.0
    underlying_change_pct: Optional[float] = 0.0
    market_value: Optional[float] = 0.0
    updated_at: datetime

    class Config:
        from_attributes = True

class PortfolioUploadPreviewRow(BaseModel):
    row_number: int
    client_code: str
    client_name: Optional[str] = None
    symbol: str
    isin: Optional[str] = None
    quantity: float
    available_quantity: float
    average_purchase_price: float
    validation_status: str # "VALID", "WARNING", "ERROR"
    validation_message: Optional[str] = None

class PortfolioUploadPreviewResponse(BaseModel):
    total_rows: int
    valid_rows: int
    invalid_rows: int
    detected_columns: List[str]
    column_mapping: Dict[str, str]
    preview_rows: List[PortfolioUploadPreviewRow]
    can_proceed: bool

class PortfolioUploadConfirmRequest(BaseModel):
    column_mapping: Dict[str, str]
    rows: List[Dict[str, Any]]

class HoldingDiffItem(BaseModel):
    symbol: str
    client_code: str
    prev_quantity: float
    new_quantity: float
    change_quantity: float
    prev_available_quantity: float
    new_available_quantity: float
    change_available_quantity: float

class PortfolioUploadResponse(BaseModel):
    id: str
    filename: str
    file_format: str
    status: UploadStatus
    total_rows: int
    valid_rows: int
    error_count: int
    summary: Optional[Dict[str, Any]] = None
    created_at: datetime
    diffs: Optional[List[HoldingDiffItem]] = []

    class Config:
        from_attributes = True
