from fastapi import APIRouter

from wanger_architect.users.routes import router as auth_router

router = APIRouter()
router.include_router(auth_router)
