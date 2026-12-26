import manifest from '#lib/generated/gallery.json';

type Meta = {
	title: string;
	time?: string;
	camera?: string;
	lens?: string;
	aperture?: string;
	shutter?: string;
	iso?: number;
};

export type Photo = (typeof manifest)[number] & { meta: Meta };

// newest first; rows on the photos page come from content/photos.md
export default manifest as Photo[];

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
