from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import api, site
from app.config import GALLERY


def create_app():
    app = FastAPI(openapi_url=None)
    # Rendered once at startup, so a broken page stops the app instead of a request
    app.state.site = site.render_site()

    app.mount("/gallery", StaticFiles(directory=GALLERY))
    app.include_router(api.router)
    # Matches everything, keep it last
    app.include_router(site.router)
    return app


app = create_app()
