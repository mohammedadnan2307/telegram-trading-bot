from .admin_commands import router as admin_router
from .user_commands import router as user_router

__all__ = ["user_router", "admin_router"]
