import logging
from typing import Any, Awaitable, Callable

from aiogram import BaseMiddleware
from aiogram.types import Message, TelegramObject

from services.redis_service import RedisService

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseMiddleware):
    def __init__(self, redis: RedisService) -> None:
        self._redis = redis
        super().__init__()

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if isinstance(event, Message) and event.from_user:
            if await self._redis.is_rate_limited(event.from_user.id):
                logger.warning("Rate limited: user_id=%s", event.from_user.id)
                await event.answer("⏳ Too many requests. Please slow down.")
                return

        return await handler(event, data)
