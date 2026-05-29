<script lang="ts">
  import { generate, ApiError, type ElementType, type GenerateResponse } from '$lib/api';
  import CopyButton from '$lib/components/CopyButton.svelte';

  let type = $state<ElementType>('node');
  let id = $state<number | undefined>(undefined);
  let tags = $state('');
  let result = $state<GenerateResponse | null>(null);
  let error = $state<string | null>(null);
  let loading = $state(false);

  async function onSubmit(event: SubmitEvent) {
    event.preventDefault();
    if (!id || id < 1) {
      error = 'OSM id must be a positive integer.';
      return;
    }
    loading = true;
    error = null;
    result = null;
    try {
      result = await generate(type, id, tags);
    } catch (err) {
      const msg = err instanceof ApiError
        ? `${err.message} (HTTP ${err.status})`
        : err instanceof Error
          ? err.message
          : 'Unknown error';
      error = msg;
    } finally {
      loading = false;
    }
  }
</script>

<section aria-labelledby="generate-heading" class="space-y-6">
  <div>
    <h1 id="generate-heading" class="text-2xl font-semibold text-slate-900">
      Generate an OSMPID
    </h1>
    <p class="mt-1 text-sm text-slate-600">
      Build a fresh persistent ID for an OSM element. Tags are optional and
      use the comma-separated <code class="font-mono">key=value</code> form
      from the grammar.
    </p>
  </div>

  <form onsubmit={onSubmit} class="space-y-3" data-testid="generate-form">
    <label class="block">
      <span class="mb-1 block text-sm font-medium text-slate-700">Element type</span>
      <select
        bind:value={type}
        data-testid="type-select"
        class="w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm shadow-sm focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
      >
        <option value="node">node</option>
        <option value="way">way</option>
        <option value="relation">relation</option>
      </select>
    </label>

    <label class="block">
      <span class="mb-1 block text-sm font-medium text-slate-700">OSM id</span>
      <input
        type="number"
        min="1"
        step="1"
        bind:value={id}
        placeholder="99887766"
        required
        aria-required="true"
        data-testid="id-input"
        class="w-full rounded-md border border-slate-300 bg-white px-3 py-2 font-mono text-sm shadow-sm focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
      />
    </label>

    <label class="block">
      <span class="mb-1 block text-sm font-medium text-slate-700">Tags (optional)</span>
      <input
        type="text"
        bind:value={tags}
        placeholder="amenity,building=yes"
        autocomplete="off"
        spellcheck="false"
        data-testid="tags-input"
        class="w-full rounded-md border border-slate-300 bg-white px-3 py-2 font-mono text-sm shadow-sm focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
      />
      <span class="mt-1 block text-xs text-slate-500">
        Comma-separated keys or <code class="font-mono">key=value</code> pairs (URL-encoded).
      </span>
    </label>

    <div>
      <button
        type="submit"
        disabled={loading || !id || id < 1}
        data-testid="generate-submit"
        class="inline-flex items-center gap-2 rounded-md bg-sky-700 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-sky-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 disabled:cursor-not-allowed disabled:bg-slate-400"
      >
        {loading ? 'Generating…' : 'Generate'}
      </button>
    </div>
  </form>

  {#if error}
    <div
      role="alert"
      class="rounded-md border border-red-300 bg-red-50 p-3 text-sm text-red-800"
      data-testid="error"
    >
      {error}
    </div>
  {/if}

  {#if result}
    <section
      class="rounded-lg border border-slate-200 bg-white p-5 shadow-sm"
      data-testid="generate-result"
      aria-labelledby="generate-result-heading"
    >
      <h2 id="generate-result-heading" class="mb-3 text-lg font-semibold text-slate-800">
        Generated OSMPID
      </h2>
      <div class="flex flex-wrap items-center gap-2">
        <code
          class="break-all rounded-md bg-slate-50 px-3 py-2 font-mono text-sm text-slate-900"
          data-testid="generated-pid"
        >
          {result.persistent_id}
        </code>
        <CopyButton value={result.persistent_id} />
      </div>
      <dl class="mt-4 grid grid-cols-1 gap-2 text-sm sm:grid-cols-3">
        <div>
          <dt class="font-medium text-slate-500">type</dt>
          <dd class="font-mono">{result.element_type}</dd>
        </div>
        <div>
          <dt class="font-medium text-slate-500">id</dt>
          <dd class="font-mono">{result.element_id}</dd>
        </div>
        <div>
          <dt class="font-medium text-slate-500">version</dt>
          <dd class="font-mono">{result.version}</dd>
        </div>
      </dl>
    </section>
  {/if}
</section>
