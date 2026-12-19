<script lang="ts">
	import { details } from '#lib/gallery.ts';

	let { data } = $props();
	let photo = $derived(data.photo);
	let filename = $derived(photo.full.split('/').pop()!);
</script>

<svelte:head>
	<title>{photo.meta.title} | s-miras</title>
</svelte:head>

<div class="viewer">
	<!-- the browser's own image view zooms to actual size -->
	<a class="photo" href={photo.full} title="full size">
		<picture>
			<source type="image/avif" srcset={photo.full} />
			<img src={photo.fallback} width={photo.width} height={photo.height} alt={photo.meta.title} />
		</picture>
	</a>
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
		background: var(--bg);
		display: flex;
		flex-direction: column;
	}

	.photo {
		flex: 1;
		min-height: 0;
		display: flex;
		align-items: center;
		justify-content: center;
		cursor: zoom-in;
	}

	img {
		max-width: 100%;
		max-height: 100%;
		width: auto;
		height: auto;
	}

	picture {
		display: contents;
	}

	.info {
		margin: 0;
		padding: 0.5rem 1rem;
		text-align: center;
	}
</style>
