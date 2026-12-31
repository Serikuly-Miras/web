from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import STATIC

router = APIRouter()
static = StaticFiles(directory=STATIC)


@router.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
async def page_or_file(path: str, request: Request):
    site = request.app.state.site
    url = f"/{path}"
    if url in site:
        return HTMLResponse(site[url])
    if f"{url}/" in site:
        return RedirectResponse(f"{url}/", status_code=308)
    return await static.get_response(path, request.scope)
