import logging
from datetime import datetime, timezone
from typing import List

from sqlalchemy import select

from database.db import get_session
from database.models import Alert, User

logger = logging.getLogger(__name__)


class AlertService:
    async def set_alert(self, telegram_id: int, symbol: str, target_price: float) -> Alert:
        async with get_session() as session:
            result = await session.execute(select(User).where(User.telegram_id == telegram_id))
            user = result.scalar_one_or_none()
            if not user:
                raise ValueError(f"User {telegram_id} not found")

            alert = Alert(user_id=user.id, symbol=symbol.upper(), target_price=target_price)
            session.add(alert)
            await session.flush()
            await session.refresh(alert)

        logger.info("Alert created: user=%s %s @ %s", telegram_id, symbol, target_price)
        return alert

    async def mark_triggered(self, alert_id: int) -> None:
        async with get_session() as session:
            alert = await session.get(Alert, alert_id)
            if alert:
                alert.triggered = True
                alert.triggered_at = datetime.now(timezone.utc)

    async def get_user_alerts(self, telegram_id: int) -> List[Alert]:
        async with get_session() as session:
            stmt = (
                select(Alert)
                .join(User)
                .where(User.telegram_id == telegram_id, Alert.triggered.is_(False))
                .order_by(Alert.created_at.desc())
            )
            result = await session.execute(stmt)
            return list(result.scalars().all())

    async def get_pending_alerts(self) -> List[tuple[Alert, int]]:
        async with get_session() as session:
            stmt = (
                select(Alert, User.telegram_id)
                .join(User, Alert.user_id == User.id)
                .where(Alert.triggered.is_(False))
            )
            result = await session.execute(stmt)
            return [(row[0], row[1]) for row in result.all()]

    async def delete_alert(self, alert_id: int, telegram_id: int) -> bool:
        async with get_session() as session:
            stmt = (
                select(Alert)
                .join(User)
                .where(Alert.id == alert_id, User.telegram_id == telegram_id)
            )
            result = await session.execute(stmt)
            alert = result.scalar_one_or_none()
            if not alert:
                return False
            await session.delete(alert)
        return True
