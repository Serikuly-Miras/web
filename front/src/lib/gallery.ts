import type { Attachment } from 'svelte/attachments';
import manifest from '#lib/generated/gallery.json';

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

export type Photo = (typeof manifest)[number][number] & { meta: Meta };

export const rows = manifest as Photo[][];

export default rows.flat();

export function details(photo: Photo): string {
	const { meta } = photo;
	return [
		photo.date,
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
