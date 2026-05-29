// Static adapter requires prerendering for all pages, and SPA-style fallback
// (`fallback: 'index.html'` in svelte.config.js) handles dynamic routes.
export const prerender = true;
export const ssr = false;
