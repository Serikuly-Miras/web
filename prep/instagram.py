import shutil
import sys
from functools import partial

from gallery import CONFIG, EXPORTS_DIR, HERE, JPEG_OPTIONS, fail, read_meta
from PIL import Image, ImageCms, ImageDraw, ImageFilter, ImageFont
from rich.progress import track

SETTINGS = CONFIG["instagram"]
OUT_DIR = HERE / SETTINGS["out_dir"]
FRAME_SIZE = tuple(SETTINGS["size_px"])
POSTS = SETTINGS["posts"]
PANORAMA = SETTINGS["panorama"]
TAGS = SETTINGS["tags"]
SHARPEN = ImageFilter.UnsharpMask(**SETTINGS["unsharp_mask"])
CAPTION = SETTINGS["caption"]
SRGB = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


class Layout:
    """A slide drawn scale times the Instagram size. Every slide frames the same 4:5
    box: a border above and at the sides, the caption in the wider margin below. A 4:5
    photo fills the box; anything else sits at its top."""

    def __init__(self, scale=1):
        self.scale = scale
        self.size = width, height = [round(side * scale) for side in FRAME_SIZE]
        border = self.border = round(
            SETTINGS["frame_share_of_short_side"] * min(self.size)
        )
        inner = width - 2 * border
        self.box = (border, border, inner, round(inner * height / width))
        self.caption_y = (border + self.box[3] + height) / 2
        self.font = ImageFont.truetype(
            HERE / CAPTION["font"], round(CAPTION["size_px"] * scale)
        )
        self.line_height = sum(self.font.getmetrics())
        self.shrinks = []  # source pixels per slide pixel, for each photo pasted


INSTAGRAM = Layout()


def is_panorama(ratio):
    return PANORAMA["min_ratio"] <= ratio <= PANORAMA["max_ratio"]


def open_photo(path):
    with Image.open(path) as image:
        return image.convert("RGB")


def write(layout, canvas, text, y, right=False):
    """A line of text at height y, from the box's left edge, or up to its right one."""
    box = layout.box
    ImageDraw.Draw(canvas).text(
        (box[0] + box[2] if right else box[0], y),
        text,
        font=layout.font,
        fill=CAPTION["color"],
        anchor="rm" if right else "lm",
    )


def signed(layout, frames):
    for frame in frames:
        write(layout, frame, CAPTION["signature"], layout.caption_y, right=True)
    return frames


def blank(layout, size, caption=None):
    canvas = Image.new("RGB", size, "white")
    if caption:
        write(layout, canvas, caption, layout.caption_y)
    return canvas


def paste_into(layout, canvas, photo, box):
    """Fits the photo into box (x, y, width, height), centred across, at its top. A
    photo that would grow only by rounding goes in as it is, every pixel kept."""
    x, y, width, height = box
    scale = min(width / photo.width, height / photo.height)
    layout.shrinks.append(1 / scale)
    if not 1 <= scale < 1.005:
        size = (round(photo.width * scale), round(photo.height * scale))
        photo = photo.resize(size, Image.Resampling.LANCZOS)
        if layout.scale == 1:  # sharpen back what downscaling softened
            photo = photo.filter(SHARPEN)
    canvas.paste(photo, (x + (width - photo.width) // 2, y))


def single_frame(layout, photo, caption):
    canvas = blank(layout, layout.size, caption)
    paste_into(layout, canvas, photo, layout.box)
    return [canvas]


def panorama_slices(layout, photo, caption, count):
    """The photo across count slices, framed at the top and outer sides of the strip
    they make. Each gets the caption, with a 1/3-style count on the line above."""
    (width, height), border = layout.size, layout.border
    strip = blank(layout, (count * width, height))
    box = (border, border, count * width - 2 * border, layout.box[3])
    paste_into(layout, strip, photo, box)
    slices = []
    for i in range(count):
        piece = strip.crop((i * width, 0, (i + 1) * width, height))
        write(layout, piece, f"{i + 1}/{count}", layout.caption_y - layout.line_height)
        write(layout, piece, caption, layout.caption_y)
        slices.append(piece)
    return slices


def cover(layout, name, rows):
    """The post's photos in rows from the top of the box, a border apart, each row's
    photos side by side in equal cells (None leaves one empty); its name under them."""
    box, border = layout.box, layout.border
    places, y = [], box[1]
    for row in rows:
        width = (box[2] - (len(row) - 1) * border) // len(row)
        height = round(max(width * p.height / p.width for p in row if p))
        for i, photo in enumerate(row):
            if photo:
                places.append(
                    (photo, (box[0] + i * (width + border), y, width, height))
                )
        y += height + border
    if y - border > box[1] + box[3]:
        fail(f"post {name}: its photos are too many for the cover, split it into two")
    canvas = blank(layout, layout.size, name)
    for photo, place in places:
        paste_into(layout, canvas, photo, place)
    return [canvas]


def post_parts(name, rows, photos, captions):
    """The post as parts that each draw their slides at a layout: the cover, then each
    photo in the cover's order with its caption, on a slide or across its slices."""
    parts = [
        partial(cover, name=name, rows=[[photos.get(id) for id in row] for row in rows])
    ]
    for id in post_ids(rows):
        args = {"photo": photos[id], "caption": captions[id]}
        photo = photos[id]
        if is_panorama(photo.width / photo.height):
            parts.append(partial(panorama_slices, **args, count=PANORAMA["slices"]))
        else:
            parts.append(partial(single_frame, **args))
    return parts


def render(part, full_res):
    """The part's slides for Instagram, and with full_res again, at the size where its
    sharpest photo goes in pixel for pixel."""
    layout = Layout()
    frames = signed(layout, part(layout))
    if not full_res:
        return frames, []
    big = Layout(max(layout.shrinks))
    return frames, signed(big, part(big))


def save(frames, folder, extension, **options):
    folder.mkdir()
    for i, frame in enumerate(frames, 1):
        frame.save(folder / f"{i:02}.{extension}", icc_profile=SRGB, **options)


def shot_info(date, meta):
    """The same line as under a photo on the site."""
    parts = [date, *(meta.get(k) for k in ("camera", "lens", "aperture", "shutter"))]
    parts.append(meta.get("iso") and f"ISO {meta['iso']}")
    return " · ".join(str(p) for p in parts if p)


def collect_tags(ratio, meta, untagged_gear):
    tags = list(PANORAMA["tags"]) if is_panorama(ratio) else []
    for kind in ("camera", "lens"):
        name = meta.get(kind)
        tags_by_name = TAGS.get(kind, {})
        if name and name not in tags_by_name:
            untagged_gear.add(f"{kind} {name!r}")
        tags += tags_by_name.get(name, [])
    return tags + TAGS.get("always", [])


def post_ids(rows):
    return [id for row in rows for id in row if id]


def check_posts(exports):
    """Fails on ids that are unknown or in two posts; returns the photos in no post."""
    listed = [id for rows in POSTS.values() for id in post_ids(rows)]
    for id in listed:
        if id not in exports:
            fail(f"no photo {id}")
    for id in set(listed):
        if listed.count(id) > 1:
            fail(f"{id} is in more than one post")
    return [id for id in exports if id not in listed]


def main():
    full_res = "--full-res" in sys.argv
    exports, captions, tags_by_id, untagged_gear = {}, {}, {}, set()
    for export in sorted(EXPORTS_DIR.glob("*.avif")):
        with Image.open(export) as image:
            date, meta = read_meta(export, image)
            ratio = image.width / image.height
        id = f"{date}-{meta['title']}"
        exports[id] = export
        captions[id] = shot_info(date, meta)
        tags_by_id[id] = collect_tags(ratio, meta, untagged_gear)
    unused = check_posts(exports)

    OUT_DIR.mkdir(exist_ok=True)
    for name, rows in track(POSTS.items(), description="instagram"):
        ids = post_ids(rows)
        for id in ids:
            line = f"{captions[id]}  {CAPTION['signature']}"
            if INSTAGRAM.font.getlength(line) > INSTAGRAM.box[2]:
                print(
                    f"instagram: {id}'s caption runs into the signature, shorten its gear"
                )
        photos = {id: open_photo(exports[id]) for id in ids}
        frames, full = [], []
        for part in post_parts(name, rows, photos, captions):
            small, big = render(part, full_res)
            frames += small
            full += big
        folder = OUT_DIR / name
        shutil.rmtree(folder, ignore_errors=True)
        save(frames, folder, "jpg", **JPEG_OPTIONS)
        if full:
            save(full, folder / "fullres", "tif", compression="tiff_lzw")
        tags = dict.fromkeys(tag for id in ids for tag in tags_by_id[id])
        (folder / "tags.txt").write_text(" ".join(tags) + "\n")

    for entry in OUT_DIR.iterdir():
        if entry.name not in POSTS:
            print(f"instagram: removing {entry.name}")
            shutil.rmtree(entry) if entry.is_dir() else entry.unlink()
    print(f"instagram: {len(POSTS)} posts written, a folder each in {OUT_DIR.name}/")
    for id in unused:
        print(f"instagram: {id} is in no post, add it under [instagram.posts]")
    for gear in sorted(untagged_gear):
        print(f"instagram: no tags for {gear}, add it under [instagram.tags]")


if __name__ == "__main__":
    main()
