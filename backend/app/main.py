import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.database import init_db, AsyncSessionLocal
from app.services.nse_service import NseService
from app.services.background_worker import MarketDataWorker
from app.routers import (
    auth, clients, portfolio, market, scanner, liquidity,
    alerts, calendar, calculator, reports, users, dashboard
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("slbm.main")

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Initialize Database Tables
    logger.info(f"Starting {settings.APP_NAME}...")
    await init_db()

    # Start Market Data Background Worker (which runs real sync in background)
    MarketDataWorker.start()

    yield

    # Shutdown: Stop Worker cleanly
    await MarketDataWorker.stop()
    logger.info("Application shutdown completed.")

app = FastAPI(
    title=settings.APP_NAME,
    description=f"{settings.APP_TAGLINE} Institutional SLBM Portfolio Management & Market Intelligence Platform.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(auth.router, prefix=settings.API_PREFIX)
app.include_router(clients.router, prefix=settings.API_PREFIX)
app.include_router(portfolio.router, prefix=settings.API_PREFIX)
app.include_router(market.router, prefix=settings.API_PREFIX)
app.include_router(scanner.router, prefix=settings.API_PREFIX)
app.include_router(liquidity.router, prefix=settings.API_PREFIX)
app.include_router(alerts.router, prefix=settings.API_PREFIX)
app.include_router(calendar.router, prefix=settings.API_PREFIX)
app.include_router(calculator.router, prefix=settings.API_PREFIX)
app.include_router(reports.router, prefix=settings.API_PREFIX)
app.include_router(users.router, prefix=settings.API_PREFIX)
app.include_router(dashboard.router, prefix=settings.API_PREFIX)

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "environment": settings.ENV,
        "freshness": NseService.get_freshness_status()
    }

@app.get("/")
async def root():
    return {
        "app": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "api_docs": "/docs",
        "health": "/health"
    }
