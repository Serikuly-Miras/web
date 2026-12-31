import json

from app.config import GALLERY


def load_photos():
    photos = json.loads((GALLERY / "gallery.json").read_text())
    for photo in photos:
        for size in ("full", "preview", "fallback"):
            if not (GALLERY / photo[size].removeprefix("/gallery/")).is_file():
                raise ValueError(
                    f"missing {photo[size]}, run gallery.py in toolbox/gallery"
                )
    return {photo["id"]: photo for photo in photos}
