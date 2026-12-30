from fastapi import APIRouter

from adapters.api.routes.user import auth, payments, profile, users

router = APIRouter()
router.include_router(auth.router, prefix="/users")
router.include_router(profile.router, prefix="/users")
router.include_router(payments.router, prefix="/users")
router.include_router(users.router, prefix="/users")

__all__ = ["router"]
