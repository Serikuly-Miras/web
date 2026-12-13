<script lang="ts">
	import { render } from '#lib/markdown.ts';
	import { byDate, href, posts, segments, topics } from '#lib/posts.ts';
	import intro from '/static/home.md?raw';
</script>

<svelte:head>
	<title>home | s-miras</title>
</svelte:head>

<article>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- built from our own markdown, text is escaped -->
	{@html render(intro)}
</article>

{#each segments as segment (segment)}
	{@const inSegment = posts.filter((p) => p.segment === segment).sort(byDate)}
	<section>
		<h2>{segment}</h2>
		{#each topics as topic (topic)}
			{@const inTopic = inSegment.filter((p) => p.topic === topic)}
			{#if inTopic.length}
				<h3>{topic}</h3>
				<ul>
					{#each inTopic as post (post.slug)}
						<li><small>{post.date}</small> <a href={href(post)}>{post.title}</a></li>
					{/each}
				</ul>
			{/if}
		{/each}
	</section>
{/each}
