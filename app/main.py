from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import api, site
from app.config import GALLERY

app = FastAPI(openapi_url=None)
app.state.site = site.render_site()

app.mount("/gallery", StaticFiles(directory=GALLERY))
app.include_router(api.router)
app.include_router(site.router)
