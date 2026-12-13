<script lang="ts">
	let { data } = $props();
</script>

<svelte:head>
	<title>{data.post.title} | s-miras</title>
</svelte:head>

<article>
	<h2>{data.post.title}</h2>
	<p><small>{data.post.date}</small></p>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- built from our own markdown, text is escaped -->
	{@html data.post.html}
</article>
