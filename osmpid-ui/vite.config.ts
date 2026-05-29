import { sveltekit } from '@sveltejs/kit/vite';
import { defineConfig } from 'vite';

export default defineConfig({
  plugins: [sveltekit()],
  server: {
    port: 5173
  },
  // Svelte 5 + jsdom: tell vite to resolve to the browser build of svelte
  // (otherwise its server entry is loaded and `mount()` fails at runtime).
  resolve: {
    conditions: ['browser']
  },
  test: {
    include: ['tests/unit/**/*.{test,spec}.{js,ts}'],
    environment: 'jsdom',
    globals: true,
    setupFiles: ['tests/unit/setup.ts'],
    server: {
      deps: {
        inline: [/svelte/, /@testing-library\/svelte/]
      }
    }
  }
});
