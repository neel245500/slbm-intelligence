import asyncio
import logging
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
    _running: bool = False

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

    @classmethod
    async def stop(cls):
        cls._running = False
        if cls._task and not cls._task.done():
            cls._task.cancel()
            try:
                await cls._task
            except asyncio.CancelledError:
                pass
        logger.info("Market data background worker stopped.")
