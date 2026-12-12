import json
import re
import sys
import tomllib
from pathlib import Path

from PIL import ExifTags, Image, ImageOps
from rich.progress import track

HERE = Path(__file__).resolve().parent
FRONT = HERE.parent / "front"
SRC = HERE / "gallery"
OUT = FRONT / "static/gallery"
MANIFEST = FRONT / "src/lib/generated/gallery.json"

FRAME = 0.025
PREVIEW = 2560
AVIF = {"quality": 90, "subsampling": "4:4:4"}
JPEG = {"quality": 95, "subsampling": 0}
TITLE = re.compile(r"<dc:title>\s*<rdf:Alt>\s*<rdf:li[^>]*>([^<]+)</rdf:li>")
SLUG = re.compile(r"[a-z0-9-]+")


def fail(message):
    sys.exit(f"gallery: {message}")


def number(x):
    return f"{round(float(x), 1):g}"


def shutter(seconds):
    return f"{number(seconds)}s" if seconds >= 1 else f"1/{int(1 / seconds + 0.5)}"


def read_meta(src, image):
    title = TITLE.search(image.info.get("xmp", b"").decode())
    title = title and title[1].strip()
    if not title or not SLUG.fullmatch(title):
        fail(f'{src.name}: set a darktable title like "ducks" (a-z, 0-9, -)')

    exif = image.getexif()
    tags = {
        ExifTags.TAGS.get(k, k): v.strip() if isinstance(v, str) else v
        for k, v in [*exif.items(), *exif.get_ifd(ExifTags.IFD.Exif).items()]
    }

    created = tags.get("DateTimeOriginal")
    if not created:
        fail(f"{src.name}: no capture date, export it with exif data")
    day, time = created.split(" ")
    aperture, exposure = tags.get("FNumber"), tags.get("ExposureTime")
    iso = tags.get("ISOSpeedRatings")
    meta = {
        "title": title,
        "time": time,
        "camera": tags.get("Model"),
        "lens": tags.get("LensModel"),
        "aperture": aperture and f"f/{number(aperture)}",
        "shutter": exposure and shutter(float(exposure)),
        "iso": iso and int(iso),
    }
    return day.replace(":", "-"), {k: v for k, v in meta.items() if v}


def build(image, files):
    """The framed photo at full size, then scaled down for the gallery."""
    framed = ImageOps.expand(
        image.convert("RGB"), round(FRAME * min(image.size)), fill="white"
    )
    framed.save(files["full"], **AVIF)
    preview = ImageOps.contain(framed, (PREVIEW, PREVIEW * 4), Image.Resampling.LANCZOS)
    preview.save(files["preview"], **AVIF)
    preview.save(files["fallback"], **JPEG)


def rows(photos):
    """Handwritten rows from layout.toml; the rest get a row each, all newest first."""
    layout = tomllib.loads((SRC / "layout.toml").read_text()).get("rows", [])
    row_of = {id: ids for ids in layout for id in ids}
    placed, out = set(), []
    for id in photos:
        if id not in placed:
            row = [photos[i] for i in row_of.get(id, [id]) if i in photos]
            placed.update(p["id"] for p in row)
            out.append(row)
    return out


def main():
    force = "--force" in sys.argv
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    photos, built = {}, 0

    for src in track(sorted(SRC.glob("*.avif")), description="gallery"):
        with Image.open(src) as image:
            date, meta = read_meta(src, image)
            id = f"{date}-{meta['title']}"
            if id in photos:
                fail(f"{src.name}: id {id} is already used")
            files = {
                "full": OUT / f"{id}.avif",
                "preview": OUT / f"{id}-{PREVIEW}.avif",
                "fallback": OUT / f"{id}-{PREVIEW}.jpg",
            }
            stale = force or any(
                not f.exists() or f.stat().st_mtime < src.stat().st_mtime
                for f in files.values()
            )
            if stale:
                build(image, files)
                built += 1

        with Image.open(files["full"]) as full:
            width, height = full.size
        photos[id] = {
            "id": id,
            "date": date,
            "width": width,
            "height": height,
            "preview": f"/gallery/{files['preview'].name}",
            "fallback": f"/gallery/{files['fallback'].name}",
            "full": f"/gallery/{files['full'].name}",
            "meta": meta,
        }
    print(f"gallery: {built} built, {len(photos) - built} up to date")

    expected = {
        Path(p[k]).name
        for p in photos.values()
        for k in ("full", "preview", "fallback")
    }
    for file in OUT.iterdir():
        if file.name not in expected:
            print(f"gallery: removing {file.name}")
            file.unlink()

    newest = sorted(
        photos.values(), key=lambda p: (p["date"], p["meta"]["time"]), reverse=True
    )
    manifest = rows({p["id"]: p for p in newest})
    MANIFEST.write_text(json.dumps(manifest, indent="\t", ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
