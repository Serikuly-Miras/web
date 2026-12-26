import json
import os
import re
import shutil
import sys
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined, TemplateError
from markdown import markdown

HERE = Path(__file__).resolve().parent
CONTENT, STATIC, BUILD = HERE / "content", HERE / "static", HERE / "build"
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


def write(url, name, **data):
    file = BUILD / url.strip("/") / "index.html"
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(template(name, url=url, **data))


def load_photos():
    photos = json.loads((STATIC / "gallery/gallery.json").read_text())
    for photo in photos:
        for size in ("full", "preview", "fallback"):
            if not (STATIC / photo[size].lstrip("/")).is_file():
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


def build():
    photos = load_photos()
    pages = [load_page(file, photos) for file in sorted(CONTENT.rglob("*.md"))]
    notes = [page for page in pages if page["url"].startswith("/notes/")]
    notes.sort(key=lambda note: note["date"])

    shutil.rmtree(BUILD, ignore_errors=True)
    shutil.copytree(
        STATIC, BUILD, copy_function=os.link, ignore=shutil.ignore_patterns(".DS_Store")
    )
    for page in pages:
        name = "home.html" if page["url"] == "/" else "page.html"
        write(page["url"], name, page=page, notes=notes)
    for id, photo in photos.items():
        write(f"/photos/{id}/", "photo.html", photo=photo)
    print(f"site: {len(pages) + len(photos)} pages")


if __name__ == "__main__":
    try:
        build()
    except (OSError, ValueError, TemplateError) as e:
        sys.exit(f"site: {e}")
