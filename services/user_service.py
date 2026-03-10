import logging
from typing import List, Optional

from sqlalchemy import select

from database.db import get_session
from database.models import User

logger = logging.getLogger(__name__)


class UserService:
    async def get_or_create(
        self,
        telegram_id: int,
        username: Optional[str] = None,
        first_name: Optional[str] = None,
    ) -> tuple[User, bool]:
        async with get_session() as session:
            result = await session.execute(select(User).where(User.telegram_id == telegram_id))
            user = result.scalar_one_or_none()

            if user:
                user.username = username
                user.first_name = first_name
                return user, False

            user = User(telegram_id=telegram_id, username=username, first_name=first_name)
            session.add(user)
            await session.flush()
            await session.refresh(user)
            logger.info("User registered: telegram_id=%s", telegram_id)
            return user, True

    async def get_all_active_telegram_ids(self) -> List[int]:
        async with get_session() as session:
            result = await session.execute(select(User.telegram_id).where(User.is_active.is_(True)))
            return [row[0] for row in result.all()]

    async def get_user_count(self) -> int:
        async with get_session() as session:
            result = await session.execute(select(User))
            return len(result.scalars().all())

    async def deactivate_user(self, telegram_id: int) -> None:
        async with get_session() as session:
            result = await session.execute(select(User).where(User.telegram_id == telegram_id))
            user = result.scalar_one_or_none()
            if user:
                user.is_active = False
