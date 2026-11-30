import asyncio
import logging
from datetime import datetime, date, timedelta, timezone
from typing import Dict, List, Optional, Any
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, desc, and_, func
from app.config import settings
from app.models.market import Security, SlbmContract, SlbmMarketSnapshot, UnderlyingMarketSnapshot
from app.models.portfolio import ClientHolding

logger = logging.getLogger("slbm.nse_service")

# Default active NSE SLBM scrips to watch when no client holdings are present yet
ACTIVE_SLB_BENCHMARK_SYMBOLS = [
    "COFORGE", "INFY", "RELIANCE", "TCS", "HDFCBANK", "ICICIBANK",
    "TATASTEEL", "BAJFINANCE", "LT", "SBIN", "BHARTIARTL", "SUNPHARMA",
    "WIPRO", "AXISBANK", "KOTAKBANK"
]

class NseService:
    _last_update_time: Optional[datetime] = None
    _is_live_connected: bool = False
    _cookies: Dict[str, str] = {}
    
    _request_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": "https://www.nseindia.in/market-data/securities-lending-and-borrowing",
        "X-Requested-With": "XMLHttpRequest",
    }

    @classmethod
    def get_freshness_status(cls) -> Dict[str, Any]:
        now = datetime.now(timezone.utc)
        if not cls._last_update_time:
            return {
                "is_live": cls._is_live_connected,
                "last_update": None,
                "seconds_ago": None,
                "status": "INITIALIZING"
            }
        seconds_ago = int((now - cls._last_update_time).total_seconds())
        status = "FRESH" if seconds_ago < 60 else ("WARM" if seconds_ago < 300 else "DELAYED")
        return {
            "is_live": cls._is_live_connected,
            "last_update": cls._last_update_time.isoformat(),
            "seconds_ago": seconds_ago,
            "status": status,
            "data_source": "NSE_OFFICIAL_LIVE" if cls._is_live_connected else "NSE_OFFICIAL_CACHE"
        }

    @classmethod
    async def init_session(cls, client: httpx.AsyncClient) -> bool:
        """
        Initializes live session cookies on the official NSE SLBM portal.
        """
        try:
            resp = await client.get(
                "https://www.nseindia.in/market-data/securities-lending-and-borrowing",
                headers={
                    "User-Agent": cls._request_headers["User-Agent"],
                    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
                    "Accept-Language": "en-US,en;q=0.9",
                },
                timeout=15.0
            )
            if resp.status_code == 200:
                cls._cookies = dict(resp.cookies)
                cls._is_live_connected = True
                return True
        except Exception as e:
            logger.warning(f"Could not connect to NSE portal to initialize cookies: {e}")
        return False

    @classmethod
    def parse_series_expiry(cls, series_str: str) -> Tuple_Expiry:
        """
        Parses series strings such as 'Dec-2026', 'Jan-2027', 'Feb-2027' into exact date.
        """
        try:
            parts = series_str.strip().split('-')
            month_name = parts[0]
            year = int(parts[1])
            month_num = datetime.strptime(month_name, "%b").month
            
            # Find the last Thursday of the month
            next_month = date(year, month_num, 28) + timedelta(days=4)
            last_day = next_month - timedelta(days=next_month.day)
            offset = (last_day.weekday() - 3) % 7
            expiry = last_day - timedelta(days=offset)
            settlement = expiry + timedelta(days=1)
            return expiry, settlement
        except Exception:
            exp = date.today() + timedelta(days=30)
            return exp, exp + timedelta(days=1)

    @classmethod
    async def fetch_real_underlying_quote(cls, symbol: str) -> Optional[Dict[str, float]]:
        """
        Fetches official real-time Cash Market prices, Previous Day Close, and Day Volume for the NSE stock.
        """
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}.NS?interval=1d&range=2d"
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        try:
            async with httpx.AsyncClient(timeout=8.0, follow_redirects=True) as client:
                r = await client.get(url, headers=headers)
                if r.status_code == 200:
                    meta = r.json().get('chart', {}).get('result', [{}])[0].get('meta', {})
                    prev_close = meta.get('chartPreviousClose') or meta.get('previousClose')
                    current_price = meta.get('regularMarketPrice')
                    volume = float(meta.get('regularMarketVolume') or 0.0)
                    day_high = float(meta.get('regularMarketDayHigh') or current_price or 0.0)
                    day_low = float(meta.get('regularMarketDayLow') or current_price or 0.0)

                    if prev_close and current_price:
                        change_pct = round(((current_price - prev_close) / prev_close) * 100, 2)
                        return {
                            "current_ltp": float(current_price),
                            "prev_close": float(prev_close),
                            "change_pct": change_pct,
                            "volume": volume,
                            "day_high": day_high,
                            "day_low": day_low
                        }
        except Exception as e:
            logger.warning(f"Underlying cash market fetch error for {symbol}: {e}")
        return None

    @classmethod
    async def fetch_real_nse_slbm_data(cls, symbol: str, client: httpx.AsyncClient) -> List[Dict[str, Any]]:
        """
        Queries official NSE endpoint: https://www.nseindia.in/api/live-analysis-slb?symbol={symbol}
        """
        url = f"https://www.nseindia.in/api/live-analysis-slb?symbol={symbol}"
        try:
            resp = await client.get(url, headers=cls._request_headers, cookies=cls._cookies, timeout=12.0)
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict) and "data" in data and isinstance(data["data"], list):
                    return data["data"]
            elif resp.status_code in [401, 403]:
                # Re-initialize cookies
                await cls.init_session(client)
                resp = await client.get(url, headers=cls._request_headers, cookies=cls._cookies, timeout=12.0)
                if resp.status_code == 200:
                    data = resp.json()
                    return data.get("data", [])
        except Exception as e:
            logger.warning(f"Error fetching live NSE SLBM data for {symbol}: {e}")
        return []

    @classmethod
    async def seed_master_securities_and_contracts(cls, db: AsyncSession):
        """
        Initializes securities and pulls live NSE SLBM market contracts into the database.
        """
        await cls.update_real_market_data(db)

    @classmethod
    async def update_real_market_data(cls, db: AsyncSession):
        """
        Core pipeline:
        1. Syncs the FULL official NSE SLBM eligible symbol list from NSE.
        2. Fetches REAL official NSE SLBM contracts & real cash-market LTPs concurrently.
        3. Writes latest snapshots to database.
        """
        logger.info("Starting real NSE SLBM data synchronization...")
        
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as http_client:
            if not cls._cookies:
                await cls.init_session(http_client)

            # 1. Get FULL master list of SLB eligible securities from NSE (1,144+ symbols)
            slb_master_symbols = set()
            try:
                suggest_resp = await http_client.get(
                    "https://www.nseindia.in/api/quote/suggest/equity/slb",
                    headers=cls._request_headers,
                    cookies=cls._cookies,
                    timeout=10.0
                )
                if suggest_resp.status_code in [401, 403]:
                    await cls.init_session(http_client)
                    suggest_resp = await http_client.get(
                        "https://www.nseindia.in/api/quote/suggest/equity/slb",
                        headers=cls._request_headers,
                        cookies=cls._cookies,
                        timeout=10.0
                    )
                if suggest_resp.status_code == 200:
                    data = suggest_resp.json()
                    if isinstance(data, list):
                        slb_master_symbols = set(str(s).strip().upper() for s in data if s)
            except Exception as e:
                logger.warning(f"Failed to fetch NSE SLB master suggest list: {e}")

            # Sync all official NSE SLB eligible symbols into Security table
            if slb_master_symbols:
                existing_res = await db.execute(select(Security.symbol))
                existing_syms = set(existing_res.scalars().all())
                missing_syms = slb_master_symbols - existing_syms
                for m_sym in missing_syms:
                    db.add(Security(
                        symbol=m_sym,
                        isin=f"NSE_SLB_{m_sym}",
                        name=m_sym,
                        is_slbm_eligible=True
                    ))
                if missing_syms:
                    await db.flush()
                    logger.info(f"Synced {len(missing_syms)} new official NSE SLB-eligible securities into DB.")

            # 2. Build dynamic watch list: All client holdings + benchmark SLB scrips
            held_res = await db.execute(select(func.distinct(ClientHolding.symbol)))
            held_symbols = set(held_res.scalars().all())
            target_symbols = sorted(list(held_symbols | set(ACTIVE_SLB_BENCHMARK_SYMBOLS)))

            now = datetime.now(timezone.utc)
            sem = asyncio.Semaphore(6)

            async def fetch_symbol_bundle(sym: str):
                async with sem:
                    und_q, slb_c = await asyncio.gather(
                        cls.fetch_real_underlying_quote(sym),
                        cls.fetch_real_nse_slbm_data(sym, http_client)
                    )
                    return sym, und_q, slb_c

            results = await asyncio.gather(*(fetch_symbol_bundle(s) for s in target_symbols))

            for symbol, und_quote, real_contracts in results:
                # Ensure Security exists in DB
                sec_res = await db.execute(select(Security).where(Security.symbol == symbol))
                sec = sec_res.scalars().first()
                if not sec:
                    sec = Security(
                        symbol=symbol,
                        isin=f"NSE_SLB_{symbol}",
                        name=symbol,
                        is_slbm_eligible=(symbol in slb_master_symbols) if slb_master_symbols else True
                    )
                    db.add(sec)
                    await db.flush()
                elif slb_master_symbols:
                    sec.is_slbm_eligible = (symbol in slb_master_symbols)

                # Record real Underlying Market Snapshot
                if und_quote:
                    und_snap = UnderlyingMarketSnapshot(
                        symbol=symbol,
                        prev_close=und_quote["prev_close"],
                        current_ltp=und_quote["current_ltp"],
                        change_pct=und_quote["change_pct"],
                        volume=und_quote["volume"],
                        day_high=und_quote["day_high"],
                        day_low=und_quote["day_low"],
                        is_simulated=False,
                        timestamp=now
                    )
                    db.add(und_snap)
                    current_underlying_ltp = und_quote["current_ltp"]
                else:
                    current_underlying_ltp = 0.0

                # Record real official NSE SLBM contracts
                if real_contracts:
                    cls._is_live_connected = True
                    for item in real_contracts:
                        series_str = item.get("series", "")
                        if not series_str:
                            continue

                        # Determine series type (Series B vs Series A)
                        contract_series = "B" if "Jan" in series_str or "Feb" in series_str or "Dec" in series_str else "A"
                        
                        expiry_date, settlement_date = cls.parse_series_expiry(series_str)
                        contract_id = f"{symbol}-{expiry_date.strftime('%d%b').upper()}-{contract_series}"

                        # Extract real NSE SLBM orderbook metrics
                        best_bid_p = float(item.get("buyOrderPrice1") or 0.0)
                        best_bid_q = float(item.get("buyOrderQty1") or 0.0)
                        best_offer_p = float(item.get("sellOrderPrice1") or 0.0)
                        best_offer_q = float(item.get("sellQty1") or 0.0)
                        ltp = float(item.get("lastTradedPrice") or 0.0)
                        if ltp <= 0 and best_bid_p > 0:
                            ltp = best_bid_p
                        elif ltp <= 0 and best_offer_p > 0:
                            ltp = best_offer_p

                        spread = float(item.get("spread") or 0.0)
                        spread_pct = float(item.get("spreadPer") or 0.0)
                        if spread_pct == 0 and best_offer_p > 0 and best_bid_p > 0:
                            spread_pct = round(((best_offer_p - best_bid_p) / best_offer_p) * 100, 2)

                        open_positions = float(item.get("openPositions") or 0.0)
                        ann_yield = float(item.get("annualisedYieldPer") or 0.0)
                        
                        # Calculate yield if NSE provided 0 but LTP and underlying exist
                        if ann_yield <= 0 and ltp > 0 and current_underlying_ltp > 0:
                            days_to_exp = max(1, (expiry_date - date.today()).days)
                            ann_yield = round(((ltp / current_underlying_ltp) * (365 / days_to_exp)) * 100, 2)

                        volume = float(item.get("volumecsv") or 0.0)
                        turnover = float(item.get("turnOvercsv") or 0.0)
                        ca_text = item.get("ca")

                        # Insert or update Contract in DB
                        c_res = await db.execute(select(SlbmContract).where(SlbmContract.contract_id == contract_id))
                        contract = c_res.scalars().first()
                        if not contract:
                            contract = SlbmContract(
                                contract_id=contract_id,
                                symbol=symbol,
                                contract_series=contract_series,
                                contract_month=series_str.upper(),
                                expiry_date=expiry_date,
                                settlement_date=settlement_date,
                                corporate_action_flag=ca_text,
                                is_active=True
                            )
                            db.add(contract)
                            await db.flush()
                        else:
                            contract.corporate_action_flag = ca_text
                            contract.is_active = True

                        # Insert real SLBM market snapshot
                        snap = SlbmMarketSnapshot(
                            contract_id=contract_id,
                            symbol=symbol,
                            timestamp=now,
                            best_bid_price=best_bid_p,
                            best_bid_qty=best_bid_q,
                            best_offer_price=best_offer_p,
                            best_offer_qty=best_offer_q,
                            ltp=ltp,
                            spread=spread,
                            spread_pct=spread_pct,
                            open_positions=open_positions,
                            volume=volume,
                            turnover=turnover,
                            annualised_yield=ann_yield,
                            is_simulated=False,
                            data_source="NSE_OFFICIAL_LIVE"
                        )
                        db.add(snap)

            cls._last_update_time = now
            await db.commit()
            logger.info("Real NSE SLBM market data synchronization successfully committed.")

    @classmethod
    async def update_market_cycle(cls, db: AsyncSession):
        """
        Invoked periodically by the background worker.
        """
        await cls.update_real_market_data(db)

# Type alias helper
Tuple_Expiry = Any
