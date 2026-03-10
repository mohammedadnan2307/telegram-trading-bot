import logging
from typing import Optional

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from config.settings import get_settings
from services.redis_service import RedisService

logger = logging.getLogger(__name__)

SYMBOL_TO_ID: dict[str, str] = {
    "BTC": "bitcoin",
    "ETH": "ethereum",
    "BNB": "binancecoin",
    "SOL": "solana",
    "XRP": "ripple",
    "ADA": "cardano",
    "DOGE": "dogecoin",
    "AVAX": "avalanche-2",
    "DOT": "polkadot",
    "MATIC": "matic-network",
    "LINK": "chainlink",
    "LTC": "litecoin",
    "UNI": "uniswap",
    "ATOM": "cosmos",
    "TRX": "tron",
}


class CryptoService:
    def __init__(self, redis: RedisService) -> None:
        self._redis = redis
        self._settings = get_settings()
        self._http = httpx.AsyncClient(
            base_url=self._settings.coingecko_base_url,
            timeout=10.0,
            headers={"accept": "application/json"},
        )

    async def close(self) -> None:
        await self._http.aclose()

    def resolve_symbol(self, symbol: str) -> Optional[str]:
        return SYMBOL_TO_ID.get(symbol.upper())

    async def get_price(self, symbol: str) -> Optional[float]:
        symbol = symbol.upper()
        coin_id = self.resolve_symbol(symbol)
        if not coin_id:
            return None

        cache_key = f"price:{coin_id}"
        cached = await self._redis.get(cache_key)
        if cached:
            return float(cached)

        price = await self._fetch_price(coin_id)
        if price is not None:
            await self._redis.set(cache_key, str(price), ttl=self._settings.price_cache_ttl_seconds)
        return price

    async def get_prices_bulk(self, symbols: list[str]) -> dict[str, Optional[float]]:
        result: dict[str, Optional[float]] = {}
        ids_to_fetch: list[tuple[str, str]] = []

        for sym in symbols:
            sym = sym.upper()
            coin_id = self.resolve_symbol(sym)
            if not coin_id:
                result[sym] = None
                continue
            cached = await self._redis.get(f"price:{coin_id}")
            if cached:
                result[sym] = float(cached)
            else:
                ids_to_fetch.append((sym, coin_id))

        if ids_to_fetch:
            ids_str = ",".join(cid for _, cid in ids_to_fetch)
            prices = await self._fetch_prices_batch(ids_str)
            for sym, coin_id in ids_to_fetch:
                price = prices.get(coin_id)
                result[sym] = price
                if price is not None:
                    await self._redis.set(
                        f"price:{coin_id}", str(price), ttl=self._settings.price_cache_ttl_seconds
                    )

        return result

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def _fetch_price(self, coin_id: str) -> Optional[float]:
        params = {"ids": coin_id, "vs_currencies": "usd"}
        if self._settings.coingecko_api_key:
            params["x_cg_pro_api_key"] = self._settings.coingecko_api_key
        resp = await self._http.get("/simple/price", params=params)
        resp.raise_for_status()
        return resp.json().get(coin_id, {}).get("usd")

    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=8))
    async def _fetch_prices_batch(self, ids_str: str) -> dict[str, float]:
        params = {"ids": ids_str, "vs_currencies": "usd"}
        if self._settings.coingecko_api_key:
            params["x_cg_pro_api_key"] = self._settings.coingecko_api_key
        resp = await self._http.get("/simple/price", params=params)
        resp.raise_for_status()
        return {cid: info["usd"] for cid, info in resp.json().items() if "usd" in info}
