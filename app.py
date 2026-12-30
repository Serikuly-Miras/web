import json
import os
import re
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown import markdown

HERE = Path(__file__).resolve().parent
CONTENT, STATIC = HERE / "content", HERE / "static"
# The server keeps photos outside the app
GALLERY = Path(os.environ.get("GALLERY", STATIC / "gallery"))
TEMPLATES = Environment(
    loader=FileSystemLoader(HERE / "templates"),
    autoescape=True,
    undefined=StrictUndefined,
    trim_blocks=True,
)
PAGE = re.compile(
    r"(?:---\ndate: (\d{4}-\d{2}-\d{2})\n---\n\s*)?# ([^\n]+)(.*)", re.DOTALL
)
IMAGE = re.compile(r"!\[(.*?)\]\((\S+?)\)")
IMAGE_ROW = re.compile(rf"^{IMAGE.pattern}(?:\n{IMAGE.pattern})*$", re.MULTILINE)


def template(name, **data):
    return TEMPLATES.get_template(name).render(data)


def load_photos():
    photos = json.loads((GALLERY / "gallery.json").read_text())
    for photo in photos:
        for size in ("full", "preview", "fallback"):
            if not (GALLERY / photo[size].removeprefix("/gallery/")).is_file():
                raise ValueError(
                    f"missing {photo[size]}, run gallery.py in toolbox/gallery"
                )
    return {photo["id"]: photo for photo in photos}


def load_page(file, photos):
    path = file.relative_to(CONTENT).with_suffix("").as_posix()

    def figure(alt, id):
        if id not in photos:
            raise ValueError(f"{path}.md: no photo {id}")
        return template("figure.html", photo=photos[id], alt=alt)

    def row(match):
        figures = "".join(figure(*image) for image in IMAGE.findall(match[0]))
        return f'<div class="row">{figures}</div>'

    page = PAGE.fullmatch(file.read_text())
    if not page:
        raise ValueError(f"{path}.md: needs a # title, before it only a date: header")
    date, title, body = page.groups()
    if path.startswith("notes/") and not (date and path.count("/") == 2):
        raise ValueError(f"{path}.md: notes need a date and go in notes/<topic>/")
    html = markdown(
        IMAGE_ROW.sub(row, body),
        extensions=["tables", "fenced_code", "toc"],
        extension_configs={"toc": {"baselevel": 2}},
    )
    return {
        "url": "/" if path == "home" else f"/{path}/",
        "topic": file.parent.name,
        "title": title,
        "date": date,
        "html": html,
    }


def render_site():
    photos = load_photos()
    pages = [load_page(file, photos) for file in sorted(CONTENT.rglob("*.md"))]
    notes = [page for page in pages if page["url"].startswith("/notes/")]
    notes.sort(key=lambda note: note["date"])

    site = {}
    for page in pages:
        url = page["url"]
        name = "home.html" if url == "/" else "page.html"
        site[url] = template(name, url=url, page=page, notes=notes)
    for id, photo in photos.items():
        url = f"/photos/{id}/"
        site[url] = template("photo.html", url=url, photo=photo)
    return site


# Rendered once at startup, so a broken page stops the app instead of a request
SITE = render_site()
static = StaticFiles(directory=STATIC)
app = FastAPI(openapi_url=None)
app.mount("/gallery", StaticFiles(directory=GALLERY))


@app.get("/api/hello")
def hello():
    return {"message": "hello"}


# Matches everything, keep it last
@app.api_route("/{path:path}", methods=["GET", "HEAD"])
async def page_or_file(path: str, request: Request):
    url = f"/{path}"
    if url in SITE:
        return HTMLResponse(SITE[url])
    if f"{url}/" in SITE:
        return RedirectResponse(f"{url}/", status_code=308)
    return await static.get_response(path, request.scope)


if __name__ == "__main__":
    uvicorn.run("app:app", reload=True, reload_includes=["*.py", "*.md", "*.html"])
