import { mkdir, readdir, rm, stat, writeFile } from 'node:fs/promises';
import path from 'node:path';
import exifr from 'exifr';
import sharp, { type Metadata } from 'sharp';

const SRC = 'src/lib/gallery';
const OUT = 'static/gallery';
const MANIFEST = 'src/lib/generated/gallery.json';
const WIDTHS = [2560, 3840];
const RIM = 0.03;
const rimOf = (width: number, height: number) => Math.round(RIM * Math.min(width, height));

async function framed(src: string) {
	const { data, info } = await sharp(src)
		.pipelineColourspace('rgb16')
		.toColourspace('rgb16')
		.raw({ depth: 'ushort' })
		.toBuffer({ resolveWithObject: true });
	const { width: w, height: h, channels } = info;
	const rim = rimOf(w, h);
	const width = w + 2 * rim;
	const height = h + 2 * rim;
	const pixels = new Uint16Array(data.buffer, data.byteOffset, data.length / 2);
	const canvas = new Uint16Array(width * height * channels).fill(0xffff);
	for (let y = 0; y < h; y++) {
		const row = pixels.subarray(y * w * channels, (y + 1) * w * channels);
		canvas.set(row, ((y + rim) * width + rim) * channels);
	}
	const raw = { width, height, channels, depth: 'ushort' } as const;
	return () => sharp(canvas, { raw });
}

function shutter(seconds: number): string {
	return seconds >= 1 ? `${+seconds.toFixed(1)}s` : `1/${Math.round(1 / seconds)}`;
}

// the darktable title names the photo (and its url), so exports keep camera filenames
const TITLE = /<dc:title>\s*<rdf:Alt>\s*<rdf:li[^>]*>([^<]+)<\/rdf:li>/;
const SLUG = /^[a-z0-9-]+$/;

// sharp extracts the EXIF block; exifr's own AVIF reader chokes on it
async function readTags(file: string, { exif: raw, xmp }: Metadata) {
	const title = xmp?.toString().match(TITLE)?.[1].trim();
	if (!title || !SLUG.test(title))
		throw new Error(`${file}: set a darktable title like "ducks" (a-z, 0-9, -)`);
	if (raw?.toString('latin1', 0, 6) === 'Exif\0\0') raw = raw.subarray(6);
	const exif = raw
		? await exifr.parse(raw, {
				// only these reach the site; everything else in the file is dropped
				pick: [
					'CreateDate',
					'OffsetTime',
					'Model',
					'LensModel',
					'FocalLength',
					'FocalLengthIn35mmFormat',
					'FNumber',
					'ExposureTime',
					'ISO'
				],
				// keep "2026:09:27 14:16:57" as written, so no timezone can shift the day
				reviveValues: false
			})
		: undefined;
	if (!exif?.CreateDate) throw new Error(`${file}: no CreateDate in EXIF, export with exif data`);
	const { CreateDate, OffsetTime, Model, LensModel, FocalLength, FocalLengthIn35mmFormat } = exif;
	const { FNumber, ExposureTime, ISO } = exif;
	const [day, time] = CreateDate.split(' ');
	const meta = Object.fromEntries(
		Object.entries({
			title,
			time,
			offset: OffsetTime,
			camera: Model,
			lens: LensModel,
			focalLength: FocalLength && `${+FocalLength.toFixed(1)}mm`,
			focalLength35: FocalLengthIn35mmFormat && `${FocalLengthIn35mmFormat}mm`,
			aperture: FNumber && `f/${+FNumber.toFixed(1)}`,
			shutter: ExposureTime && shutter(ExposureTime),
			iso: ISO
		}).filter(([, value]) => value)
	);
	return { date: day.replaceAll(':', '-'), title, meta };
}

async function mtime(file: string): Promise<number> {
	return (await stat(file).catch(() => null))?.mtimeMs ?? 0;
}

await mkdir(OUT, { recursive: true });
await mkdir(path.dirname(MANIFEST), { recursive: true });

const photos = [];
const expected = new Set<string>();
const sourceOf = new Map<string, string>();

for (const file of (await readdir(SRC)).filter((f) => f.endsWith('.avif')).sort()) {
	const src = path.join(SRC, file);
	const info = await sharp(src).metadata();
	const rim = rimOf(info.width, info.height);
	const width = info.width + 2 * rim;
	const height = info.height + 2 * rim;
	const { date, title, meta } = await readTags(src, info);
	const id = `${date}-${title}`;
	if (sourceOf.has(id)) throw new Error(`${src}: id ${id} is already used by ${sourceOf.get(id)}`);
	sourceOf.set(id, src);
	const original = `${id}.avif`;
	const widths = [...WIDTHS.filter((w) => w < width), Math.min(width, WIDTHS.at(-1)!)];
	const unique = [...new Set(widths)];

	const outputs = [original, ...unique.flatMap((w) => [`${id}-${w}.avif`, `${id}-${w}.jpg`])];
	outputs.forEach((f) => expected.add(f));

	// this script counts as a source too: a new RIM rebuilds everything
	const srcTime = Math.max(await mtime(src), await mtime(import.meta.filename));
	const stale = (await Promise.all(outputs.map((f) => mtime(path.join(OUT, f))))).some(
		(t) => t < srcTime
	);

	if (stale) {
		console.log(`gallery: building ${id}`);
		// sharp writes no metadata unless asked, so EXIF and XMP stay behind
		const frame = await framed(src);
		await frame()
			.toColourspace('rgb16')
			.avif({ lossless: true, bitdepth: 12 })
			.toFile(path.join(OUT, original));
		for (const w of unique) {
			const resized = frame().resize({ width: w }).toColourspace('srgb');
			await resized
				.clone()
				.avif({ quality: 90, effort: 6 })
				.toFile(path.join(OUT, `${id}-${w}.avif`));
			await resized
				.clone()
				.jpeg({ quality: 95, mozjpeg: true, chromaSubsampling: '4:4:4' })
				.toFile(path.join(OUT, `${id}-${w}.jpg`));
		}
	}

	const srcset = (ext: string) => unique.map((w) => `/gallery/${id}-${w}.${ext} ${w}w`).join(', ');

	photos.push({
		id,
		date,
		width,
		height,
		avif: srcset('avif'),
		jpg: srcset('jpg'),
		fallback: `/gallery/${id}-${unique.at(-1)}.jpg`,
		large: `/gallery/${id}-${unique.at(-1)}.avif`,
		original: `/gallery/${original}`,
		originalBytes: (await stat(path.join(OUT, original))).size,
		meta
	});
}

// newest shot first
photos.sort((a, b) => `${b.date} ${b.meta.time}`.localeCompare(`${a.date} ${a.meta.time}`));

for (const f of await readdir(OUT)) {
	if (!expected.has(f)) {
		console.log(`gallery: removing ${f}`);
		await rm(path.join(OUT, f));
	}
}

await writeFile(MANIFEST, JSON.stringify(photos, null, '\t') + '\n');
