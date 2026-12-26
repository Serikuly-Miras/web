<script lang="ts">
	let { data } = $props();
</script>

<svelte:head>
	<title>{data.page.title} | s-miras</title>
</svelte:head>

<article>
	<h2>{data.page.title}</h2>
	{#if data.page.date}
		<p><small>{data.page.date}</small></p>
	{/if}
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- built from our own markdown, text is escaped -->
	{@html data.page.html}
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

	article :global(figure a) {
		display: block;
	}

	article :global(figure img) {
		display: block;
		width: 100%;
		height: auto;
	}
</style>
