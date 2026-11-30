import io
from typing import List, Optional
from datetime import datetime, timezone
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, or_, desc, update
from app.database import get_db
from app.models.user import Profile
from app.models.client import Client
from app.models.alert import Alert, AlertSeverity, AlertType, NotificationPreference
from app.schemas.alert import AlertResponse, NotificationPrefRequest, NotificationPrefResponse
from app.services.auth_service import AuthService

router = APIRouter(prefix="/alerts", tags=["Alert Center"])

@router.get("", response_model=List[AlertResponse])
async def list_alerts(
    client_id: Optional[str] = Query(None),
    symbol: Optional[str] = Query(None),
    severity: Optional[AlertSeverity] = Query(None),
    alert_type: Optional[AlertType] = Query(None),
    is_read: Optional[bool] = Query(None),
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db)
):
    query = select(Alert, Client).join(Client, Alert.client_id == Client.id)

    if client_id:
        query = query.where(Alert.client_id == client_id)
    if symbol:
        query = query.where(Alert.symbol == symbol.strip().upper())
    if severity:
        query = query.where(Alert.severity == severity)
    if alert_type:
        query = query.where(Alert.alert_type == alert_type)
    if is_read is not None:
        query = query.where(Alert.is_read == is_read)

    query = query.order_by(desc(Alert.created_at)).limit(limit)
    res = await db.execute(query)
    rows = res.all()

    alerts_list = []
    for a, c in rows:
        resp = AlertResponse(
            id=a.id,
            client_id=a.client_id,
            client_name=c.name,
            client_code=c.client_code,
            symbol=a.symbol,
            alert_type=a.alert_type,
            severity=a.severity,
            client_holdings=a.client_holdings,
            available_shares=a.available_shares,
            prev_close=a.prev_close,
            current_underlying_ltp=a.current_underlying_ltp,
            movement_pct=a.movement_pct,
            movement_direction=a.movement_direction,
            slbm_ltp=a.slbm_ltp,
            best_bid=a.best_bid,
            best_offer=a.best_offer,
            spread_pct=a.spread_pct,
            annualised_yield=a.annualised_yield,
            volume=a.volume,
            open_positions=a.open_positions,
            liquidity_score=a.liquidity_score,
            contract_series=a.contract_series,
            contract_expiry=a.contract_expiry,
            is_read=a.is_read,
            notified_telegram=a.notified_telegram,
            notified_email=a.notified_email,
            created_at=a.created_at
        )
        alerts_list.append(resp)
    return alerts_list

@router.post("/{alert_id}/read")
async def mark_alert_read(
    alert_id: str,
    db: AsyncSession = Depends(get_db)
):
    alert = await db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    alert.is_read = True
    await db.commit()
    return {"message": "Alert marked as read."}

@router.post("/read-all")
async def mark_all_read(
    client_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    stmt = update(Alert).values(is_read=True)
    if client_id:
        stmt = stmt.where(Alert.client_id == client_id)
    await db.execute(stmt)
    await db.commit()
    return {"message": "All alerts marked as read."}

@router.get("/export")
async def export_alerts_excel(
    client_id: Optional[str] = Query(None),
    db: AsyncSession = Depends(get_db)
):
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "SLBM Alerts History"

    headers = [
        "Time (UTC)", "Severity", "Client Code", "Client Name", "Symbol", "Movement (%)",
        "Direction", "Current LTP (₹)", "Prev Close (₹)", "SLBM LTP (₹)", "Yield (%)",
        "Available Shares", "Liquidity Score", "Contract Series", "Contract Expiry"
    ]
    ws.append(headers)

    header_fill = PatternFill(start_color="0B0F19", end_color="0B0F19", fill_type="solid")
    header_font = Font(name="Segoe UI", size=10, bold=True, color="FFFFFF")

    for col_num in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=col_num)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center")

    query = select(Alert, Client).join(Client, Alert.client_id == Client.id)
    if client_id:
        query = query.where(Alert.client_id == client_id)
    query = query.order_by(desc(Alert.created_at)).limit(1000)

    res = await db.execute(query)
    for a, c in res.all():
        ws.append([
            a.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            a.severity.value,
            c.client_code,
            c.name,
            a.symbol,
            a.movement_pct,
            a.movement_direction.value,
            a.current_underlying_ltp,
            a.prev_close,
            a.slbm_ltp,
            a.annualised_yield,
            a.available_shares,
            a.liquidity_score,
            a.contract_series,
            a.contract_expiry.strftime("%Y-%m-%d") if a.contract_expiry else ""
        ])

    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    buffer = io.BytesIO()
    wb.save(buffer)
    buffer.seek(0)

    return StreamingResponse(
        buffer,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": "attachment; filename=SLBM_Alerts_Export.xlsx"}
    )

@router.get("/preferences", response_model=NotificationPrefResponse)
async def get_notification_preferences(
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(NotificationPreference).where(NotificationPreference.user_id == current_user.id))
    pref = res.scalars().first()
    if not pref:
        pref = NotificationPreference(
            user_id=current_user.id,
            telegram_enabled=False,
            email_enabled=True,
            min_alert_level=AlertSeverity.LEVEL_1
        )
        db.add(pref)
        await db.commit()
        await db.refresh(pref)

    return NotificationPrefResponse(
        user_id=pref.user_id,
        telegram_chat_id=pref.telegram_chat_id,
        telegram_enabled=pref.telegram_enabled,
        email_enabled=pref.email_enabled,
        min_alert_level=pref.min_alert_level,
        has_bot_token=bool(pref.telegram_bot_token)
    )

@router.put("/preferences", response_model=NotificationPrefResponse)
async def update_notification_preferences(
    req: NotificationPrefRequest,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    res = await db.execute(select(NotificationPreference).where(NotificationPreference.user_id == current_user.id))
    pref = res.scalars().first()
    if not pref:
        pref = NotificationPreference(user_id=current_user.id)
        db.add(pref)

    if req.telegram_bot_token is not None:
        pref.telegram_bot_token = req.telegram_bot_token.strip() or None
    if req.telegram_chat_id is not None:
        pref.telegram_chat_id = req.telegram_chat_id.strip() or None
    if req.telegram_enabled is not None:
        pref.telegram_enabled = req.telegram_enabled
    if req.email_enabled is not None:
        pref.email_enabled = req.email_enabled
    if req.min_alert_level is not None:
        pref.min_alert_level = req.min_alert_level

    pref.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(pref)

    return NotificationPrefResponse(
        user_id=pref.user_id,
        telegram_chat_id=pref.telegram_chat_id,
        telegram_enabled=pref.telegram_enabled,
        email_enabled=pref.email_enabled,
        min_alert_level=pref.min_alert_level,
        has_bot_token=bool(pref.telegram_bot_token)
    )
