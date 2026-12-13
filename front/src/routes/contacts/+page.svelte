<script lang="ts">
	import { render } from '#lib/markdown.ts';
	import source from '/static/contacts.md?raw';
</script>

<svelte:head>
	<title>contacts | s-miras</title>
</svelte:head>

<article>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- built from our own markdown, text is escaped -->
	{@html render(source)}
</article>
