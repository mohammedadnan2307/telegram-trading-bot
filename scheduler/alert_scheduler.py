import logging
from datetime import datetime, timezone

from aiogram import Bot
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from config.settings import get_settings
from services.alert_service import AlertService
from services.crypto_service import CryptoService

logger = logging.getLogger(__name__)


class AlertScheduler:
    def __init__(self, bot: Bot, alert_service: AlertService, crypto_service: CryptoService) -> None:
        self._bot = bot
        self._alert_service = alert_service
        self._crypto_service = crypto_service
        self._scheduler = AsyncIOScheduler()

    def start(self) -> None:
        self._scheduler.add_job(
            self._check_alerts,
            trigger=IntervalTrigger(seconds=get_settings().alert_check_interval_seconds),
            id="alert_checker",
            replace_existing=True,
            next_run_time=datetime.now(timezone.utc),
        )
        self._scheduler.start()
        logger.info("Alert scheduler started (interval=%ds).", get_settings().alert_check_interval_seconds)

    def stop(self) -> None:
        if self._scheduler.running:
            self._scheduler.shutdown(wait=False)

    async def _check_alerts(self) -> None:
        try:
            pending = await self._alert_service.get_pending_alerts()
            if not pending:
                return

            symbols = list({alert.symbol for alert, _ in pending})
            prices = await self._crypto_service.get_prices_bulk(symbols)

            triggered = 0
            for alert, telegram_id in pending:
                current_price = prices.get(alert.symbol)
                if current_price is None:
                    continue
                if current_price >= alert.target_price:
                    await self._notify_user(telegram_id, alert.symbol, current_price, alert.target_price)
                    await self._alert_service.mark_triggered(alert.id)
                    triggered += 1

            if triggered:
                logger.info("%d alert(s) triggered.", triggered)

        except Exception as exc:
            logger.error("Alert scheduler error: %s", exc, exc_info=True)

    async def _notify_user(self, telegram_id: int, symbol: str, current_price: float, target_price: float) -> None:
        try:
            await self._bot.send_message(
                chat_id=telegram_id,
                text=(
                    f"🔔 *Price Alert Triggered!*\n\n"
                    f"Symbol: *{symbol}*\n"
                    f"Your target: `${target_price:,.2f}`\n"
                    f"Current price: `${current_price:,.2f}`\n\n"
                    "_Set a new alert with /setalert_"
                ),
                parse_mode="Markdown",
            )
        except Exception as exc:
            logger.warning("Failed to notify user %s: %s", telegram_id, exc)
