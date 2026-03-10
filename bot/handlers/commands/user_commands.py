import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from services.alert_service import AlertService
from services.crypto_service import CryptoService
from services.signal_service import SignalService
from services.user_service import UserService

logger = logging.getLogger(__name__)
router = Router(name="user_commands")


@router.message(Command("start"))
async def cmd_start(message: Message, user_service: UserService) -> None:
    user, created = await user_service.get_or_create(
        telegram_id=message.from_user.id,
        username=message.from_user.username,
        first_name=message.from_user.first_name,
    )
    greeting = "🎉 Welcome" if created else "👋 Welcome back"
    name = message.from_user.first_name or "trader"

    await message.answer(
        f"{greeting}, *{name}*!\n\n"
        "I'm your *Crypto Trading Signal Bot* 🤖\n\n"
        "Use /help to see all available commands.",
        parse_mode="Markdown",
    )


@router.message(Command("help"))
async def cmd_help(message: Message) -> None:
    await message.answer(
        "📖 *Available Commands*\n"
        "━━━━━━━━━━━━━━━━━━━\n\n"
        "💰 *Price & Alerts*\n"
        "/price `<symbol>` — Current price\n"
        "/setalert `<symbol> <price>` — Set price alert\n"
        "/alerts — View your active alerts\n\n"
        "📊 *Signals*\n"
        "/signals — Latest trading signals\n\n"
        "ℹ️ *General*\n"
        "/start — Register / welcome\n"
        "/help — This menu\n",
        parse_mode="Markdown",
    )


@router.message(Command("price"))
async def cmd_price(message: Message, crypto_service: CryptoService) -> None:
    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        await message.answer("Usage: /price <symbol>\nExample: /price BTC")
        return

    symbol = parts[1].strip().upper()
    if not crypto_service.resolve_symbol(symbol):
        await message.answer(
            f"❌ Unknown symbol: *{symbol}*\n\n"
            "Supported: BTC, ETH, BNB, SOL, XRP, ADA, DOGE, AVAX, DOT, MATIC…",
            parse_mode="Markdown",
        )
        return

    price = await crypto_service.get_price(symbol)
    if price is None:
        await message.answer(f"⚠️ Could not retrieve price for {symbol}. Try again later.")
        return

    await message.answer(
        f"💵 *{symbol}/USD*\n"
        f"━━━━━━━━━━━━━\n"
        f"Price: `${price:,.2f}`",
        parse_mode="Markdown",
    )


@router.message(Command("setalert"))
async def cmd_setalert(message: Message, alert_service: AlertService, crypto_service: CryptoService) -> None:
    parts = message.text.split()
    if len(parts) != 3:
        await message.answer("Usage: /setalert <symbol> <price>\nExample: /setalert BTC 65000")
        return

    symbol = parts[1].upper()

    try:
        target_price = float(parts[2])
    except ValueError:
        await message.answer("❌ Price must be a number.")
        return

    if target_price <= 0:
        await message.answer("❌ Price must be greater than zero.")
        return

    if not crypto_service.resolve_symbol(symbol):
        await message.answer(f"❌ Unknown symbol: {symbol}")
        return

    try:
        await alert_service.set_alert(telegram_id=message.from_user.id, symbol=symbol, target_price=target_price)
        await message.answer(
            f"✅ *Alert set!*\n\n"
            f"Symbol: *{symbol}*\n"
            f"Target: `${target_price:,.2f}`\n\n"
            "You'll be notified when the price hits this level 🔔",
            parse_mode="Markdown",
        )
    except ValueError:
        await message.answer("❌ Could not set alert. Please send /start first.")


@router.message(Command("alerts"))
async def cmd_alerts(message: Message, alert_service: AlertService) -> None:
    alerts = await alert_service.get_user_alerts(telegram_id=message.from_user.id)

    if not alerts:
        await message.answer("📭 No active alerts.\n\nCreate one with /setalert BTC 65000")
        return

    lines = ["🔔 *Your Active Alerts*\n━━━━━━━━━━━━━━━━━━━"]
    for a in alerts:
        lines.append(f"• {a.symbol} @ `${a.target_price:,.2f}` (ID: {a.id})")

    await message.answer("\n".join(lines), parse_mode="Markdown")


@router.message(Command("signals"))
async def cmd_signals(message: Message, signal_service: SignalService) -> None:
    signals = await signal_service.get_latest_signals(limit=5)

    if not signals:
        await message.answer("📭 No active signals at the moment. Check back soon!")
        return

    header = "📊 *Latest Trading Signals*\n━━━━━━━━━━━━━━━━━━━\n\n"
    body = "\n\n".join(signal_service.format_signal(s) for s in signals)
    await message.answer(header + body, parse_mode="Markdown")
