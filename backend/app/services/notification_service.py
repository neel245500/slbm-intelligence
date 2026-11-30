import logging
from typing import Optional
import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.config import settings
from app.models.alert import Alert, NotificationPreference
from app.models.client import Client

logger = logging.getLogger("slbm.notification_service")

class NotificationService:
    @classmethod
    async def send_telegram_message(
        cls,
        bot_token: str,
        chat_id: str,
        message_text: str
    ) -> bool:
        """
        Sends HTML-formatted alert via official Telegram Bot API.
        """
        if not bot_token or not chat_id:
            return False

        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload = {
            "chat_id": chat_id,
            "text": message_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True
        }
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    logger.info(f"Telegram notification sent successfully to chat_id: {chat_id}")
                    return True
                else:
                    logger.warning(f"Telegram API error {resp.status_code}: {resp.text}")
                    return False
        except Exception as e:
            logger.error(f"Failed to deliver Telegram notification: {e}")
            return False

    @classmethod
    def format_alert_telegram_html(cls, alert: Alert, client_name: str) -> str:
        arrow = "🟢 ▲" if alert.movement_direction.value == "UP" else ("🔴 ▼" if alert.movement_direction.value == "DOWN" else "⚪ ▬")
        sign = "+" if alert.movement_pct > 0 else ""
        
        msg = f"""<b>⚡ SLBM INTELLIGENCE ALERT</b>
<b>[{alert.severity.value}] {arrow} {alert.symbol} ({sign}{alert.movement_pct}%)</b>

<b>Client:</b> {client_name}
<b>Underlying Price:</b> ₹{alert.current_underlying_ltp:,.2f} (Prev: ₹{alert.prev_close:,.2f})
<b>Available Holdings:</b> {alert.available_shares:,.0f} shares (Total: {alert.client_holdings:,.0f})

<b>SLBM Contract:</b> Series {alert.contract_series} ({alert.contract_expiry or 'Near Month'})
<b>Lending Fee:</b> ₹{alert.slbm_ltp:,.2f}
<b>Best Bid / Offer:</b> ₹{alert.best_bid:,.2f} / ₹{alert.best_offer:,.2f}
<b>Annualised Yield:</b> <b>{alert.annualised_yield:.2f}%</b>
<b>Liquidity Score:</b> {alert.liquidity_score:.0f}/100

<i>Institutional Portfolio Alert • SLBM Intelligence Terminal</i>"""
        return msg

    @classmethod
    async def dispatch_alert(cls, alert: Alert, db: AsyncSession):
        """
        Dispatches alert across configured channels based on user preferences.
        """
        # Fetch client name
        c_res = await db.execute(select(Client.name).where(Client.id == alert.client_id))
        client_name = c_res.scalar_one_or_none() or "Institutional Client"

        # Check all registered notification preferences
        pref_stmt = select(NotificationPreference).where(NotificationPreference.telegram_enabled == True)
        pref_res = await db.execute(pref_stmt)
        prefs = pref_res.scalars().all()

        telegram_sent = False
        for p in prefs:
            bot_token = p.telegram_bot_token or settings.TELEGRAM_BOT_TOKEN
            chat_id = p.telegram_chat_id or settings.TELEGRAM_DEFAULT_CHAT_ID

            if bot_token and chat_id:
                formatted_html = cls.format_alert_telegram_html(alert, client_name)
                success = await cls.send_telegram_message(bot_token, chat_id, formatted_html)
                if success:
                    telegram_sent = True

        if telegram_sent:
            alert.notified_telegram = True
            await db.commit()
