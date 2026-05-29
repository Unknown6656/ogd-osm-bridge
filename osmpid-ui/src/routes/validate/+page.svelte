<script lang="ts">
	import { onMount } from 'svelte';
	import { ScanSearch } from '@lucide/svelte';
	import { page } from '$app/state';
	import Anatomy from '$lib/components/Anatomy.svelte';
	import ValidationResult from '$lib/components/ValidationResult.svelte';
	import MiniLegend from '$lib/components/MiniLegend.svelte';
	import CodeBlock from '$lib/components/CodeBlock.svelte';
	import { EXAMPLES, parse, highlightJSON } from '$lib/osmpid';
	import { validateOsmpid, type ValidateResponse } from '$lib/api';

	const DEFAULT = 'way/2641352539@7;2026-03-12T10:15:00Z?amenity';

	// Prefill from ?id= (e.g. arriving from Generate), else the canonical example.
	let input = $state(page.url.searchParams.get('id') ?? DEFAULT);
	let result = $state<ValidateResponse | null>(null);
	let lastRaw = $state('');
	let loading = $state(false);
	let error = $state<string | null>(null);

	let parsedInput = $derived(result ? parse(lastRaw) : null);
	let tagStr = $derived(
		parsedInput?.valid && parsedInput.tags?.length
			? parsedInput.tags.map((t) => (t.v == null ? t.k : `${t.k}=${t.v}`)).join(', ')
			: null
	);

	async function run() {
		const raw = input.trim();
		if (!raw) return;
		loading = true;
		error = null;
		try {
			result = await validateOsmpid(raw);
			lastRaw = raw;
		} catch (e) {
			error = e instanceof Error ? e.message : String(e);
			result = null;
		} finally {
			loading = false;
		}
	}

	function pick(ex: string) {
		input = ex;
		run();
	}

	onMount(() => {
		// Validate whatever is prefilled (?id= or the canonical example) once.
		run();
	});
</script>

<svelte:head>
	<title>Validate · OSMPID</title>
</svelte:head>

<section class="tool-hero">
	<div class="wrap-wide">
		<span class="eyebrow"><span class="es">/</span> Endpoint · GET /validate</span>
		<h1>Validate an OSMPID</h1>
		<p class="lead">
			Check a stored reference against current OSM state. The validator parses the string, resolves the
			object, and reports whether the version, child elements, or tags have changed — returning a
			refreshed ID when they have.
		</p>
	</div>
</section>

<div class="wrap-wide">
	<div class="tool-grid">
		<!-- LEFT -->
		<div>
			<div class="panel">
				<div class="panel-head">
					<span class="pt">Reference</span>
					<span class="pe">GET / validate</span>
				</div>
				<div class="panel-body">
					<div class="id-input-row">
						<input
							class="id-input"
							spellcheck="false"
							autocomplete="off"
							placeholder="type/id@version;timestamp?tags"
							bind:value={input}
							onkeydown={(e) => e.key === 'Enter' && run()}
						/>
						<button class="btn btn-primary" onclick={run} disabled={loading}>
							<ScanSearch class="i" />{loading ? 'Validating…' : 'Validate'}
						</button>
					</div>
					<div class="example-row">
						<span class="lbl">Examples:</span>
						{#each EXAMPLES as ex}
							<button class="ex-pill" title={ex} onclick={() => pick(ex)}>{ex}</button>
						{/each}
					</div>
				</div>
			</div>

			{#if error}
				<div class="panel" style="margin-top:24px">
					<div class="panel-body">
						<div class="status-line" style="color:var(--danger)">
							Could not reach the validation service: {error}
						</div>
					</div>
				</div>
			{:else if result}
				<div style="margin-top:24px">
					<div class="panel">
						<div class="panel-head">
							<span class="pt">Result</span>
							<span class="pe">HTTP {result.httpText}</span>
						</div>
						<div class="panel-body">
							<ValidationResult raw={lastRaw} {result} mode="full" />

							{#if parsedInput?.valid}
								<div style="margin-top:20px">
									<div
										style="font-family:var(--font-mono);font-size:10px;letter-spacing:0.14em;text-transform:uppercase;color:var(--fg-3);margin-bottom:8px"
									>
										Parsed components
									</div>
									<div class="kv">
										<div class="row"><span class="k">element_type</span><span class="v">{parsedInput.type}</span></div>
										<div class="row"><span class="k">element_id</span><span class="v">{parsedInput.id}</span></div>
										<div class="row"><span class="k">element_version</span><span class="v">@{parsedInput.version}</span></div>
										<div class="row"><span class="k">latest_child_timestamp</span><span class="v">{parsedInput.timestamp ?? '—'}</span></div>
										<div class="row"><span class="k">tags</span><span class="v">{tagStr ?? '—'}</span></div>
									</div>
								</div>
							{/if}
						</div>
					</div>

					<div class="two-col" style="grid-template-columns:1fr 1fr;margin-top:24px;gap:20px">
						<CodeBlock
							title="request · GET"
							html={`<span class="c-method">GET</span> /validate?id=${encodeURIComponent(lastRaw)}`}
						/>
						<CodeBlock
							title="{result.httpText} · application/json"
							html={highlightJSON(result.body)}
							copy={JSON.stringify(result.body)}
						/>
					</div>
				</div>
			{/if}
		</div>

		<!-- RIGHT / aside -->
		<div>
			<div class="panel">
				<div class="panel-head"><span class="pt" style="font-size:13px">ID components</span></div>
				<div class="panel-body"><MiniLegend /></div>
			</div>

			<div class="panel" style="margin-top:20px">
				<div class="panel-head"><span class="pt" style="font-size:13px">Outcomes</span></div>
				<div class="panel-body" style="display:flex;flex-direction:column;gap:12px">
					<div style="display:flex;gap:10px;align-items:flex-start">
						<span class="status-badge unchanged" style="font-size:10px;padding:3px 9px"><span class="d"></span>Unchanged</span>
						<span class="aside-note" style="margin:2px 0 0">Version, children, tags all match.</span>
					</div>
					<div style="display:flex;gap:10px;align-items:flex-start">
						<span class="status-badge changed" style="font-size:10px;padding:3px 9px"><span class="d"></span>Changed</span>
						<span class="aside-note" style="margin:2px 0 0">A refreshed OSMPID is returned.</span>
					</div>
					<div style="display:flex;gap:10px;align-items:flex-start">
						<span class="status-badge deleted" style="font-size:10px;padding:3px 9px"><span class="d"></span>Deleted</span>
						<span class="aside-note" style="margin:2px 0 0">Object no longer visible.</span>
					</div>
					<div style="display:flex;gap:10px;align-items:flex-start">
						<span class="status-badge unknown" style="font-size:10px;padding:3px 9px"><span class="d"></span>Unknown</span>
						<span class="aside-note" style="margin:2px 0 0">type + id never existed.</span>
					</div>
					<div style="display:flex;gap:10px;align-items:flex-start">
						<span class="status-badge malformed" style="font-size:10px;padding:3px 9px"><span class="d"></span>Malformed</span>
						<span class="aside-note" style="margin:2px 0 0">422 — string failed to parse.</span>
					</div>
				</div>
			</div>

			<p class="aside-note" style="margin-top:16px">
				Resolved against current OSM state by the <code>osmpid-service</code> — the UI re-uses the
				service's <code>/validate</code> logic and never re-implements it.
			</p>
		</div>
	</div>
</div>
