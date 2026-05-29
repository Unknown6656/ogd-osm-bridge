<script lang="ts">
	import { onMount } from 'svelte';
	import { ScanSearch } from '@lucide/svelte';
	import ValidationResult from './ValidationResult.svelte';
	import { EXAMPLES } from '$lib/osmpid';
	import { validateOsmpid, type ValidateResponse } from '$lib/api';

	interface Props {
		value?: string;
	}
	let { value = '' }: Props = $props();

	let input = $state('');
	let result = $state<ValidateResponse | null>(null);
	let lastRaw = $state('');
	let loading = $state(false);
	let error = $state<string | null>(null);

	const examples = EXAMPLES.slice(0, 4);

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
		// Seed the draft from the prefill prop and validate once.
		input = value;
		if (value) run();
	});
</script>

<div class="demo">
	<div class="demo-head">
		<span class="dot"></span>
		<span class="ttl">GET / validate</span>
		<span class="ep">status&nbsp;<b>online</b> · live service</span>
	</div>
	<div class="demo-body">
		<div class="id-input-row">
			<input
				class="id-input"
				spellcheck="false"
				autocomplete="off"
				placeholder="type/id@version;timestamp?tags  —  e.g. way/2641352539@7;2026-03-12T10:15:00Z?amenity"
				bind:value={input}
				onkeydown={(e) => e.key === 'Enter' && run()}
			/>
			<button class="btn btn-primary" onclick={run} disabled={loading}>
				<ScanSearch class="i" />{loading ? 'Validating…' : 'Validate'}
			</button>
		</div>
		<div class="example-row">
			<span class="lbl">Try:</span>
			{#each examples as ex}
				<button class="ex-pill" title={ex} onclick={() => pick(ex)}>{ex}</button>
			{/each}
		</div>

		{#if error}
			<div class="result show">
				<div class="status-line" style="color:var(--danger)">Service error: {error}</div>
			</div>
		{:else if result}
			<div class="result show">
				<ValidationResult raw={lastRaw} {result} mode="demo" />
			</div>
		{/if}
	</div>
</div>
