import asyncio
import logging
from sqlalchemy import select
from app.database import init_db, AsyncSessionLocal
from app.models.user import Profile, UserRole
from app.models.client import Client, ClientStatus, ClientPermission, PermissionLevel
from app.models.portfolio import ClientHolding, PortfolioUpload, UploadStatus
from app.services.auth_service import AuthService
from app.services.nse_service import NseService
from app.services.liquidity_analyzer import LiquidityAnalyzer
from app.services.opportunity_matcher import OpportunityMatcher
from app.services.alert_engine import AlertEngine
from app.models.market import Security

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("slbm.seed")

async def seed_all():
    await init_db()
    async with AsyncSessionLocal() as db:
        # 1. Master securities and contracts
        await NseService.seed_master_securities_and_contracts(db)

        # 2. Super Admin User
        admin_email = "admin@slbm.terminal"
        res = await db.execute(select(Profile).where(Profile.email == admin_email))
        admin = res.scalars().first()
        if not admin:
            admin = Profile(
                email=admin_email,
                full_name="Chief Investment Officer",
                company_name="SLBM Intelligence Institutional Group",
                hashed_password=AuthService.hash_password("Admin@123"),
                role=UserRole.SUPER_ADMIN,
                is_verified=True,
                auth_provider="email"
            )
            db.add(admin)
            await db.flush()
            logger.info("Created default Super Admin user: admin@slbm.terminal (Pass: Admin@123)")

        # 3. Institutional Clients
        clients_data = [
            {"code": "CLI-001", "name": "Acme Prime Alpha Fund", "email": "alpha@acme.fund", "custodian": "HDFC Custody", "limit": 150000000.0},
            {"code": "CLI-002", "name": "Nexus Global Wealth", "email": "pms@nexuswealth.com", "custodian": "ICICI Bank Custody", "limit": 250000000.0},
            {"code": "CLI-003", "name": "Apex Family Office", "email": "investments@apexfam.in", "custodian": "Orbis Financial", "limit": 80000000.0},
            {"code": "CLI-004", "name": "Vanguard Institutional PMS", "email": "institutional@vanguard.in", "custodian": "Kotak Mahindra Custody", "limit": 300000000.0},
        ]

        created_clients = {}
        for c in clients_data:
            c_res = await db.execute(select(Client).where(Client.client_code == c["code"]))
            client_obj = c_res.scalars().first()
            if not client_obj:
                client_obj = Client(
                    client_code=c["code"],
                    name=c["name"],
                    email=c["email"],
                    custodian_name=c["custodian"],
                    approved_lending_limit=c["limit"],
                    status=ClientStatus.ACTIVE
                )
                db.add(client_obj)
                await db.flush()

                perm = ClientPermission(
                    user_id=admin.id,
                    client_id=client_obj.id,
                    permission_level=PermissionLevel.OWNER
                )
                db.add(perm)

            created_clients[c["code"]] = client_obj

        # 4. Upload Record & Holdings
        upload = PortfolioUpload(
            uploaded_by=admin.id,
            filename="Initial_Institutional_Holdings_2026.xlsx",
            file_format="XLSX",
            status=UploadStatus.COMPLETED,
            total_rows=8,
            valid_rows=8,
            summary_json='{"source": "System Bootstrap Seed"}'
        )
        db.add(upload)
        await db.flush()

        holdings_matrix = [
            # Client CLI-001: COFORGE (Demonstrating +1.25% movement -> Level 2 Alert from Section 8 example!)
            {"client": "CLI-001", "symbol": "COFORGE", "isin": "INE591G01017", "qty": 50000.0, "avail": 45000.0, "price": 2000.0},
            {"client": "CLI-001", "symbol": "INFY", "isin": "INE009A01021", "qty": 120000.0, "avail": 100000.0, "price": 1840.0},
            
            # Client CLI-002: RELIANCE & TATASTEEL
            {"client": "CLI-002", "symbol": "RELIANCE", "isin": "INE002A01018", "qty": 85000.0, "avail": 80000.0, "price": 2910.0},
            {"client": "CLI-002", "symbol": "TATASTEEL", "isin": "INE081A01020", "qty": 350000.0, "avail": 300000.0, "price": 161.5},
            
            # Client CLI-003: HDFCBANK & ICICIBANK
            {"client": "CLI-003", "symbol": "HDFCBANK", "isin": "INE040A01034", "qty": 110000.0, "avail": 95000.0, "price": 1675.0},
            {"client": "CLI-003", "symbol": "ICICIBANK", "isin": "INE090A01021", "qty": 75000.0, "avail": 60000.0, "price": 1255.0},
            
            # Client CLI-004: TCS & BAJFINANCE
            {"client": "CLI-004", "symbol": "TCS", "isin": "INE467B01029", "qty": 40000.0, "avail": 35000.0, "price": 4110.0},
            {"client": "CLI-004", "symbol": "BAJFINANCE", "isin": "INE296A01024", "qty": 25000.0, "avail": 20000.0, "price": 7120.0},
        ]

        for h in holdings_matrix:
            client_obj = created_clients[h["client"]]
            h_res = await db.execute(
                select(ClientHolding).where(
                    (ClientHolding.client_id == client_obj.id) & (ClientHolding.symbol == h["symbol"])
                )
            )
            existing_h = h_res.scalars().first()
            if not existing_h:
                new_h = ClientHolding(
                    client_id=client_obj.id,
                    symbol=h["symbol"],
                    isin=h["isin"],
                    quantity=h["qty"],
                    available_quantity=h["avail"],
                    average_purchase_price=h["price"],
                    last_upload_id=upload.id
                )
                db.add(new_h)

        await db.commit()
        logger.info("Holdings matrix seeded.")

        # 5. Compute liquidity scores
        sec_res = await db.execute(select(Security.symbol))
        for sym in sec_res.scalars().all():
            await LiquidityAnalyzer.analyze_and_record_metric(sym, None, db)

        # 6. Execute Opportunity Matching
        opps = await OpportunityMatcher.match_all_client_opportunities(db)
        logger.info(f"Opportunity matcher produced {len(opps)} opportunities.")

        # 7. Evaluate and trigger Alerts
        alerts = await AlertEngine.evaluate_holdings_for_alerts(db)
        logger.info(f"Alert engine generated {len(alerts)} alerts.")

    logger.info("System database seeding fully completed.")

if __name__ == "__main__":
    asyncio.run(seed_all())
