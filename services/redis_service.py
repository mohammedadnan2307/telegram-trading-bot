import logging
from typing import Optional

import redis.asyncio as aioredis

from config.settings import get_settings

logger = logging.getLogger(__name__)


class RedisService:
    def __init__(self) -> None:
        self._client = aioredis.from_url(
            get_settings().redis_url,
            encoding="utf-8",
            decode_responses=True,
        )

    async def close(self) -> None:
        await self._client.aclose()

    async def get(self, key: str) -> Optional[str]:
        try:
            return await self._client.get(key)
        except Exception as exc:
            logger.warning("Redis GET error [%s]: %s", key, exc)
            return None

    async def set(self, key: str, value: str, ttl: int = 60) -> bool:
        try:
            await self._client.set(key, value, ex=ttl)
            return True
        except Exception as exc:
            logger.warning("Redis SET error [%s]: %s", key, exc)
            return False

    async def delete(self, key: str) -> None:
        try:
            await self._client.delete(key)
        except Exception as exc:
            logger.warning("Redis DELETE error [%s]: %s", key, exc)

    async def is_rate_limited(self, user_id: int) -> bool:
        settings = get_settings()
        key = f"rl:{user_id}"
        try:
            pipe = self._client.pipeline()
            await pipe.incr(key)
            await pipe.expire(key, settings.rate_limit_window)
            results = await pipe.execute()
            return results[0] > settings.rate_limit_requests
        except Exception as exc:
            logger.warning("Rate-limit check error for user %s: %s", user_id, exc)
            return False

    async def ping(self) -> bool:
        try:
            return await self._client.ping()
        except Exception:
            return False
