<script lang="ts">
	import { accents, home, posts, segments } from '#lib/pages.ts';
</script>

<svelte:head>
	<title>home | s-miras</title>
</svelte:head>

<article>
	<h2>{home.title}</h2>
	<!-- eslint-disable-next-line svelte/no-at-html-tags -- built from our own markdown, text is escaped -->
	{@html home.html}
</article>

{#each segments as segment (segment)}
	<section>
		<h2>{segment}</h2>
		<ul>
			{#each posts.filter((p) => p.segment === segment) as post (post.href)}
				<li>
					<small>
						{post.date}
						<span class="initial" style:text-decoration-color={accents[post.topic]}>
							{post.topic[0]}
						</span>{post.topic.slice(1)} |
					</small>
					<a href={post.href}>{post.title}</a>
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
