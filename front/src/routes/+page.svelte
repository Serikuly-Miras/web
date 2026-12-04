<script lang="ts">
	import { posts, segments } from '../lib/posts.ts';
</script>

<svelte:head>
	<title>home | s-miras</title>
</svelte:head>

<article>
	<h2>Hello!</h2>
	<p>I'm Serikuly Miras, data platform engineer.</p>
</article>

{#each segments as segment (segment)}
	<section>
		<h2>{segment}</h2>
		{#each posts
			.filter((p) => p.segment === segment)
			.sort((a, b) => b.date.localeCompare(a.date)) as post (post.slug)}
			<p>
				<small>{post.date}</small>
				<a href="/{post.segment}/{post.slug}">{post.title}</a>
			</p>
		{:else}
			<p><small>nothing yet</small></p>
		{/each}
	</section>
{/each}
