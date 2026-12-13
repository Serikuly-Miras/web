import { parse } from './markdown.ts';

// Posts are markdown files at static/posts/<segment>/<topic>/<slug>.md.
// The home page shows segments in this order.
export const segments = ['yap', 'notes'];

// Underline colour for each topic's first letter on the home page; a topic left out gets none.
export const accents: Record<string, string> = {
	hardware: '#7fb069', // circuit-board green
	postgres: '#6b9bd1', // elephant blue
	darkroom: '#d9625b' // safelight red
};

const files = import.meta.glob<string>('/static/posts/*/*/*.md', {
	query: '?raw',
	import: 'default',
	eager: true
});

export const posts = Object.entries(files).map(([path, source]) => {
	const [segment, topic, slug] = path.slice('/static/posts/'.length, -'.md'.length).split('/');
	if (!segments.includes(segment)) throw new Error(`${path}: unknown segment`);
	try {
		return { segment, topic, slug, ...parse(source) };
	} catch (e) {
		throw new Error(`${path}: ${(e as Error).message}`);
	}
});

export type Post = (typeof posts)[number];

export const href = (p: Post) => `/${p.segment}/${p.topic}/${p.slug}`;

// Oldest first, like a log.
export const byDate = (a: Post, b: Post) => a.date.localeCompare(b.date);
