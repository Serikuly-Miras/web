<script lang="ts">
	import photos from '#lib/gallery.ts';
	import { render } from '#lib/markdown.ts';
	import source from '/static/photos.md?raw';

	const escape = (s: string) => s.replaceAll('&', '&amp;').replaceAll('"', '&quot;');

	// `![alt](id)` in photos.md: the id is a photo from the generated gallery
	function figure(alt: string, id: string) {
		const photo = photos.find((p) => p.id === id);
		if (!photo) throw new Error(`photos.md: no photo ${id}`);
		return (
			`<figure style="--ratio: ${photo.width / photo.height}">` +
			`<a href="/photos/${photo.id}" target="_blank" rel="noopener"><picture>` +
			`<source type="image/avif" srcset="${photo.preview}" />` +
			`<img src="${photo.fallback}" width="${photo.width}" height="${photo.height}" ` +
			`loading="lazy" decoding="async" alt="${escape(alt)}" />` +
			`</picture></a></figure>`
		);
	}
</script>

<svelte:head>
	<title>photos | s-miras</title>
</svelte:head>

<article>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- built from our own markdown, text is escaped -->
	{@html render(source, figure)}
</article>

<style>
	article :global(.row) {
		display: flex;
		gap: 0.5rem;
	}

	/* each grows by aspect ratio: photos in a row share one height */
	article :global(figure) {
		flex: var(--ratio) 1 0;
		margin: 0 0 0.5rem;
		min-width: 0;
	}

	/* alone in a row: fixed height; ones too wide for that shrink to the column */
	article :global(figure:only-child) {
		flex: none;
		width: min(100%, calc(24rem * var(--ratio)));
	}

	article :global(a) {
		display: block;
	}

	article :global(img) {
		display: block;
		width: 100%;
		height: auto;
	}
</style>
