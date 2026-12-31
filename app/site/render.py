from app.site.pages import load_pages
from app.site.photos import load_photos
from app.site.templates import template


def render_site():
    """Render every page, returns {url: html}"""
    photos = load_photos()
    pages = load_pages(photos)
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
