"""Renders the darktable edits in gallery/ into front/static/gallery and writes
front/src/lib/generated/gallery.json: rows of photos, newest first, grouped by layout.toml.

uv run gallery.py [--force]
"""

import base64
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import tomllib
import zlib
from pathlib import Path

import exifread
from PIL import Image
from rich.progress import Progress, SpinnerColumn, TextColumn, TimeElapsedColumn

HERE = Path(__file__).resolve().parent
FRONT = HERE.parent / "front"
SRC = HERE / "gallery"
OUT = FRONT / "static/gallery"
MANIFEST = FRONT / "src/lib/generated/gallery.json"
CACHE = HERE / ".gallery-cache.json"
DARKTABLE = (
    os.environ.get("DARKTABLE_CLI")
    or shutil.which("darktable-cli")
    or "/Applications/darktable.app/Contents/MacOS/darktable-cli"
)

PREVIEW = 2560
AVIF = {
    "compression_type": 1,
    "bpp": 10,
    "quality": 90,
    "tiling": "TRUE",
    "color_mode": "FALSE",
}
# name: file suffix, darktable format, width (0 is full size), format settings
OUTPUTS = {
    "full": (".avif", "avif", 0, AVIF),
    "preview": (f"-{PREVIEW}.avif", "avif", PREVIEW, AVIF),
    "fallback": (f"-{PREVIEW}.jpg", "jpeg", PREVIEW, {"quality": 95, "subsample": 1}),
}


def frame_params(size=0.05, color=(1.0, 1.0, 1.0)):
    """darktable's framing (borders) module params, modversion 4, packed as darktable stores them."""
    p = bytearray(120)
    struct.pack_into("<3ff", p, 0, *color, -1)  # colour, aspect: constant border
    struct.pack_into("<ff", p, 40, size, 0.5)  # border size, horizontal position
    struct.pack_into("<f", p, 68, 0.5)  # vertical position
    struct.pack_into("<f", p, 96, 0.5)  # frame line offset (no line drawn)
    # max border size (pre-4.6 setting that basis replaces), basis: shortest side
    struct.pack_into("<ii", p, 112, 1, 3)
    return "gz04" + base64.b64encode(zlib.compress(p, 9)).decode()


FRAME_STEP = f'''<rdf:li
      darktable:num="{{num}}"
      darktable:operation="borders"
      darktable:enabled="1"
      darktable:modversion="4"
      darktable:params="{frame_params()}"
      darktable:multi_name="site frame"
      darktable:multi_name_hand_edited="1"
      darktable:multi_priority="0"
      darktable:blendop_version="15"
      darktable:blendop_params="gz11eJxjYIAACQYYOOHEgAZY0QWAgBGLGANDgz0Ej1Q+dcF/IADRAGpyHQU="/>'''

# the darktable title names the photo (and its url), so sources keep camera filenames
TITLE = re.compile(r"<dc:title>\s*<rdf:Alt>\s*<rdf:li[^>]*>([^<]+)</rdf:li>")
SLUG = re.compile(r"[a-z0-9-]+")
DATE = re.compile(r'exif:DateTimeOriginal="([^".]+)')
HISTORY = re.compile(
    r"(<darktable:history>\s*<rdf:Seq>)(.*?)(\s*</rdf:Seq>\s*</darktable:history>)",
    re.S,
)
HISTORY_END = re.compile(r'darktable:history_end="(\d+)"')
STEP = re.compile(r"<rdf:li\b.*?/>", re.S)
STEP_NUM = re.compile(r'darktable:num="(\d+)"')
# what the pixels depend on: ratings, tags, titles and timestamps don't cause a rerender
EDIT = re.compile(
    r'darktable:(?:history_end|iop_order_version|iop_order_list)="[^"]*"'
    r"|<darktable:(?:masks_)?history>.*?</darktable:(?:masks_)?history>",
    re.S,
)


def fail(message):
    sys.exit(f"gallery: {message}")


def framed(xmp, name):
    """The sidecar with the frame as its last step; undone steps (past history_end) are dropped."""
    history, end = HISTORY.search(xmp), HISTORY_END.search(xmp)
    if not history or not end:
        fail(f"{name}: no darktable history, edit it first")
    steps = [
        s for s in STEP.findall(history[2]) if int(STEP_NUM.search(s)[1]) < int(end[1])
    ]
    steps.append(FRAME_STEP.format(num=len(steps)))
    body = "\n     " + "\n     ".join(steps)
    xmp = xmp[: history.start(2)] + body + xmp[history.end(2) :]
    return HISTORY_END.sub(f'darktable:history_end="{len(steps)}"', xmp, count=1)


def number(x):
    return f"{round(float(x), 1):g}"


def shutter(seconds):
    return f"{number(seconds)}s" if seconds >= 1 else f"1/{int(1 / seconds + 0.5)}"


def read_meta(raw, xmp):
    title = TITLE.search(xmp)
    title = title and title[1].strip()
    if not title or not SLUG.fullmatch(title):
        fail(f'{raw.name}: set a darktable title like "ducks" (a-z, 0-9, -)')
    with raw.open("rb") as f:
        tags = exifread.process_file(f, details=False)

    def tag(name):
        value = tags.get(f"EXIF {name}") or tags.get(f"Image {name}")
        if value is None:
            return None
        return (
            value.values[0] if isinstance(value.values, list) else value.values.strip()
        )

    # a date fixed in darktable lives in the sidecar and wins over the camera's
    created = DATE.search(xmp)
    created = created[1] if created else tag("DateTimeOriginal")
    if not created:
        fail(f"{raw.name}: no capture date in the raw or the sidecar")
    day, time = created.split(" ")
    focal, focal35 = tag("FocalLength"), tag("FocalLengthIn35mmFilm")
    aperture, exposure, iso = (
        tag("FNumber"),
        tag("ExposureTime"),
        tag("ISOSpeedRatings"),
    )
    meta = {
        "title": title,
        "time": time,
        "offset": tag("OffsetTime"),
        "camera": tag("Model"),
        "lens": tag("LensModel"),
        "focalLength": focal and f"{number(focal)}mm",
        "focalLength35": focal35 and f"{focal35}mm",
        "aperture": aperture and f"f/{number(aperture)}",
        "shutter": exposure and shutter(exposure),
        "iso": iso,
    }
    return day.replace(":", "-"), {k: v for k, v in meta.items() if v}


def render(raw, sidecar, output, dest, work):
    _, fmt, width, conf = output
    file = work / f"render.{'jpg' if fmt == 'jpeg' else fmt}"
    args = [DARKTABLE, raw, sidecar, file, "--width", str(width), "--height", "0"]
    args += ["--apply-custom-presets", "false", "--icc-type", "SRGB"]
    # darktable's own config, as the app's is locked while it's open and holds the user's presets
    args += ["--core", "--configdir", work / "config", "--disable-opencl"]
    for key, value in conf.items():
        args += ["--conf", f"plugins/imageio/format/{fmt}/{key}={value}"]
    result = subprocess.run(args, capture_output=True, text=True)
    # a failed export is only reported in the log, the exit code is still 0
    if result.returncode or not file.exists():
        fail(f"darktable-cli failed on {raw.name}:\n{result.stderr or result.stdout}")
    shutil.move(file, dest)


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
    cache = (
        {}
        if "--force" in sys.argv or not CACHE.exists()
        else json.loads(CACHE.read_text())
    )
    OUT.mkdir(parents=True, exist_ok=True)
    MANIFEST.parent.mkdir(parents=True, exist_ok=True)
    photos, keys = {}, {}
    sidecars = sorted(SRC.glob("*.xmp"))
    rendered = 0
    columns = SpinnerColumn(finished_text="✔"), TextColumn("{task.description}")

    with (
        Progress(*columns, TimeElapsedColumn()) as progress,
        tempfile.TemporaryDirectory(prefix="gallery-") as work,
    ):
        work = Path(work)
        overall = progress.add_task("gallery", total=len(sidecars))
        for i, sidecar in enumerate(sidecars, 1):
            progress.update(overall, description=f"gallery {i}/{len(sidecars)}")
            raw = sidecar.with_suffix("")
            if not raw.exists():
                fail(f"{sidecar.name}: no raw file next to it")
            xmp = sidecar.read_text()
            date, meta = read_meta(raw, xmp)
            id = f"{date}-{meta['title']}"
            if id in photos:
                fail(f"{raw.name}: id {id} is already used")
            files = {name: f"{id}{output[0]}" for name, output in OUTPUTS.items()}

            edit = json.dumps([EDIT.findall(xmp), FRAME_STEP, OUTPUTS])
            keys[raw.name] = hashlib.sha256(edit.encode()).hexdigest()
            stale = cache.get(raw.name) != keys[raw.name]
            if stale or not all((OUT / f).exists() for f in files.values()):
                # darktable reads a framed copy; the sidecar in SRC is never touched
                copy = work / sidecar.name
                copy.write_text(framed(xmp, sidecar.name))
                for name, output in OUTPUTS.items():
                    step = progress.add_task(f"  {id} {name}", total=1)
                    render(raw, copy, output, OUT / files[name], work)
                    progress.advance(step)
                cache[raw.name] = keys[raw.name]
                CACHE.write_text(json.dumps(cache, indent="\t") + "\n")
                rendered += 1

            full = OUT / files["full"]
            with Image.open(full) as image:
                width, height = image.size
            photos[id] = {
                "id": id,
                "date": date,
                "width": width,
                "height": height,
                # what the gallery shows; the photo page shows it too until the full one is in
                "preview": f"/gallery/{files['preview']}",
                "fallback": f"/gallery/{files['fallback']}",
                "full": f"/gallery/{files['full']}",
                "fullBytes": full.stat().st_size,
                "meta": meta,
            }
            progress.advance(overall)

        cached = len(photos) - rendered
        progress.update(
            overall, description=f"gallery: {rendered} rendered, {cached} cached"
        )

    # forget sources that are gone
    CACHE.write_text(json.dumps(keys, indent="\t") + "\n")

    expected = {Path(p[k]).name for p in photos.values() for k in OUTPUTS}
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
