import logging
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from pydantic import BaseModel, Field

from config.settings import get_settings
from database.models import Signal
from services.signal_service import SignalService
from services.user_service import UserService

logger = logging.getLogger(__name__)
router = APIRouter()

API_KEY_HEADER = APIKeyHeader(name="X-Admin-Key", auto_error=False)


def _require_admin_key(api_key: str = Security(API_KEY_HEADER)) -> str:
    settings = get_settings()
    expected = str(settings.admin_user_ids[0]) if settings.admin_user_ids else None
    if not expected or api_key != expected:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid admin key.")
    return api_key


class SignalOut(BaseModel):
    id: int
    symbol: str
    direction: str
    entry_price: float
    take_profit: float
    stop_loss: float
    notes: Optional[str] = None
    is_active: bool
    created_at: str

    @classmethod
    def from_model(cls, s: Signal) -> "SignalOut":
        return cls(
            id=s.id,
            symbol=s.symbol,
            direction=s.direction,
            entry_price=s.entry_price,
            take_profit=s.take_profit,
            stop_loss=s.stop_loss,
            notes=s.notes,
            is_active=s.is_active,
            created_at=s.created_at.isoformat(),
        )


class CreateSignalIn(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=16)
    direction: str = Field(..., pattern="^(BUY|SELL)$")
    entry_price: float = Field(..., gt=0)
    take_profit: float = Field(..., gt=0)
    stop_loss: float = Field(..., gt=0)
    notes: Optional[str] = None


class StatsOut(BaseModel):
    total_users: int
    active_users: int
    active_signals: int


@router.get("/health", tags=["system"])
async def health_check() -> dict:
    return {"status": "ok"}


@router.get("/api/signals", response_model=List[SignalOut], tags=["signals"])
async def list_signals(limit: int = 10, _: str = Depends(_require_admin_key)) -> List[SignalOut]:
    signals = await SignalService().get_latest_signals(limit=limit)
    return [SignalOut.from_model(s) for s in signals]


@router.post("/api/signals", response_model=SignalOut, status_code=201, tags=["signals"])
async def create_signal(payload: CreateSignalIn, _: str = Depends(_require_admin_key)) -> SignalOut:
    signal = await SignalService().add_signal(
        symbol=payload.symbol,
        direction=payload.direction,
        entry_price=payload.entry_price,
        take_profit=payload.take_profit,
        stop_loss=payload.stop_loss,
        notes=payload.notes,
    )
    return SignalOut.from_model(signal)


@router.get("/api/stats", response_model=StatsOut, tags=["admin"])
async def get_stats(_: str = Depends(_require_admin_key)) -> StatsOut:
    user_service = UserService()
    total = await user_service.get_user_count()
    active = await user_service.get_all_active_telegram_ids()
    signals = await SignalService().get_latest_signals(limit=100)
    return StatsOut(total_users=total, active_users=len(active), active_signals=len(signals))
