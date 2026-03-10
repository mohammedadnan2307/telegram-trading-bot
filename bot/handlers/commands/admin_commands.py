import asyncio
import logging
from typing import List

from aiogram import Bot, Router
from aiogram.filters import Command
from aiogram.types import Message

from config.settings import get_settings
from services.signal_service import SignalService
from services.user_service import UserService

logger = logging.getLogger(__name__)
router = Router(name="admin_commands")


def _is_admin(telegram_id: int) -> bool:
    return telegram_id in get_settings().admin_user_ids


@router.message(Command("addsignal"))
async def cmd_add_signal(message: Message, signal_service: SignalService) -> None:
    if not _is_admin(message.from_user.id):
        return

    parts = message.text.split(maxsplit=6)
    if len(parts) < 6:
        await message.answer(
            "Usage: /addsignal <SYMBOL> <BUY|SELL> <entry> <take_profit> <stop_loss> [notes]\n"
            "Example: /addsignal BTC BUY 62000 65000 61000"
        )
        return

    symbol = parts[1].upper()
    direction = parts[2].upper()
    notes = parts[6] if len(parts) == 7 else None

    if direction not in ("BUY", "SELL"):
        await message.answer("❌ Direction must be BUY or SELL.")
        return

    try:
        entry, take_profit, stop_loss = float(parts[3]), float(parts[4]), float(parts[5])
    except ValueError:
        await message.answer("❌ Entry, take-profit, and stop-loss must be numbers.")
        return

    signal = await signal_service.add_signal(
        symbol=symbol,
        direction=direction,
        entry_price=entry,
        take_profit=take_profit,
        stop_loss=stop_loss,
        notes=notes,
    )
    await message.answer(
        f"✅ Signal added!\n\n{signal_service.format_signal(signal)}",
        parse_mode="Markdown",
    )


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, bot: Bot, user_service: UserService) -> None:
    if not _is_admin(message.from_user.id):
        return

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2 or not parts[1].strip():
        await message.answer("Usage: /broadcast <message>")
        return

    broadcast_text = parts[1].strip()
    user_ids: List[int] = await user_service.get_all_active_telegram_ids()

    if not user_ids:
        await message.answer("⚠️ No registered users.")
        return

    sent, failed = 0, 0
    status_msg = await message.answer(f"📤 Broadcasting to {len(user_ids)} users…")

    for uid in user_ids:
        try:
            await bot.send_message(
                chat_id=uid,
                text=f"📢 *Announcement*\n\n{broadcast_text}",
                parse_mode="Markdown",
            )
            sent += 1
        except Exception as exc:
            logger.warning("Broadcast failed for user %s: %s", uid, exc)
            failed += 1
        await asyncio.sleep(0.05)

    await status_msg.edit_text(f"✅ Broadcast complete\n\nSent: {sent} | Failed: {failed}")


@router.message(Command("stats"))
async def cmd_stats(message: Message, user_service: UserService) -> None:
    if not _is_admin(message.from_user.id):
        return

    total = await user_service.get_user_count()
    active = await user_service.get_all_active_telegram_ids()

    await message.answer(
        f"📊 *Bot Statistics*\n"
        f"━━━━━━━━━━━━━━━━━━━\n"
        f"👥 Total users:  `{total}`\n"
        f"✅ Active users: `{len(active)}`",
        parse_mode="Markdown",
    )
