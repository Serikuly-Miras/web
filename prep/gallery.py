import json
import re
import sys
import tomllib
from pathlib import Path

from PIL import ExifTags, Image, ImageOps
from rich.progress import track

HERE = Path(__file__).resolve().parent
CONFIG = tomllib.loads((HERE / "gallery.toml").read_text())

EXPORTS_DIR = HERE / CONFIG["source"]["darktable_exports_dir"]
PHOTOS_DIR = HERE / CONFIG["site"]["photos_dir"]
PHOTOS_URL = CONFIG["site"]["photos_url"]
MANIFEST_FILE = HERE / CONFIG["site"]["manifest_file"]
FRAME_SHARE = CONFIG["images"]["frame_share_of_short_side"]
PREVIEW_WIDTH = CONFIG["images"]["preview_width_px"]
AVIF_OPTIONS = CONFIG["images"]["avif_options"]
JPEG_OPTIONS = CONFIG["images"]["jpeg_options"]
EXIF_ALIASES = CONFIG.get("exif_aliases", {})
SHARED_ROWS = CONFIG.get("layout", {}).get("shared_rows", [])

XMP_TITLE = re.compile(r"<dc:title>\s*<rdf:Alt>\s*<rdf:li[^>]*>([^<]+)</rdf:li>")
URL_SAFE = re.compile(r"[a-z0-9-]+")


def fail(message):
    sys.exit(f"gallery: {message}")


def one_decimal(x):
    return f"{round(float(x), 1):g}"


def format_shutter(seconds):
    return f"{one_decimal(seconds)}s" if seconds >= 1 else f"1/{int(1 / seconds + 0.5)}"


def read_meta(export, image):
    title = XMP_TITLE.search(image.info.get("xmp", b"").decode())
    title = title and title[1].strip()
    if not title or not URL_SAFE.fullmatch(title):
        fail(f'{export.name}: set a darktable title like "ducks" (a-z, 0-9, -)')

    exif = image.getexif()
    tags = {
        ExifTags.TAGS.get(k, k): v.strip() if isinstance(v, str) else v
        for k, v in [*exif.items(), *exif.get_ifd(ExifTags.IFD.Exif).items()]
    }

    created = tags.get("DateTimeOriginal")
    if not created:
        fail(f"{export.name}: no capture date, export it with exif data")
    day, time = created.split(" ")
    camera, lens = tags.get("Model"), tags.get("LensModel")
    aperture, exposure = tags.get("FNumber"), tags.get("ExposureTime")
    iso = tags.get("ISOSpeedRatings")
    meta = {
        "title": title,
        "time": time,
        "camera": EXIF_ALIASES.get(camera, camera),
        "lens": EXIF_ALIASES.get(lens, lens),
        "aperture": aperture and f"f/{one_decimal(aperture)}",
        "shutter": exposure and format_shutter(float(exposure)),
        "iso": iso and int(iso),
    }
    return day.replace(":", "-"), {k: v for k, v in meta.items() if v}


def write_images(image, files):
    """The framed photo at full size, then scaled down for the gallery."""
    framed = ImageOps.expand(
        image.convert("RGB"), round(FRAME_SHARE * min(image.size)), fill="white"
    )
    framed.save(files["full"], **AVIF_OPTIONS)
    preview = ImageOps.contain(
        framed, (PREVIEW_WIDTH, PREVIEW_WIDTH * 4), Image.Resampling.LANCZOS
    )
    preview.save(files["preview"], **AVIF_OPTIONS)
    preview.save(files["fallback"], **JPEG_OPTIONS)


def group_rows(photos):
    """Shared rows from gallery.toml; the rest get a row each, all newest first."""
    row_of = {id: ids for ids in SHARED_ROWS for id in ids}
    placed, out = set(), []
    for id in photos:
        if id not in placed:
            row = [photos[i] for i in row_of.get(id, [id]) if i in photos]
            placed.update(p["id"] for p in row)
            out.append(row)
    return out


def main():
    force = "--force" in sys.argv
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_FILE.parent.mkdir(parents=True, exist_ok=True)
    photos, built = {}, 0

    for export in track(sorted(EXPORTS_DIR.glob("*.avif")), description="gallery"):
        with Image.open(export) as image:
            date, meta = read_meta(export, image)
            id = f"{date}-{meta['title']}"
            if id in photos:
                fail(f"{export.name}: id {id} is already used")
            files = {
                "full": PHOTOS_DIR / f"{id}.avif",
                "preview": PHOTOS_DIR / f"{id}-{PREVIEW_WIDTH}.avif",
                "fallback": PHOTOS_DIR / f"{id}-{PREVIEW_WIDTH}.jpg",
            }
            stale = force or any(
                not f.exists() or f.stat().st_mtime < export.stat().st_mtime
                for f in files.values()
            )
            if stale:
                write_images(image, files)
                built += 1

        with Image.open(files["full"]) as full:
            width, height = full.size
        photos[id] = {
            "id": id,
            "date": date,
            "width": width,
            "height": height,
            "preview": f"{PHOTOS_URL}/{files['preview'].name}",
            "fallback": f"{PHOTOS_URL}/{files['fallback'].name}",
            "full": f"{PHOTOS_URL}/{files['full'].name}",
            "meta": meta,
        }
    print(f"gallery: {built} built, {len(photos) - built} up to date")

    expected = {
        Path(p[k]).name
        for p in photos.values()
        for k in ("full", "preview", "fallback")
    }
    for file in PHOTOS_DIR.iterdir():
        if file.name not in expected:
            print(f"gallery: removing {file.name}")
            file.unlink()

    newest = sorted(
        photos.values(), key=lambda p: (p["date"], p["meta"]["time"]), reverse=True
    )
    manifest = group_rows({p["id"]: p for p in newest})
    MANIFEST_FILE.write_text(
        json.dumps(manifest, indent="\t", ensure_ascii=False) + "\n"
    )


if __name__ == "__main__":
    main()
