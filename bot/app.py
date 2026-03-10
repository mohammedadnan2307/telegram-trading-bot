import logging

from aiogram import Bot, Dispatcher

from bot.handlers import admin_router, user_router
from bot.middlewares import RateLimitMiddleware
from config.settings import get_settings
from database.db import close_db, init_db
from scheduler.alert_scheduler import AlertScheduler
from services.alert_service import AlertService
from services.crypto_service import CryptoService
from services.redis_service import RedisService
from services.signal_service import SignalService
from services.user_service import UserService

logger = logging.getLogger(__name__)


async def create_bot() -> tuple[Bot, Dispatcher]:
    settings = get_settings()

    bot = Bot(token=settings.telegram_bot_token)
    dp = Dispatcher()

    redis = RedisService()
    crypto_service = CryptoService(redis=redis)
    user_service = UserService()
    signal_service = SignalService()
    alert_service = AlertService()

    dp.message.middleware(RateLimitMiddleware(redis=redis))

    dp["redis"] = redis
    dp["crypto_service"] = crypto_service
    dp["user_service"] = user_service
    dp["signal_service"] = signal_service
    dp["alert_service"] = alert_service

    dp.include_router(user_router)
    dp.include_router(admin_router)

    scheduler = AlertScheduler(bot=bot, alert_service=alert_service, crypto_service=crypto_service)

    @dp.startup()
    async def on_startup() -> None:
        await init_db()
        scheduler.start()
        logger.info("Bot ready.")

    @dp.shutdown()
    async def on_shutdown() -> None:
        scheduler.stop()
        await crypto_service.close()
        await redis.close()
        await close_db()

    return bot, dp
