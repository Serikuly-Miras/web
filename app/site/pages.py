import re

from markdown import markdown

from app.config import CONTENT
from app.site.templates import template

PAGE = re.compile(
    r"(?:---\ndate: (\d{4}-\d{2}-\d{2})\n---\n\s*)?# ([^\n]+)(.*)", re.DOTALL
)
IMAGE = re.compile(r"!\[(.*?)\]\((\S+?)\)")
IMAGE_ROW = re.compile(rf"^{IMAGE.pattern}(?:\n{IMAGE.pattern})*$", re.MULTILINE)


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


def load_pages(photos):
    return [load_page(file, photos) for file in sorted(CONTENT.rglob("*.md"))]
