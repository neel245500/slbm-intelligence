from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field

class Settings(BaseSettings):
    APP_NAME: str = "SLBM INTELLIGENCE"
    APP_TAGLINE: str = "Smart Securities Lending. Intelligent Portfolio Opportunities."
    ENV: str = "development"
    DEBUG: bool = True
    API_PREFIX: str = "/api/v1"
    
    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./slbm_intelligence.db"
    POSTGRES_SCHEMA: str = "public"
    
    # Supabase & Auth
    SUPABASE_URL: Optional[str] = None
    SUPABASE_ANON_KEY: Optional[str] = None
    SUPABASE_SERVICE_ROLE_KEY: Optional[str] = None
    SUPABASE_JWT_SECRET: Optional[str] = None
    
    # Local JWT fallback / standalone token handling
    JWT_SECRET: str = "slbm-institutional-secret-key-super-secure-production-ready-2026"
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # Google OAuth credentials (configured securely)
    GOOGLE_CLIENT_ID: Optional[str] = None
    GOOGLE_CLIENT_SECRET: Optional[str] = None
    
    # Telegram Bot
    TELEGRAM_BOT_TOKEN: Optional[str] = None
    TELEGRAM_DEFAULT_CHAT_ID: Optional[str] = None
    
    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
        "http://localhost:3001"
    ]
    
    # Market Data Worker
    MARKET_REFRESH_INTERVAL_SECONDS: int = 5
    ALLOW_MARKET_SIMULATION_FALLBACK: bool = False
    
    # Haircuts and default charges for Lending Calculator
    DEFAULT_CUSTODY_CHARGES_BPS: float = 2.0  # 2 basis points
    DEFAULT_TRANSACTION_FEE_BPS: float = 5.0  # 5 basis points
    DEFAULT_GST_PCT: float = 18.0            # 18% GST on fees
    DEFAULT_LENDER_HAIRCUT_PCT: float = 10.0  # 10% collateral haircut buffer
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()
