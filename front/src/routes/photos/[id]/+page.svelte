<script lang="ts">
	import { details } from '#lib/gallery.ts';

	let { data } = $props();
	let photo = $derived(data.photo);
	let zoomed = $state(false);
	let filename = $derived(photo.full.split('/').pop()!);
</script>

<svelte:head>
	<title>{photo.meta.title} | s-miras</title>
</svelte:head>

<div class="viewer" class:zoomed>
	<button onclick={() => (zoomed = !zoomed)} title={zoomed ? 'fit to screen' : 'actual size'}>
		<picture>
			<source type="image/avif" srcset={photo.full} />
			<img src={photo.fallback} width={photo.width} height={photo.height} alt={photo.meta.title} />
		</picture>
	</button>
	<p class="info">
		<small>
			{details(photo)} ·
			<a href={photo.full} download={filename}>save</a> ·
			<a href="/photos">photos</a>
		</small>
	</p>
</div>

<style>
	.viewer {
		position: fixed;
		inset: 0;
		overflow: auto;
		background: var(--bg);
		display: flex;
		flex-direction: column;
	}

	button {
		flex: 1;
		min-height: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		background: none;
		border: none;
		padding: 0;
		cursor: zoom-in;
	}

	img {
		max-width: 100%;
		max-height: 100%;
		width: auto;
		height: auto;
	}

	/* the white rim is in the image: on the light theme a hairline keeps it off the page */
	:global(:root.light) img {
		outline: 1px solid var(--fg-muted);
		outline-offset: -1px;
	}

	picture {
		display: contents;
	}

	.zoomed button {
		flex: none;
		display: block;
		cursor: zoom-out;
	}

	/* actual size: every pixel, rim included */
	.zoomed img {
		max-width: none;
		max-height: none;
	}

	.info {
		margin: 0;
		padding: 0.5rem 1rem;
		text-align: center;
	}

	.zoomed .info {
		display: none;
	}
</style>
