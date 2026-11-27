import adapter from '@sveltejs/adapter-static';
import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
	build: { chunkSizeWarningLimit: 700 },
	// dev: forward /api to the local backend (cd back && uv run uvicorn main:app)
	server: { proxy: { '/api': 'http://127.0.0.1:8000' } },
	plugins: [
		sveltekit({
			adapter: adapter({
				pages: 'build',
				assets: 'build',
				fallback: undefined,
				precompress: false,
				strict: true
			})
		})
	]
});
