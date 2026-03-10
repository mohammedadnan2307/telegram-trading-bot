# Telegram Crypto Trading Signal Bot

A Telegram bot for crypto trading communities. Delivers real-time trading signals, live price lookups, and automated price alerts. Backed by a FastAPI admin API, PostgreSQL, and Redis.

---

## Features

| Category | Feature |
|---|---|
| **User Commands** | `/price`, `/setalert`, `/alerts`, `/signals`, `/start`, `/help` |
| **Admin Commands** | `/addsignal`, `/broadcast`, `/stats` |
| **Price Alerts** | Automatic notifications via APScheduler background jobs |
| **Caching** | Redis-backed CoinGecko responses (30s TTL) |
| **Rate Limiting** | Per-user sliding-window counter via Redis |
| **Admin API** | FastAPI REST endpoints for signals & statistics |
| **Persistence** | PostgreSQL with SQLAlchemy async ORM |
| **Deployment** | Docker Compose with health checks & non-root user |

---

## Tech Stack

| Layer | Technology |
|---|---|
| Bot Framework | [aiogram 3](https://docs.aiogram.dev/) |
| Web API | [FastAPI](https://fastapi.tiangolo.com/) + Uvicorn |
| Database | PostgreSQL 16 + SQLAlchemy 2 (async) |
| Cache / Rate Limiting | Redis 7 |
| Background Jobs | APScheduler 3 |
| HTTP Client | httpx + tenacity (retry) |
| Containers | Docker + Docker Compose |
| Config | pydantic-settings + .env |

---

## Quick Start (using Docker)

### 1. Clone the repository

```bash
git clone https://github.com/mohammedadnan2307/telegram-trading-bot.git
cd telegram-trading-bot
```

### 2. Configure environment

```bash
cp .env.example .env
```

Edit `.env` and fill in:

```env
TELEGRAM_BOT_TOKEN=your_bot_token_here
ADMIN_USER_IDS=[123456789]
```

> **Get your bot token:** Message [@BotFather](https://t.me/BotFather) on Telegram → `/newbot`
>
> **Get your Telegram ID:** Message [@userinfobot](https://t.me/userinfobot)

### 3. Start all services

```bash
docker-compose up --build
```

That's it. The bot is now live and polling Telegram. 🎉

### 4. Stop

```bash
docker-compose down
```

---

## Local Development (without Docker)

### Prerequisites

- Python 3.11+
- PostgreSQL 16
- Redis 7

### Setup

```bash
# Create virtualenv
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy and edit config
cp .env.example .env
# Edit POSTGRES_URL and REDIS_URL to point to local instances

# Run
python main.py
```

---

## Bot Commands

### User Commands

```
/start              Register and show welcome message
/help               Show available commands

/price BTC          Get current BTC price in USD
/price ETH          Get current ETH price in USD

/setalert BTC 65000 Set an alert when BTC reaches $65,000
/alerts             List your active price alerts

/signals            View the 5 latest trading signals
```

### Admin Commands

> Admin commands require your Telegram ID to be in `ADMIN_USER_IDS`.

```
/addsignal BTC BUY 62000 65000 61000
# Format: /addsignal <SYMBOL> <BUY|SELL> <entry> <take_profit> <stop_loss>

/broadcast Market update: BTC consolidating at key support
# Sends a message to ALL registered users

/stats
# Show user count and active signal count
```

---

## Admin REST API

Once running, the FastAPI dashboard is available at `http://localhost:8000/docs`.

All endpoints require the `X-Admin-Key` header.

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Liveness probe |
| `GET` | `/api/signals` | List active signals |
| `POST` | `/api/signals` | Create new signal |
| `GET` | `/api/stats` | User & signal statistics |

**Example:**

```bash
curl -H "X-Admin-Key: YOUR_ADMIN_ID" http://localhost:8000/api/signals
```

---

## Example Signal Output

```
🟢 BTC — BUY
━━━━━━━━━━━━━━━━━━━
📍 Entry:       $62,000.00
🎯 Take Profit: $65,000.00
🛑 Stop Loss:   $61,000.00
🕐 2024-01-15 14:30 UTC
```

---

## Price Alert Flow

```
User: /setalert BTC 65000
           │
           ▼
    Alert stored in PostgreSQL
           │
           ▼
    APScheduler runs every 60s
           │
           ▼
    CoinGecko price fetched (Redis-cached 30s)
           │
           ▼
    Price ≥ $65,000? → Telegram notification sent
                     → Alert marked triggered
```

---

## Configuration Reference

| Variable | Default | Description |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | *(required)* | Bot token from @BotFather |
| `ADMIN_USER_IDS` | `[]` | Comma-separated admin Telegram IDs |
| `POSTGRES_URL` | `postgresql+asyncpg://...` | Async PostgreSQL connection string |
| `REDIS_URL` | `redis://localhost:6379/0` | Redis connection string |
| `COINGECKO_API_KEY` | *(empty)* | Optional CoinGecko Pro API key |
| `RATE_LIMIT_REQUESTS` | `10` | Max requests per user per window |
| `RATE_LIMIT_WINDOW` | `60` | Rate limit window in seconds |
| `ALERT_CHECK_INTERVAL_SECONDS` | `60` | How often to check price alerts |
| `PRICE_CACHE_TTL_SECONDS` | `30` | Redis TTL for price cache entries |
| `LOG_LEVEL` | `INFO` | Logging level (DEBUG/INFO/WARNING/ERROR) |
| `ENVIRONMENT` | `production` | Enables SQL echo in development mode |

---

## 🧩 Supported Cryptocurrencies

BTC · ETH · BNB · SOL · XRP · ADA · DOGE · AVAX · DOT · MATIC · LINK · LTC · UNI · ATOM · TRX

> To add more, extend the `SYMBOL_TO_ID` dict in `services/crypto_service.py`.

---

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit: `git commit -m 'feat: add your feature'`
4. Push: `git push origin feature/your-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.
