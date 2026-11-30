from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, or_, delete
from app.database import get_db
from app.models.user import Profile, UserRole
from app.models.client import Client
from app.models.portfolio import PortfolioUpload, ClientHolding, HoldingHistory
from app.models.market import UnderlyingMarketSnapshot, Security
from app.models.alert import Alert
from app.models.opportunity import Opportunity
from app.schemas.portfolio import (
    PortfolioUploadPreviewResponse, PortfolioUploadResponse, HoldingResponse, HoldingDiffItem,
    CreateHoldingRequest, UpdateHoldingRequest
)
from app.services.auth_service import AuthService
from app.services.excel_service import ExcelService
from app.services.opportunity_matcher import OpportunityMatcher
from app.services.alert_engine import AlertEngine

router = APIRouter(prefix="/portfolio", tags=["Portfolio Upload & Holdings"])

@router.get("/template")
async def download_template():
    buffer = ExcelService.generate_excel_template()
    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=SLBM_Portfolio_Import_Template.xlsx"}
    )

@router.post("/preview", response_model=PortfolioUploadPreviewResponse)
async def preview_upload(
    file: UploadFile = File(...),
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role == UserRole.READ_ONLY:
        raise HTTPException(status_code=403, detail="Read-only users cannot import files.")

    contents = await file.read()
    try:
        preview_data = await ExcelService.preview_upload(contents, file.filename, db)
        return PortfolioUploadPreviewResponse(**preview_data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post("/confirm", response_model=PortfolioUploadResponse)
async def confirm_upload(
    file: UploadFile = File(...),
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role == UserRole.READ_ONLY:
        raise HTTPException(status_code=403, detail="Read-only users cannot import files.")

    contents = await file.read()
    try:
        upload_record, diffs = await ExcelService.process_and_save_upload(
            file_content=contents,
            filename=file.filename,
            user_id=current_user.id,
            db=db
        )

        # Trigger opportunity matching and alerts after upload
        await OpportunityMatcher.match_all_client_opportunities(db)
        await AlertEngine.evaluate_holdings_for_alerts(db)

        return PortfolioUploadResponse(
            id=upload_record.id,
            filename=upload_record.filename,
            file_format=upload_record.file_format,
            status=upload_record.status,
            total_rows=upload_record.total_rows,
            valid_rows=upload_record.valid_rows,
            error_count=upload_record.error_count,
            created_at=upload_record.created_at,
            diffs=diffs
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Import failed: {str(e)}")

@router.get("/holdings", response_model=List[HoldingResponse])
async def list_holdings(
    client_id: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(ClientHolding, Client).join(Client, ClientHolding.client_id == Client.id)

    if client_id:
        query = query.where(ClientHolding.client_id == client_id)

    if symbol:
        query = query.where(ClientHolding.symbol == symbol.strip().upper())

    if search:
        s = f"%{search.strip()}%"
        query = query.where(or_(ClientHolding.symbol.ilike(s), Client.name.ilike(s), Client.client_code.ilike(s)))

    query = query.order_by(Client.client_code.asc(), ClientHolding.symbol.asc())
    res = await db.execute(query)
    rows = res.all()

    items = []
    for holding, client in rows:
        # Get market price & change
        und_res = await db.execute(
            select(UnderlyingMarketSnapshot)
            .where(UnderlyingMarketSnapshot.symbol == holding.symbol)
            .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
        )
        und = und_res.scalars().first()
        ltp = und.current_ltp if und else holding.average_purchase_price
        chg = und.change_pct if und else 0.0

        items.append(
            HoldingResponse(
                id=holding.id,
                client_id=holding.client_id,
                client_code=client.client_code,
                client_name=client.name,
                symbol=holding.symbol,
                isin=holding.isin,
                quantity=holding.quantity,
                available_quantity=holding.available_quantity,
                lent_quantity=holding.lent_quantity,
                average_purchase_price=holding.average_purchase_price,
                current_market_price=round(ltp, 2),
                underlying_change_pct=round(chg, 2),
                market_value=round(holding.quantity * ltp, 2),
                updated_at=holding.updated_at
            )
        )
    return items

@router.get("/uploads/history", response_model=List[PortfolioUploadResponse])
async def list_upload_history(
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(PortfolioUpload).order_by(desc(PortfolioUpload.created_at)).limit(50))
    uploads = res.scalars().all()
    return [
        PortfolioUploadResponse(
            id=u.id,
            filename=u.filename,
            file_format=u.file_format,
            status=u.status,
            total_rows=u.total_rows,
            valid_rows=u.valid_rows,
            error_count=u.error_count,
            created_at=u.created_at,
            diffs=[]
        )
        for u in uploads
    ]

@router.post("/holdings", response_model=HoldingResponse)
async def create_or_update_manual_holding(
    payload: CreateHoldingRequest,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role == UserRole.READ_ONLY:
        raise HTTPException(status_code=403, detail="Read-only users cannot modify holdings.")

    client_res = await db.execute(select(Client).where(Client.id == payload.client_id))
    client = client_res.scalars().first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    sym = payload.symbol.strip().upper()
    sec_res = await db.execute(select(Security).where(Security.symbol == sym))
    sec = sec_res.scalars().first()
    isin = payload.isin or (sec.isin if sec else f"INE{sym[:8]}01")

    h_stmt = select(ClientHolding).where(
        and_(ClientHolding.client_id == client.id, ClientHolding.symbol == sym)
    )
    h_res = await db.execute(h_stmt)
    holding = h_res.scalars().first()

    now = datetime.now(timezone.utc)
    if holding:
        holding.quantity = payload.quantity
        holding.available_quantity = payload.available_quantity
        holding.average_purchase_price = payload.average_purchase_price or 0.0
        holding.isin = isin
        holding.updated_at = now
    else:
        holding = ClientHolding(
            client_id=client.id,
            symbol=sym,
            isin=isin,
            quantity=payload.quantity,
            available_quantity=payload.available_quantity,
            average_purchase_price=payload.average_purchase_price or 0.0,
            lent_quantity=0.0,
            updated_at=now
        )
        db.add(holding)

    hist = HoldingHistory(
        client_id=client.id,
        symbol=sym,
        isin=isin,
        quantity=payload.quantity,
        available_quantity=payload.available_quantity,
        average_purchase_price=payload.average_purchase_price or 0.0,
        snapshot_date=now
    )
    db.add(hist)
    await db.commit()
    await db.refresh(holding)

    # Recalculate opportunities and alerts
    await OpportunityMatcher.match_all_client_opportunities(db)
    await AlertEngine.evaluate_holdings_for_alerts(db)

    und_res = await db.execute(
        select(UnderlyingMarketSnapshot)
        .where(UnderlyingMarketSnapshot.symbol == sym)
        .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
    )
    und = und_res.scalars().first()
    ltp = und.current_ltp if und else holding.average_purchase_price
    chg = und.change_pct if und else 0.0

    return HoldingResponse(
        id=holding.id,
        client_id=holding.client_id,
        client_code=client.client_code,
        client_name=client.name,
        symbol=holding.symbol,
        isin=holding.isin,
        quantity=holding.quantity,
        available_quantity=holding.available_quantity,
        lent_quantity=holding.lent_quantity,
        average_purchase_price=holding.average_purchase_price,
        current_market_price=round(ltp, 2),
        underlying_change_pct=round(chg, 2),
        market_value=round(holding.quantity * ltp, 2),
        updated_at=holding.updated_at
    )

@router.put("/holdings/{holding_id}", response_model=HoldingResponse)
async def update_manual_holding(
    holding_id: str,
    payload: UpdateHoldingRequest,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role == UserRole.READ_ONLY:
        raise HTTPException(status_code=403, detail="Read-only users cannot modify holdings.")

    h_res = await db.execute(select(ClientHolding).where(ClientHolding.id == holding_id))
    holding = h_res.scalars().first()
    if not holding:
        raise HTTPException(status_code=404, detail="Holding not found.")

    c_res = await db.execute(select(Client).where(Client.id == holding.client_id))
    client = c_res.scalars().first()

    now = datetime.now(timezone.utc)
    if payload.quantity is not None:
        holding.quantity = payload.quantity
    if payload.available_quantity is not None:
        holding.available_quantity = payload.available_quantity
    if payload.average_purchase_price is not None:
        holding.average_purchase_price = payload.average_purchase_price
    if payload.isin is not None:
        holding.isin = payload.isin
    holding.updated_at = now

    hist = HoldingHistory(
        client_id=holding.client_id,
        symbol=holding.symbol,
        isin=holding.isin,
        quantity=holding.quantity,
        available_quantity=holding.available_quantity,
        average_purchase_price=holding.average_purchase_price,
        snapshot_date=now
    )
    db.add(hist)
    await db.commit()
    await db.refresh(holding)

    # Recalculate opportunities and alerts
    await OpportunityMatcher.match_all_client_opportunities(db)
    await AlertEngine.evaluate_holdings_for_alerts(db)

    und_res = await db.execute(
        select(UnderlyingMarketSnapshot)
        .where(UnderlyingMarketSnapshot.symbol == holding.symbol)
        .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
    )
    und = und_res.scalars().first()
    ltp = und.current_ltp if und else holding.average_purchase_price
    chg = und.change_pct if und else 0.0

    return HoldingResponse(
        id=holding.id,
        client_id=holding.client_id,
        client_code=client.client_code if client else "",
        client_name=client.name if client else "",
        symbol=holding.symbol,
        isin=holding.isin,
        quantity=holding.quantity,
        available_quantity=holding.available_quantity,
        lent_quantity=holding.lent_quantity,
        average_purchase_price=holding.average_purchase_price,
        current_market_price=round(ltp, 2),
        underlying_change_pct=round(chg, 2),
        market_value=round(holding.quantity * ltp, 2),
        updated_at=holding.updated_at
    )

@router.delete("/holdings/{holding_id}")
async def delete_holding(
    holding_id: str,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role == UserRole.READ_ONLY:
        raise HTTPException(status_code=403, detail="Read-only users cannot delete holdings.")

    h_res = await db.execute(select(ClientHolding).where(ClientHolding.id == holding_id))
    holding = h_res.scalars().first()
    if not holding:
        raise HTTPException(status_code=404, detail="Holding not found.")

    await db.delete(holding)
    await db.commit()

    # Recalculate opportunities and alerts
    await OpportunityMatcher.match_all_client_opportunities(db)
    await AlertEngine.evaluate_holdings_for_alerts(db)
    return {"message": "Holding deleted successfully", "id": holding_id}

@router.post("/purge-demo-data")
async def purge_demo_data(
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Only Admins can purge data.")

    await db.execute(delete(Alert))
    await db.execute(delete(Opportunity))
    await db.execute(delete(ClientHolding))
    await db.execute(delete(HoldingHistory))
    await db.execute(delete(PortfolioUpload))
    await db.execute(delete(Client).where(Client.client_code.in_(["CLI-001", "CLI-002", "CLI-003", "CLI-004"])))
    await db.commit()
    return {"message": "Demo data purged successfully. Database is now in clean state."}

