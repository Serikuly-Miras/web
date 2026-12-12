from gallery import CONFIG, EXPORTS_DIR, HERE, read_meta
from PIL import Image, ImageDraw, ImageFilter, ImageOps
from rich.progress import track

SETTINGS = CONFIG["instagram"]
OUT_DIR = HERE / SETTINGS["out_dir"]
FRAME_SIZE = tuple(SETTINGS["size_px"])
BORDER = round(SETTINGS["frame_share_of_short_side"] * min(FRAME_SIZE))
SPLIT_WIDER_THAN = SETTINGS["split_wider_than"]
SLICE_COUNTS = SETTINGS["split_into_frames"]
SHARPEN = ImageFilter.UnsharpMask(**SETTINGS["unsharp_mask"])
JPEG_OPTIONS = SETTINGS["jpeg_options"]
TAGS = SETTINGS.get("tags", {})
TAGS_FILE = OUT_DIR / TAGS.get("file", "tags.txt")


def has_frame_ratio(photo):
    return abs(photo.width / photo.height - FRAME_SIZE[0] / FRAME_SIZE[1]) < 0.01


def is_panorama(photo):
    return photo.width / photo.height > SPLIT_WIDER_THAN


def sharpen_onto_canvas(photo, canvas_size, photo_size, black_outside_border=False):
    if photo.size != photo_size:
        photo = photo.resize(photo_size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", canvas_size, "black" if black_outside_border else "white")
    x = (canvas_size[0] - photo_size[0]) // 2
    y = (canvas_size[1] - photo_size[1]) // 2
    if black_outside_border:
        ImageDraw.Draw(canvas).rectangle(
            (
                x - BORDER,
                y - BORDER,
                x + photo_size[0] + BORDER - 1,
                y + photo_size[1] + BORDER - 1,
            ),
            fill="white",
        )
    canvas.paste(photo.filter(SHARPEN), (x, y))
    return canvas


def single_frame(photo, black_outside_border=False):
    inner = (FRAME_SIZE[0] - 2 * BORDER, FRAME_SIZE[1] - 2 * BORDER)
    photo_size = photo.size
    if photo.width > inner[0] or photo.height > inner[1]:
        photo_size = ImageOps.contain(photo, inner).size
    return sharpen_onto_canvas(photo, FRAME_SIZE, photo_size, black_outside_border)


def photo_size_on_strip(ratio, slice_count):
    width = slice_count * FRAME_SIZE[0] - 2 * BORDER
    height = min(round(width / ratio), FRAME_SIZE[1] - 2 * BORDER)
    return round(height * ratio), height


def tallest_slice_count(ratio):
    return max(SLICE_COUNTS, key=lambda n: (photo_size_on_strip(ratio, n)[1], -n))


def panorama_slices(photo):
    ratio = photo.width / photo.height
    slice_count = tallest_slice_count(ratio)
    strip = sharpen_onto_canvas(
        photo,
        (slice_count * FRAME_SIZE[0], FRAME_SIZE[1]),
        photo_size_on_strip(ratio, slice_count),
        black_outside_border=True,
    )
    return [
        strip.crop((i * FRAME_SIZE[0], 0, (i + 1) * FRAME_SIZE[0], FRAME_SIZE[1]))
        for i in range(slice_count)
    ]


def frames_by_filename(id, photo):
    if has_frame_ratio(photo):
        return {f"{id}.jpg": single_frame(photo)}
    if is_panorama(photo):
        frames = [
            single_frame(photo, black_outside_border=True),
            *panorama_slices(photo),
        ]
        return {f"{id}-{i}.jpg": frame for i, frame in enumerate(frames)}
    return {}


def collect_tags(photo, meta, untagged_gear):
    ratio = photo.width / photo.height
    tags = [
        tag
        for rule in TAGS.get("ratios", [])
        if rule["min"] <= ratio <= rule["max"]
        for tag in rule["tags"]
    ]
    for kind in ("camera", "lens"):
        name = meta.get(kind)
        tags_by_name = TAGS.get(kind, {})
        if name and name not in tags_by_name:
            untagged_gear.add(f"{kind} {name!r}")
        tags += tags_by_name.get(name, [])
    tags += TAGS.get("always", [])
    return list(dict.fromkeys(tags))


def remove_files_except(kept_names):
    for file in OUT_DIR.iterdir():
        if file.name not in kept_names:
            print(f"instagram: removing {file.name}")
            file.unlink()


def write_tags_file(tags_by_id):
    TAGS_FILE.write_text(
        "".join(
            f"{id}: {' '.join(tags)}\n"
            for id, tags in sorted(tags_by_id.items(), reverse=True)
        )
    )


def main():
    OUT_DIR.mkdir(exist_ok=True)
    tags_by_id, untagged_gear, skipped_ids = {}, set(), []
    written_names = {TAGS_FILE.name}

    for export in track(sorted(EXPORTS_DIR.glob("*.avif")), description="instagram"):
        with Image.open(export) as image:
            date, meta = read_meta(export, image)
            photo = image.convert("RGB")
        id = f"{date}-{meta['title']}"
        tags_by_id[id] = collect_tags(photo, meta, untagged_gear)

        frames = frames_by_filename(id, photo)
        if not frames:
            skipped_ids.append(id)
        for name, frame in frames.items():
            frame.save(OUT_DIR / name, **JPEG_OPTIONS)
        written_names.update(frames)

    remove_files_except(written_names)
    write_tags_file(tags_by_id)

    print(
        f"instagram: {len(written_names) - 1} frames written, tags in {TAGS_FILE.name}"
    )
    for id in skipped_ids:
        print(
            f"instagram: skipped {id}, neither 4:5 nor wider than {SPLIT_WIDER_THAN}:1"
        )
    for gear in sorted(untagged_gear):
        print(f"instagram: no tags for {gear}, add it under [instagram.tags]")


if __name__ == "__main__":
    main()
