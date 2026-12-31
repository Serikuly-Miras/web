from fastapi import APIRouter

from app.api import hello

router = APIRouter(prefix="/api")
router.include_router(hello.router)
