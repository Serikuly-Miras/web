import photos from './gallery.ts';
import { escape, parse, type Image } from './markdown.ts';

// Every markdown file is a page: content/<path>.md is served at /<path>, and home.md at /.
// Files at content/<segment>/<topic>/<slug>.md are posts: they need a date and the home page lists them.
// The home page shows segments in this order.
export const segments = ['yap', 'notes'];

// Underline colour for each topic's first letter on the home page; a topic left out gets none.
export const accents: Record<string, string> = {
	hardware: '#7fb069', // circuit-board green
	postgres: '#6b9bd1', // elephant blue
	darkroom: '#d9625b' // safelight red
};

// `![alt](id)`: the id is a photo from the generated gallery
const figure: Image = (alt, id) => {
	const photo = photos.find((p) => p.id === id);
	if (!photo) throw new Error(`no photo ${id}`);
	return (
		`<figure style="--ratio: ${photo.width / photo.height}">` +
		`<a href="/photos/${photo.id}" target="_blank" rel="noopener"><picture>` +
		`<source type="image/avif" srcset="${photo.preview}" />` +
		`<img src="${photo.fallback}" width="${photo.width}" height="${photo.height}" ` +
		`loading="lazy" decoding="async" alt="${escape(alt)}" />` +
		`</picture></a></figure>`
	);
};

const files = import.meta.glob<string>('/content/**/*.md', {
	query: '?raw',
	import: 'default',
	eager: true
});

const all = Object.entries(files).map(([file, source]) => {
	const path = file.slice('/content/'.length, -'.md'.length);
	try {
		return { path, ...parse(source, figure) };
	} catch (e) {
		throw new Error(`${file}: ${(e as Error).message}`);
	}
});

export const home = all.find((p) => p.path === 'home')!;
export const pages = all.filter((p) => p !== home);

// Oldest first, like a log.
export const posts = pages
	.filter((p) => p.date || segments.includes(p.path.split('/')[0]))
	.map(({ path, title, date }) => {
		const [segment, topic, slug, ...rest] = path.split('/');
		if (!segments.includes(segment) || !slug || rest.length)
			throw new Error(`${path}.md: posts go in <segment>/<topic>/<slug>.md`);
		if (!date) throw new Error(`${path}.md: post needs date: YYYY-MM-DD`);
		return { href: `/${path}`, segment, topic, title, date };
	})
	.sort((a, b) => a.date.localeCompare(b.date));
