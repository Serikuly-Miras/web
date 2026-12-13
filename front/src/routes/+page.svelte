<script lang="ts">
	import { byDate, href, posts, segments, topics, type Post } from '#lib/posts.ts';
</script>

<svelte:head>
	<title>home | s-miras</title>
</svelte:head>

<article>
	<h2>hello!</h2>
	<p>
		I'm Serikuly Miras, data platform engineer, occasionally larping as a photographer and embedded
		dev.
	</p>
</article>

{#snippet entry(post: Post)}
	<small>{post.date}</small>
	<a href={href(post)}>{post.title}</a>
{/snippet}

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
						<li>{@render entry(post)}</li>
					{/each}
				</ul>
			{/if}
		{/each}
		{#if !inSegment.length}
			<p><small>nothing yet</small></p>
		{/if}
	</section>
{/each}
