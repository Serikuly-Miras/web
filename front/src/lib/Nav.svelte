<script lang="ts">
	import { page } from '$app/state';

	const links = [
		{ href: '/', label: 'home' },
		{ href: '/photos', label: 'photos' },
		{ href: '/contacts', label: 'contacts' }
	];
</script>

<nav>
	{#each links as link, i (link.href)}
		{#if i}&nbsp;|&nbsp;{/if}
		<a href={link.href} aria-current={page.url.pathname === link.href ? 'page' : undefined}>
			{link.label}
		</a>
	{/each}
</nav>

<style>
	nav a,
	nav a:visited {
		color: var(--fg-muted);
	}

	nav a[aria-current='page'] {
		color: var(--fg);
	}
</style>
