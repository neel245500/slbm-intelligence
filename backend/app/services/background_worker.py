import asyncio
import logging
import os
import httpx
from app.database import AsyncSessionLocal
from app.config import settings
from app.services.nse_service import NseService
from app.services.alert_engine import AlertEngine
from app.services.opportunity_matcher import OpportunityMatcher
from app.services.liquidity_analyzer import LiquidityAnalyzer
from app.models.market import Security, SlbmMarketSnapshot
from sqlalchemy import select, func

logger = logging.getLogger("slbm.worker")

class MarketDataWorker:
    _task: asyncio.Task = None
    _keep_alive_task: asyncio.Task = None
    _running: bool = False

    @classmethod
    async def keep_alive_loop(cls):
        """
        Automatically pings /health and the Frontend every 10 seconds inside the server
        so Render services stay active without needing any external PC script.
        """
        await asyncio.sleep(5)
        port = os.getenv("PORT", "8000")
        backend_url = os.getenv("RENDER_EXTERNAL_URL", f"http://127.0.0.1:{port}").rstrip("/")
        frontend_url = os.getenv("FRONTEND_URL", "").rstrip("/")

        async with httpx.AsyncClient(timeout=8.0) as client:
            while cls._running:
                try:
                    await client.get(f"{backend_url}/health")
                    if frontend_url:
                        await client.get(frontend_url)
                except Exception:
                    pass
                await asyncio.sleep(10)

    @classmethod
    async def run_loop(cls):
        logger.info("Market data background worker started.")
        cls._running = True
        
        while cls._running:
            try:
                async with AsyncSessionLocal() as session:
                    # 1. Update market cycle & check NSE feed
                    await NseService.update_market_cycle(session)

                    # 2. Recalculate liquidity for actively tracked SLB securities
                    sec_res = await session.execute(select(func.distinct(SlbmMarketSnapshot.symbol)))
                    symbols = sec_res.scalars().all()
                    for sym in symbols:
                        try:
                            await LiquidityAnalyzer.analyze_and_record_metric(sym, None, session)
                        except Exception as e:
                            logger.error(f"Error analyzing liquidity for {sym}: {e}")

                    # 3. Match client opportunities
                    await OpportunityMatcher.match_all_client_opportunities(session)

                    # 4. Run underlying price alert engine
                    await AlertEngine.evaluate_holdings_for_alerts(session)

            except asyncio.CancelledError:
                logger.info("Background worker task cancelled.")
                break
            except Exception as e:
                logger.error(f"Unexpected error in market worker loop: {e}", exc_info=True)

            await asyncio.sleep(settings.MARKET_REFRESH_INTERVAL_SECONDS)

    @classmethod
    def start(cls):
        if not cls._task or cls._task.done():
            cls._task = asyncio.create_task(cls.run_loop())
        if not cls._keep_alive_task or cls._keep_alive_task.done():
            cls._keep_alive_task = asyncio.create_task(cls.keep_alive_loop())

    @classmethod
    async def stop(cls):
        cls._running = False
        for t in (cls._task, cls._keep_alive_task):
            if t and not t.done():
                t.cancel()
                try:
                    await t
                except asyncio.CancelledError:
                    pass
        logger.info("Market data background worker stopped.")
