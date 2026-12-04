<script lang="ts">
	import { reveal, rows } from '../../lib/gallery.ts';
</script>

<svelte:head>
	<title>photos | s-miras</title>
</svelte:head>

<article>
	<h2>Photos</h2>
	{#each rows() as row (row[0].id)}
		{@const sizes = `(min-width: 640px) ${Math.ceil(608 / row.length)}px, ${Math.ceil(100 / row.length)}vw`}
		<div class="row">
			{#each row as photo (photo.id)}
				<figure style:--ratio={photo.width / photo.height}>
					<a href="/photos/{photo.id}" target="_blank" rel="noopener">
						<picture>
							<source type="image/avif" srcset={photo.avif} {sizes} />
							<img
								{@attach reveal}
								src={photo.fallback}
								srcset={photo.jpg}
								{sizes}
								width={photo.width}
								height={photo.height}
								loading="lazy"
								decoding="async"
								alt={photo.meta.title}
							/>
						</picture>
					</a>
					<!-- dev only: the id, for writing src/lib/gallery/layout.toml -->
					{#if import.meta.env.DEV}
						<figcaption><small>{photo.id}</small></figcaption>
					{/if}
				</figure>
			{/each}
		</div>
	{/each}
</article>

<style>
	article {
		--rim: 0.375rem;
	}

	.row {
		display: flex;
		gap: 0.5rem;
	}

	/* the rim sits in the basis, the rest grows by aspect ratio: crops in a row share one height */
	figure {
		flex: var(--ratio) 1 calc(2 * var(--rim));
		margin: 0 0 0.5rem;
		min-width: 0;
	}

	/* alone in a row: fixed height; ones too wide for that shrink to the column */
	figure:only-child {
		flex: none;
		width: min(100%, calc(24rem * var(--ratio) + 2 * var(--rim)));
	}

	/* the white print rim, one width on every photo; part of the photo, not the theme */
	a {
		display: block;
		padding: var(--rim);
		background: #fff;
	}

	:global(:root.light) a {
		outline: 1px solid var(--fg-muted);
		outline-offset: -1px;
	}

	img {
		display: block;
		width: 100%;
		height: auto;
	}

	img:global(.loading) {
		visibility: hidden;
	}

	/* no white box flashing in before the photo arrives */
	a:has(img:global(.loading)) {
		background: none;
	}

	figcaption {
		margin-top: 0.5rem;
	}
</style>
