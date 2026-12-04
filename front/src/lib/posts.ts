// every post, by segment; a post lives at src/routes/<segment>/<slug>/+page.svelte
export const segments = ['yap', 'notes', 'lab'] as const;

export type Segment = (typeof segments)[number];

export const posts: { segment: Segment; slug: string; title: string; date: string }[] = [
	{ segment: 'yap', slug: 'spade-asic', title: 'Spade to silicon', date: '2026-10-18' }
];
