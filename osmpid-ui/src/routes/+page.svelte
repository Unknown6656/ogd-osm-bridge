<script lang="ts">
  import { validate, ApiError, type ValidationResult } from '$lib/api';
  import ValidationResultView from '$lib/components/ValidationResult.svelte';

  let osmpid = $state('');
  let submittedId = $state('');
  let result = $state<ValidationResult | null>(null);
  let error = $state<string | null>(null);
  let loading = $state(false);

  const EXAMPLE = 'node/2641352539@7;2026-03-12T10:15:00Z?amenity';

  async function onSubmit(event: SubmitEvent) {
    event.preventDefault();
    const trimmed = osmpid.trim();
    if (!trimmed) return;

    loading = true;
    error = null;
    result = null;
    submittedId = trimmed;
    try {
      result = await validate(trimmed);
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

<section aria-labelledby="validate-heading" class="space-y-6">
  <div>
    <h1 id="validate-heading" class="text-2xl font-semibold text-slate-900">
      Validate an OSMPID
    </h1>
    <p class="mt-1 text-sm text-slate-600">
      Paste a persistent ID. We&rsquo;ll check it against current OSM state and
      return one of five outcomes (unchanged / changed / deleted / unknown / malformed).
    </p>
  </div>

  <form onsubmit={onSubmit} class="space-y-3" data-testid="validate-form">
    <label class="block">
      <span class="mb-1 block text-sm font-medium text-slate-700">OSMPID</span>
      <input
        type="text"
        name="osmpid"
        bind:value={osmpid}
        placeholder={EXAMPLE}
        autocomplete="off"
        spellcheck="false"
        required
        aria-required="true"
        data-testid="osmpid-input"
        class="w-full rounded-md border border-slate-300 bg-white px-3 py-2 font-mono text-sm shadow-sm focus:border-sky-500 focus:outline-none focus:ring-1 focus:ring-sky-500"
      />
    </label>
    <div class="flex items-center gap-3">
      <button
        type="submit"
        disabled={loading || !osmpid.trim()}
        data-testid="validate-submit"
        class="inline-flex items-center gap-2 rounded-md bg-sky-700 px-4 py-2 text-sm font-medium text-white shadow-sm hover:bg-sky-800 focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500 disabled:cursor-not-allowed disabled:bg-slate-400"
      >
        {loading ? 'Validating…' : 'Validate'}
      </button>
      <button
        type="button"
        onclick={() => (osmpid = EXAMPLE)}
        class="text-sm text-sky-700 underline-offset-2 hover:underline focus:outline-none focus-visible:ring-2 focus-visible:ring-sky-500"
      >
        Use example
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
    <ValidationResultView {result} {submittedId} />
  {/if}
</section>
