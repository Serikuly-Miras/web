<script lang="ts">
	import { page } from '$app/state';
	import favicon from '#lib/assets/favicon.svg';
	import '@fontsource/ibm-plex-mono/400.css';
	import '@fontsource/ibm-plex-mono/700.css';
	import '../app.css';

	let { children } = $props();

	const links = [
		{ href: '/', label: 'home' },
		{ href: '/photos', label: 'photos' },
		{ href: '/contacts', label: 'contacts' }
	];
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<nav>
	{#each links as link, i (link.href)}
		{#if i}&nbsp;|&nbsp;{/if}
		<a href={link.href} aria-current={page.url.pathname === link.href ? 'page' : undefined}>
			{link.label}
		</a>
	{/each}
</nav>
{@render children()}

<style>
	nav a,
	nav a:visited {
		color: var(--fg-muted);
	}

	nav a[aria-current='page'] {
		color: var(--fg);
	}
</style>
