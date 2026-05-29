<script lang="ts">
  import type { ValidationResult } from '$lib/api';
  import StatusBadge from './StatusBadge.svelte';
  import CopyButton from './CopyButton.svelte';

  interface Props {
    result: ValidationResult;
    /**
     * The original OSMPID the user submitted. Used so the `changed` view can
     * show a "before vs. after" diff between the stale and the freshly
     * generated persistent_id.
     */
    submittedId?: string;
  }

  const { result, submittedId }: Props = $props();

  const osmLink = $derived(
    result.status === 'unchanged' && result.element_type && result.element_id
      ? `https://www.openstreetmap.org/${result.element_type}/${result.element_id}`
      : null
  );

  const reasonChips = $derived.by(() => {
    if (result.status !== 'changed' || !result.changed_reason) return [] as string[];
    const r = result.changed_reason;
    const out: string[] = [];
    if (r.version_changed) out.push('version_changed');
    if (r.child_changed) out.push('child_changed');
    if (r.tag_changed) out.push('tag_changed');
    return out;
  });
</script>

<section
  class="rounded-lg border border-slate-200 bg-white p-5 shadow-sm"
  data-testid="validation-result"
  data-status={result.status}
  aria-labelledby="result-heading"
>
  <header class="mb-4 flex flex-wrap items-center justify-between gap-3">
    <h2 id="result-heading" class="text-lg font-semibold text-slate-800">
      Result
    </h2>
    <StatusBadge status={result.status} />
  </header>

  {#if result.status === 'unchanged'}
    <p class="mb-3 text-sm text-slate-600">
      This persistent ID still resolves to the same OSM state.
    </p>
    <dl class="grid grid-cols-1 gap-2 text-sm sm:grid-cols-2">
      {#if result.persistent_id}
        <div class="sm:col-span-2">
          <dt class="font-medium text-slate-500">persistent_id</dt>
          <dd class="break-all font-mono text-slate-900">{result.persistent_id}</dd>
        </div>
      {/if}
      <div>
        <dt class="font-medium text-slate-500">element</dt>
        <dd class="font-mono text-slate-900">
          {result.element_type}/{result.element_id}
        </dd>
      </div>
      <div>
        <dt class="font-medium text-slate-500">version</dt>
        <dd class="font-mono text-slate-900">{result.version}</dd>
      </div>
    </dl>
    {#if osmLink}
      <p class="mt-4">
        <a
          href={osmLink}
          target="_blank"
          rel="noreferrer noopener"
          class="inline-flex items-center gap-1 rounded-md bg-sky-700 px-3 py-1.5 text-sm font-medium text-white hover:bg-sky-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
          data-testid="osm-link"
        >
          Open in OpenStreetMap
          <span aria-hidden="true">&#8599;</span>
        </a>
      </p>
    {/if}
  {:else if result.status === 'changed'}
    <p class="mb-3 text-sm text-slate-700">
      The OSM object has moved on since this persistent ID was issued. A new
      one has been computed below.
    </p>
    <div class="space-y-3 text-sm">
      {#if submittedId}
        <div>
          <p class="text-xs font-medium uppercase tracking-wide text-slate-500">Old (submitted)</p>
          <p class="break-all font-mono text-slate-500 line-through" data-testid="old-pid">
            {submittedId}
          </p>
        </div>
      {/if}
      {#if result.persistent_id}
        <div>
          <p class="text-xs font-medium uppercase tracking-wide text-slate-500">New</p>
          <div class="flex flex-wrap items-center gap-2">
            <p class="break-all font-mono text-slate-900" data-testid="new-pid">
              {result.persistent_id}
            </p>
            <CopyButton value={result.persistent_id} />
          </div>
        </div>
      {/if}
      {#if reasonChips.length > 0}
        <div>
          <p class="text-xs font-medium uppercase tracking-wide text-slate-500">Reasons</p>
          <ul class="mt-1 flex flex-wrap gap-1.5" aria-label="Reasons the persistent ID changed">
            {#each reasonChips as reason (reason)}
              <li
                class="inline-flex items-center rounded-md border border-amber-300 bg-amber-50 px-2 py-0.5 font-mono text-xs text-amber-900"
                data-testid="reason-{reason}"
              >
                {reason}
              </li>
            {/each}
          </ul>
        </div>
      {/if}
    </div>
  {:else if result.status === 'deleted'}
    <p class="mb-3 text-sm text-slate-700">
      The referenced OSM object has been deleted upstream
      (<code class="font-mono">visible=false</code>).
    </p>
    {#if result.element_type && result.element_id}
      <p class="font-mono text-sm text-slate-900">
        {result.element_type}/{result.element_id}
      </p>
    {/if}
  {:else if result.status === 'unknown'}
    <p class="text-sm text-slate-700">
      No object with that identifier was ever known to OSM. Double-check the
      element type and id.
    </p>
  {:else if result.status === 'malformed'}
    <p class="text-sm text-slate-700">
      The persistent ID could not be parsed against the OSMPID grammar.
      Make sure you copied the entire string, including any
      <code class="font-mono">@</code> version and trailing
      <code class="font-mono">?tag</code> list.
    </p>
  {/if}
</section>
