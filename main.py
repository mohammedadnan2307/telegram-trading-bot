import asyncio
import logging
import sys

import uvicorn
from fastapi import FastAPI

from api.routes import router as api_router
from bot.app import create_bot
from config.settings import get_settings


def configure_logging() -> None:
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
        stream=sys.stdout,
    )
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("apscheduler").setLevel(logging.WARNING)


def create_api() -> FastAPI:
    app = FastAPI(
        title="Trading Signal Bot API",
        version="1.0.0",
        docs_url="/docs",
    )
    app.include_router(api_router)
    return app


async def main() -> None:
    configure_logging()

    bot, dp = await create_bot()

    server = uvicorn.Server(
        uvicorn.Config(
            app=create_api(),
            host="0.0.0.0",
            port=8000,
            log_level=get_settings().log_level.lower(),
            loop="none",
        )
    )

    await asyncio.gather(
        dp.start_polling(bot, allowed_updates=["message", "callback_query"]),
        server.serve(),
    )


if __name__ == "__main__":
    asyncio.run(main())
