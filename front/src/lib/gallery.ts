import manifest from '#lib/generated/gallery.json';

export type Meta = {
	title: string;
	time?: string;
	camera?: string;
	lens?: string;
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
		meta.aperture,
		meta.shutter,
		meta.iso && `ISO ${meta.iso}`
	]
		.filter(Boolean)
		.join(' · ');
}
