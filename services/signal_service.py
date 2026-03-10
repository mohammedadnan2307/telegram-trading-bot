import logging
from typing import List, Optional

from sqlalchemy import select

from database.db import get_session
from database.models import Signal

logger = logging.getLogger(__name__)


class SignalService:
    async def add_signal(
        self,
        symbol: str,
        direction: str,
        entry_price: float,
        take_profit: float,
        stop_loss: float,
        notes: Optional[str] = None,
    ) -> Signal:
        signal = Signal(
            symbol=symbol.upper(),
            direction=direction.upper(),
            entry_price=entry_price,
            take_profit=take_profit,
            stop_loss=stop_loss,
            notes=notes,
        )
        async with get_session() as session:
            session.add(signal)
            await session.flush()
            await session.refresh(signal)
        logger.info("Signal added: %s", signal)
        return signal

    async def get_latest_signals(self, limit: int = 5) -> List[Signal]:
        async with get_session() as session:
            stmt = (
                select(Signal)
                .where(Signal.is_active.is_(True))
                .order_by(Signal.created_at.desc())
                .limit(limit)
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def get_signals_by_symbol(self, symbol: str) -> List[Signal]:
        async with get_session() as session:
            stmt = (
                select(Signal)
                .where(Signal.symbol == symbol.upper(), Signal.is_active.is_(True))
                .order_by(Signal.created_at.desc())
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def deactivate_signal(self, signal_id: int) -> bool:
        async with get_session() as session:
            signal = await session.get(Signal, signal_id)
            if not signal:
                return False
            signal.is_active = False
        return True

    @staticmethod
    def format_signal(signal: Signal) -> str:
        emoji = "🟢" if signal.direction == "BUY" else "🔴"
        text = (
            f"{emoji} *{signal.symbol} — {signal.direction}*\n"
            f"━━━━━━━━━━━━━━━━━━━\n"
            f"📍 Entry:       `${signal.entry_price:,.2f}`\n"
            f"🎯 Take Profit: `${signal.take_profit:,.2f}`\n"
            f"🛑 Stop Loss:   `${signal.stop_loss:,.2f}`\n"
        )
        if signal.notes:
            text += f"📝 Notes: {signal.notes}\n"
        text += f"🕐 _{signal.created_at.strftime('%Y-%m-%d %H:%M UTC')}_"
        return text
