import { parse } from './markdown.ts';

// Posts are markdown files at static/posts/<segment>/<topic>/<slug>.md; these arrays only set the order on the home page.
export const segments = ['yap', 'notes'] as const;

export const topics = ['hardware', 'postgres', 'photography'] as const;

const files = import.meta.glob<string>('/static/posts/*/*/*.md', {
	query: '?raw',
	import: 'default',
	eager: true
});

export const posts = Object.entries(files).map(([path, source]) => {
	const [segment, topic, slug] = path.slice('/static/posts/'.length, -'.md'.length).split('/');
	if (!(segments as readonly string[]).includes(segment))
		throw new Error(`${path}: unknown segment`);
	if (!(topics as readonly string[]).includes(topic)) throw new Error(`${path}: unknown topic`);
	try {
		return { segment, topic, slug, ...parse(source) };
	} catch (e) {
		throw new Error(`${path}: ${(e as Error).message}`);
	}
});

export type Post = (typeof posts)[number];

export const href = (p: Post) => `/${p.segment}/${p.topic}/${p.slug}`;

export const byDate = (a: Post, b: Post) => b.date.localeCompare(a.date);
