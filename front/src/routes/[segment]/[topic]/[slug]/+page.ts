import { error } from '@sveltejs/kit';
import { posts } from '#lib/posts.ts';

export function entries() {
	return posts.map(({ segment, topic, slug }) => ({ segment, topic, slug }));
}

export function load({ params }) {
	const post = posts.find(
		(p) => p.segment === params.segment && p.topic === params.topic && p.slug === params.slug
	);
	if (!post) error(404, 'Post not found');
	return { post };
}
