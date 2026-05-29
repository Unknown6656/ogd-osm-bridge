import adapter from "@sveltejs/adapter-node";
import { vitePreprocess } from "@sveltejs/vite-plugin-svelte";

/** @type {import('@sveltejs/kit').Config} */
const config = {
  preprocess: vitePreprocess(),
  kit: {
    // Static bundle deployable to any CDN (no Node server at runtime).
    adapter: adapter(),
    alias: {
      $lib: "src/lib",
    },
  },
};

export default config;
