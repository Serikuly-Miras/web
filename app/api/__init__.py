from fastapi import APIRouter, Depends

from app.api import docs, hello
from app.auth import require_login

public = APIRouter()
public.include_router(hello.router)

secured = APIRouter(dependencies=[Depends(require_login)])
secured.include_router(docs.router)

router = APIRouter(prefix="/api")
router.include_router(public)
router.include_router(secured)
