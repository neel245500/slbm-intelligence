from typing import List, Optional
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc
from app.database import get_db
from app.models.user import Profile, UserRole
from app.models.client import Client, ClientStatus, ClientPermission, PermissionLevel
from app.models.portfolio import ClientHolding
from app.models.opportunity import Opportunity
from app.models.alert import Alert
from app.models.market import UnderlyingMarketSnapshot
from app.schemas.client import ClientCreate, ClientUpdate, ClientResponse, ClientDetailResponse, ClientHoldingSummary
from app.services.auth_service import AuthService

router = APIRouter(prefix="/clients", tags=["Client Management"])

@router.get("", response_model=List[ClientResponse])
async def list_clients(
    search: Optional[str] = Query(None),
    status_filter: Optional[ClientStatus] = Query(None),
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Client)
    
    # Non-admins only see permitted clients
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        query = query.join(ClientPermission, Client.id == ClientPermission.client_id).where(
            ClientPermission.user_id == current_user.id
        )

    if search:
        s = f"%{search.strip()}%"
        query = query.where(or_(Client.name.ilike(s), Client.client_code.ilike(s), Client.custodian_name.ilike(s)))

    if status_filter:
        query = query.where(Client.status == status_filter)
    else:
        query = query.where(Client.status != ClientStatus.ARCHIVED)

    query = query.order_by(Client.client_code.asc())
    res = await db.execute(query)
    clients = res.scalars().all()

    response_list = []
    for c in clients:
        # Aggregated stats per client
        holdings_res = await db.execute(
            select(
                func.count(ClientHolding.id),
                func.sum(ClientHolding.quantity * ClientHolding.average_purchase_price),
                func.sum(ClientHolding.available_quantity * ClientHolding.average_purchase_price)
            ).where(ClientHolding.client_id == c.id)
        )
        count, total_val, avail_val = holdings_res.first()

        opp_count_res = await db.execute(
            select(func.count(Opportunity.id)).where(
                and_(Opportunity.client_id == c.id, Opportunity.status == "active")
            )
        )
        opp_count = opp_count_res.scalar_one()

        resp = ClientResponse(
            id=c.id,
            client_code=c.client_code,
            name=c.name,
            email=c.email,
            phone=c.phone,
            demat_account_no=c.demat_account_no,
            custodian_name=c.custodian_name,
            status=c.status,
            approved_lending_limit=c.approved_lending_limit,
            haircut_preference_pct=c.haircut_preference_pct,
            created_at=c.created_at,
            updated_at=c.updated_at,
            total_stocks_count=count or 0,
            total_portfolio_value=round(total_val or 0.0, 2),
            total_available_value=round(avail_val or 0.0, 2),
            active_opportunities_count=opp_count or 0
        )
        response_list.append(resp)

    return response_list

@router.post("", response_model=ClientResponse)
async def create_client(
    req: ClientCreate,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Role check: only analysts and above can add clients
    if current_user.role == UserRole.READ_ONLY:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Read-only users cannot create clients.")

    # Check code unique
    existing = await db.execute(select(Client).where(Client.client_code == req.client_code.strip().upper()))
    if existing.scalars().first():
        raise HTTPException(status_code=400, detail=f"Client with code {req.client_code} already exists.")

    client = Client(
        client_code=req.client_code.strip().upper(),
        name=req.name.strip(),
        email=req.email.strip() if req.email else None,
        phone=req.phone.strip() if req.phone else None,
        demat_account_no=req.demat_account_no.strip() if req.demat_account_no else None,
        custodian_name=req.custodian_name or "HDFC Custody",
        approved_lending_limit=req.approved_lending_limit or 100000000.0,
        haircut_preference_pct=req.haircut_preference_pct or 10.0,
        status=ClientStatus.ACTIVE
    )
    db.add(client)
    await db.flush()

    # Assign creator owner permission
    perm = ClientPermission(
        user_id=current_user.id,
        client_id=client.id,
        permission_level=PermissionLevel.OWNER
    )
    db.add(perm)
    await db.commit()
    await db.refresh(client)

    return ClientResponse(
        id=client.id,
        client_code=client.client_code,
        name=client.name,
        email=client.email,
        phone=client.phone,
        demat_account_no=client.demat_account_no,
        custodian_name=client.custodian_name,
        status=client.status,
        approved_lending_limit=client.approved_lending_limit,
        haircut_preference_pct=client.haircut_preference_pct,
        created_at=client.created_at,
        updated_at=client.updated_at,
        total_stocks_count=0,
        total_portfolio_value=0.0,
        total_available_value=0.0,
        active_opportunities_count=0
    )

@router.get("/{client_id}", response_model=ClientDetailResponse)
async def get_client_details(
    client_id: str,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    # Fetch holdings strictly for this client
    holdings_stmt = select(ClientHolding).where(ClientHolding.client_id == client.id).order_by(ClientHolding.symbol.asc())
    holdings_res = await db.execute(holdings_stmt)
    holdings = holdings_res.scalars().all()

    holding_summaries = []
    total_val = 0.0
    avail_val = 0.0

    for h in holdings:
        # Get latest market price
        und_res = await db.execute(
            select(UnderlyingMarketSnapshot.current_ltp)
            .where(UnderlyingMarketSnapshot.symbol == h.symbol)
            .order_by(desc(UnderlyingMarketSnapshot.timestamp)).limit(1)
        )
        curr_price = und_res.scalar_one_or_none() or h.average_purchase_price
        val = h.quantity * curr_price
        total_val += val
        avail_val += (h.available_quantity * curr_price)

        holding_summaries.append(
            ClientHoldingSummary(
                symbol=h.symbol,
                isin=h.isin,
                quantity=h.quantity,
                available_quantity=h.available_quantity,
                lent_quantity=h.lent_quantity,
                average_purchase_price=h.average_purchase_price,
                current_market_price=round(curr_price, 2),
                total_value=round(val, 2)
            )
        )

    opp_count_res = await db.execute(
        select(func.count(Opportunity.id)).where(
            and_(Opportunity.client_id == client.id, Opportunity.status == "active")
        )
    )
    opp_count = opp_count_res.scalar_one()

    return ClientDetailResponse(
        id=client.id,
        client_code=client.client_code,
        name=client.name,
        email=client.email,
        phone=client.phone,
        demat_account_no=client.demat_account_no,
        custodian_name=client.custodian_name,
        status=client.status,
        approved_lending_limit=client.approved_lending_limit,
        haircut_preference_pct=client.haircut_preference_pct,
        created_at=client.created_at,
        updated_at=client.updated_at,
        total_stocks_count=len(holding_summaries),
        total_portfolio_value=round(total_val, 2),
        total_available_value=round(avail_val, 2),
        active_opportunities_count=opp_count or 0,
        holdings=holding_summaries
    )

@router.put("/{client_id}", response_model=ClientResponse)
async def update_client(
    client_id: str,
    req: ClientUpdate,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role == UserRole.READ_ONLY:
        raise HTTPException(status_code=403, detail="Read-only users cannot modify clients.")

    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    if req.name is not None:
        client.name = req.name.strip()
    if req.email is not None:
        client.email = req.email.strip()
    if req.phone is not None:
        client.phone = req.phone.strip()
    if req.demat_account_no is not None:
        client.demat_account_no = req.demat_account_no.strip()
    if req.custodian_name is not None:
        client.custodian_name = req.custodian_name.strip()
    if req.status is not None:
        client.status = req.status
    if req.approved_lending_limit is not None:
        client.approved_lending_limit = req.approved_lending_limit
    if req.haircut_preference_pct is not None:
        client.haircut_preference_pct = req.haircut_preference_pct

    client.updated_at = datetime.now(timezone.utc)
    await db.commit()
    await db.refresh(client)

    return ClientResponse(
        id=client.id,
        client_code=client.client_code,
        name=client.name,
        email=client.email,
        phone=client.phone,
        demat_account_no=client.demat_account_no,
        custodian_name=client.custodian_name,
        status=client.status,
        approved_lending_limit=client.approved_lending_limit,
        haircut_preference_pct=client.haircut_preference_pct,
        created_at=client.created_at,
        updated_at=client.updated_at,
        total_stocks_count=0,
        total_portfolio_value=0.0,
        total_available_value=0.0,
        active_opportunities_count=0
    )

@router.delete("/{client_id}")
async def archive_client(
    client_id: str,
    current_user: Profile = Depends(AuthService.get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role not in [UserRole.SUPER_ADMIN, UserRole.ADMIN]:
        raise HTTPException(status_code=403, detail="Only Admins can archive clients.")

    client = await db.get(Client, client_id)
    if not client:
        raise HTTPException(status_code=404, detail="Client not found.")

    client.status = ClientStatus.ARCHIVED
    client.updated_at = datetime.now(timezone.utc)
    await db.commit()
    return {"message": f"Client {client.client_code} archived successfully."}
