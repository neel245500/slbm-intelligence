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

        await db.commit()

        # 3. Compute liquidity scores for live NSE securities
        sec_res = await db.execute(select(Security.symbol))
        for sym in sec_res.scalars().all():
            await LiquidityAnalyzer.analyze_and_record_metric(sym, None, db)

    logger.info("System database bootstrap (Admin + Live NSE Securities) completed with zero demo clients.")

if __name__ == "__main__":
    asyncio.run(seed_all())
