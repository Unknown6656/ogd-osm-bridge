<script lang="ts">
  import '../app.css';
  import { page } from '$app/state';

  interface Props {
    children?: import('svelte').Snippet;
  }

  const { children }: Props = $props();

  const navItems = [
    { href: '/', label: 'Validate' },
    { href: '/generate', label: 'Generate' }
  ];
</script>

<svelte:head>
  <title>OSMPID — validate &amp; generate</title>
</svelte:head>

<div class="mx-auto flex min-h-screen max-w-3xl flex-col px-4 py-6">
  <header class="mb-6 flex items-center justify-between border-b border-slate-200 pb-4">
    <a href="/" class="flex items-center gap-2 text-slate-900 no-underline">
      <span aria-hidden="true" class="inline-flex h-8 w-8 items-center justify-center rounded-md bg-sky-700 text-xs font-bold text-white">PID</span>
      <span class="text-lg font-semibold">OSMPID</span>
    </a>
    <nav aria-label="Primary">
      <ul class="flex gap-2 text-sm">
        {#each navItems as item (item.href)}
          {@const active = page.url.pathname === item.href}
          <li>
            <a
              href={item.href}
              class="rounded-md px-3 py-1.5 font-medium {active ? 'bg-sky-100 text-sky-900' : 'text-slate-700 hover:bg-slate-100'}"
              aria-current={active ? 'page' : undefined}
            >
              {item.label}
            </a>
          </li>
        {/each}
      </ul>
    </nav>
  </header>

  <main class="flex-1" id="main">
    {@render children?.()}
  </main>

  <footer class="mt-8 border-t border-slate-200 pt-4 text-xs text-slate-500">
    OGD-OSM Bridge — UI built against
    <a href="https://github.com/" class="underline">contracts/openapi.yaml</a>
    v0.1.0.
  </footer>
</div>
