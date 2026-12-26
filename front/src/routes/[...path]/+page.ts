import { error } from '@sveltejs/kit';
import { pages } from '#lib/pages.ts';

export function entries() {
	return pages.map(({ path }) => ({ path }));
}

export function load({ params }) {
	const page = pages.find((p) => p.path === params.path);
	if (!page) error(404, 'Page not found');
	return { page };
}
