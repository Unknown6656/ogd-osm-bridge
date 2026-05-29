import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: 'tests/e2e',
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: 'list',
  use: {
    baseURL: 'http://localhost:4173',
    trace: 'on-first-retry'
  },
  // We serve the adapter-static `build/` output with `sirv-cli` directly. We
  // sidestep `vite preview` because, for SvelteKit + adapter-static, it does
  // not consistently serve the prerendered `build/` directory.
  webServer: {
    // No `--single` flag: sirv's SPA-fallback mode rewrites `_app/*` chunk
    // requests to index.html. Our SvelteKit build prerenders one HTML file
    // per route (`index.html`, `generate.html`), so sirv's default
    // ".html-extension" resolution is enough.
    command: 'pnpm run build && pnpm exec sirv build --port 4173 --quiet',
    port: 4173,
    reuseExistingServer: !process.env.CI,
    timeout: 180_000
  },
  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] }
    }
  ]
});
