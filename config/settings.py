from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    telegram_bot_token: str
    admin_user_ids: List[int] = []

    postgres_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/tradingbot"
    redis_url: str = "redis://localhost:6379/0"

    coingecko_base_url: str = "https://api.coingecko.com/api/v3"
    coingecko_api_key: str = ""

    rate_limit_requests: int = 10
    rate_limit_window: int = 60

    alert_check_interval_seconds: int = 60
    price_cache_ttl_seconds: int = 30

    log_level: str = "INFO"
    environment: str = "production"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache()
def get_settings() -> Settings:
    return Settings()
