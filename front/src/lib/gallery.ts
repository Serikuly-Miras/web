import type { Attachment } from 'svelte/attachments';
import photos from '#lib/generated/gallery.json';
import layout from './gallery/layout.txt?raw';

export type Meta = {
	title: string;
	time?: string;
	offset?: string;
	camera?: string;
	lens?: string;
	focalLength?: string;
	focalLength35?: string;
	aperture?: string;
	shutter?: string;
	iso?: number;
};

export type Photo = (typeof photos)[number] & { meta: Meta };

export default photos as Photo[];

// handwritten rows from layout.txt, in photo order (newest first)
export function rows(): Photo[][] {
	const byId = new Map((photos as Photo[]).map((p) => [p.id, p]));
	const rowOf = new Map<string, string[]>();
	for (const line of layout.split('\n')) {
		const ids = line.replace(/#.*/, '').split(/\s+/).filter(Boolean);
		for (const id of ids) rowOf.set(id, ids);
	}
	const placed = new Set<string>();
	const out: Photo[][] = [];
	for (const photo of photos as Photo[]) {
		if (placed.has(photo.id)) continue;
		const row = (rowOf.get(photo.id) ?? [photo.id]).flatMap((id) => byId.get(id) ?? []);
		for (const p of row) placed.add(p.id);
		out.push(row);
	}
	return out;
}

export function details(photo: Photo): string {
	const { meta } = photo;
	return [
		[photo.date, meta.time, meta.offset].filter(Boolean).join(' '),
		meta.camera,
		meta.lens,
		meta.focalLength35 ? `${meta.focalLength} (${meta.focalLength35} eq.)` : meta.focalLength,
		meta.aperture,
		meta.shutter,
		meta.iso && `ISO ${meta.iso}`,
		`${((photo.width * photo.height) / 1_000_000).toFixed(1)} MP`
	]
		.filter(Boolean)
		.join(' · ');
}

export function megabytes(bytes: number): string {
	return `${(bytes / 1_000_000).toFixed(1)} MB`;
}

// hidden (.loading) until loaded; markup may set the class itself to hide from first paint
export const reveal: Attachment<HTMLImageElement> = (img) => {
	const show = () => img.classList.remove('loading');
	if (img.complete) return show();
	img.classList.add('loading');
	img.addEventListener('load', show);
	img.addEventListener('error', show);
	return () => {
		img.removeEventListener('load', show);
		img.removeEventListener('error', show);
	};
};
