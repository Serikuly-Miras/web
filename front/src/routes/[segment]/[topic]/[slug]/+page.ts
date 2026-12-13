import { error } from '@sveltejs/kit';
import { posts } from '#lib/posts.ts';
import type { EntryGenerator, PageLoad } from './$types';

export const entries: EntryGenerator = () =>
	posts.map(({ segment, topic, slug }) => ({ segment, topic, slug }));

export const load: PageLoad = ({ params }) => {
	const post = posts.find(
		(p) => p.segment === params.segment && p.topic === params.topic && p.slug === params.slug
	);
	if (!post) error(404);
	return { post };
};
