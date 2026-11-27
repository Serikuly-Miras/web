<script lang="ts">
	import { onMount } from 'svelte';
	import { fade } from 'svelte/transition';

	// remote display: the token lives in localStorage, events stream over fetch
	// (EventSource can't send an Authorization header)
	const KEY = 'display-token';
	const STALE_MS = 40_000; // server sends a keepalive every 15s

	let token = $state<string | null>(null);
	let ready = $state(false);
	let input = $state('');
	let error = $state('');
	let src = $state<string>();
	let status = $state<'connecting' | 'live' | 'offline'>('connecting');
	let shown = $state(0); // version of the frame on screen, same number show() returns
	let idle = $state(false); // no new frame for a minute: hide the version label

	// bottom-left label: "v12", "v12 · offline", "waiting for first frame"
	// a plain "v12" hides after a minute; problems stay visible
	let label = $derived(
		idle && src && status === 'live'
			? ''
			: [
					src ? `v${shown}` : status === 'live' ? 'waiting for first frame' : '',
					status === 'live' ? '' : status
				]
					.filter(Boolean)
					.join(' · ')
	);

	$effect(() => {
		shown; // restart the timer on every new frame
		idle = false;
		const t = setTimeout(() => (idle = true), 60_000);
		return () => clearTimeout(t);
	});

	onMount(() => {
		token = localStorage.getItem(KEY);
		ready = true;
	});

	function login(e: SubmitEvent) {
		e.preventDefault();
		const value = input.trim();
		if (!value) return;
		localStorage.setItem(KEY, value);
		error = '';
		input = '';
		token = value;
	}

	function logout(message: string) {
		localStorage.removeItem(KEY);
		error = message;
		token = null;
	}

	$effect(() => {
		if (!token) return;
		const headers = { Authorization: `Bearer ${token}` };
		const stop = new AbortController();
		let url: string | undefined;
		let wanted = 0;

		async function load(version: number) {
			wanted = version;
			if (version === 0) return;
			const res = await fetch('/api/display/frame', { headers, signal: stop.signal });
			if (res.status === 401) return logout('wrong token');
			if (!res.ok || version !== wanted) return;
			const next = URL.createObjectURL(await res.blob());
			const img = new Image();
			img.src = next;
			await img.decode().catch(() => {});
			if (version !== wanted) return URL.revokeObjectURL(next);
			if (url) URL.revokeObjectURL(url);
			url = src = next;
			shown = version;
		}

		async function listen() {
			const conn = new AbortController();
			const abort = () => conn.abort();
			stop.signal.addEventListener('abort', abort);
			let timer = setTimeout(abort, STALE_MS);
			try {
				const res = await fetch('/api/display/events', { headers, signal: conn.signal });
				if (res.status === 401) return logout('wrong token');
				if (!res.ok || !res.body) return;
				status = 'live';
				const reader = res.body.pipeThrough(new TextDecoderStream()).getReader();
				let buf = '';
				while (true) {
					const { done, value } = await reader.read();
					if (done) return;
					clearTimeout(timer);
					timer = setTimeout(abort, STALE_MS);
					buf += value;
					let end;
					while ((end = buf.indexOf('\n\n')) >= 0) {
						for (const line of buf.slice(0, end).split('\n')) {
							if (line.startsWith('data: ')) load(Number(line.slice(6))).catch(() => {});
						}
						buf = buf.slice(end + 2);
					}
				}
			} catch {
				// network error or watchdog abort: reconnect below
			} finally {
				clearTimeout(timer);
				stop.signal.removeEventListener('abort', abort);
			}
		}

		(async () => {
			let delay = 1000;
			while (!stop.signal.aborted && token) {
				status = 'connecting';
				const started = Date.now();
				await listen();
				if (stop.signal.aborted || !token) return;
				status = 'offline';
				delay = Date.now() - started > STALE_MS ? 1000 : Math.min(delay * 2, 30_000);
				await new Promise((r) => setTimeout(r, delay));
			}
		})();

		return () => {
			stop.abort();
			if (url) URL.revokeObjectURL(url);
			src = undefined;
		};
	});

	// keep the screen on while the page is visible
	$effect(() => {
		if (!token || !('wakeLock' in navigator)) return;
		let lock: WakeLockSentinel | undefined;
		const acquire = async () => {
			if (document.visibilityState === 'visible') {
				lock = await navigator.wakeLock.request('screen').catch(() => undefined);
			}
		};
		acquire();
		document.addEventListener('visibilitychange', acquire);
		return () => {
			document.removeEventListener('visibilitychange', acquire);
			lock?.release();
		};
	});

	function toggleFullscreen() {
		if (document.fullscreenElement) document.exitFullscreen();
		else document.documentElement.requestFullscreen().catch(() => {});
	}
</script>

<svelte:head>
	<title>display | s-miras</title>
	<meta name="robots" content="noindex" />
</svelte:head>

{#if ready && !token}
	<form onsubmit={login}>
		<p>remote display</p>
		<input type="password" bind:value={input} placeholder="token" autocomplete="current-password" />
		<button>connect</button>
		{#if error}<p><small>{error}</small></p>{/if}
	</form>
{:else if token}
	<button class="viewer" onclick={toggleFullscreen} title="tap for fullscreen">
		{#if src}<img {src} alt="remote display" />{/if}
		{#if label}<small class="status" transition:fade>{label}</small>{/if}
	</button>
{/if}

<style>
	input,
	button {
		font: inherit;
		color: var(--fg);
		background: var(--bg);
		border: 1px solid var(--fg-muted);
		padding: 0.25rem 0.5rem;
	}

	/* tool screen: always dark with pure black (oled pixels off), whatever the site theme */
	.viewer {
		--bg: #000;
		--fg: #eee;
		--fg-muted: #999;
		color: var(--fg-muted);
		position: fixed;
		inset: 0;
		padding: 0;
		border: none;
		background: var(--bg);
		cursor: none;
	}

	/* 2560x1600 png on a 2560x1600 screen in fullscreen: one image pixel per device pixel */
	img {
		display: block;
		width: 100%;
		height: 100%;
		object-fit: contain;
	}

	/* sits on top of the image: bg behind the text keeps it readable on any picture */
	.status {
		position: absolute;
		bottom: 0;
		left: 0;
		padding: 0 0.5rem;
		background: var(--bg);
		opacity: 0.4; /* dim on oled: grey text on black, barely lit */
	}
</style>
