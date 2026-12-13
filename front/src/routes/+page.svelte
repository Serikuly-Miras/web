<script lang="ts">
	import { render } from '#lib/markdown.ts';
	import { accents, byDate, href, posts, segments } from '#lib/posts.ts';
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
	<section>
		<h2>{segment}</h2>
		<ul>
			{#each posts.filter((p) => p.segment === segment).sort(byDate) as post (href(post))}
				<li>
					<small>
						{post.date}
						<span class="initial" style:text-decoration-color={accents[post.topic]}>
							{post.topic[0]}
						</span>{post.topic.slice(1)} |
					</small>
					<a href={href(post)}>{post.title}</a>
				</li>
			{/each}
		</ul>
	</section>
{/each}

<style>
	ul {
		list-style: none;
	}

	.initial {
		text-decoration: underline 2px transparent;
		text-underline-offset: 4px;
	}
</style>
