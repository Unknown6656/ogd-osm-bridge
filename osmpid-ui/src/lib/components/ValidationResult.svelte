<script lang="ts">
	import { TriangleAlert, Minus, ExternalLink } from '@lucide/svelte';
	import Anatomy from './Anatomy.svelte';
	import CopyButton from './CopyButton.svelte';
	import CodeBlock from './CodeBlock.svelte';
	import { parse, highlightJSON } from '$lib/osmpid';
	import type { ValidateResponse } from '$lib/api';

	interface Props {
		raw: string;
		result: ValidateResponse;
		/** `demo` adds a collapsible JSON body; `full` leaves the page to render code blocks. */
		mode?: 'demo' | 'full';
	}
	let { raw, result, mode = 'demo' }: Props = $props();

	const LABELS: Record<string, string> = {
		unchanged: 'Unchanged',
		changed: 'Changed',
		deleted: 'Deleted',
		unknown: 'Unknown',
		malformed: 'Malformed'
	};
	const LINES: Record<string, string> = {
		unchanged:
			'Version, child elements and tags all match. The reference still resolves to the same object state.',
		changed: 'The object state has moved on. A refreshed OSMPID is available below.',
		deleted: 'The object is no longer visible in OSM (visible=false).',
		unknown: 'No object with this element_type + element_id has ever existed in OSM.',
		malformed:
			'The string could not be parsed against the OSMPID grammar — check the format type/id@version;timestamp?tags.'
	};

	let body = $derived(result.body);
	let status = $derived(body.status);
	let parsedInput = $derived(parse(raw));
	let reasonEntries = $derived(
		body.changed_reason
			? (Object.entries(body.changed_reason) as [string, boolean][])
			: []
	);
</script>

{#if parsedInput.valid}
	<div style="margin-bottom:16px">
		<Anatomy value={parsedInput} fontSize="16px" />
	</div>
{:else}
	<div
		style="margin-bottom:16px;font-family:var(--font-mono);font-size:14px;color:var(--fg-3);word-break:break-all"
	>
		{raw || '—'}
	</div>
{/if}

<div class="result-status">
	<span class="status-badge {status}"><span class="d"></span>{LABELS[status]}</span>
	<span class="status-http">HTTP {result.httpText}</span>
</div>
<div class="status-line">{LINES[status]}</div>

{#if status === 'changed' && body.changed_reason}
	<div class="reasons">
		{#each reasonEntries as [key, val]}
			<div class="reason {val ? 'yes' : 'no'}">
				<span class="ri">
					{#if val}<TriangleAlert size={14} />{:else}<Minus size={14} />{/if}
				</span>
				<span class="rk">{key}</span>
				<span class="rv">{val ? 'true' : 'false'}</span>
			</div>
		{/each}
	</div>

	{#if body.persistent_id}
		<div class="newid">
			<div class="nl">Updated permanent_id</div>
			<div class="newid-box">
				<span class="v">{body.persistent_id}</span>
				<CopyButton text={body.persistent_id} />
			</div>
		</div>
	{/if}
{/if}

{#if result.lastModified}
	<div
		class="status-line"
		style="margin-top:12px;font-family:var(--font-mono);font-size:11.5px;color:var(--fg-4)"
	>
		Last-Modified: {result.lastModified}
	</div>
{/if}

{#if status === 'unchanged' && body.element_type && body.element_id}
	<div style="margin-top:14px">
		<a
			class="copy-btn"
			style="text-decoration:none"
			href="https://www.openstreetmap.org/{body.element_type}/{body.element_id}"
			target="_blank"
			rel="noopener"
		>
			<ExternalLink size={12} /> Show on OpenStreetMap
		</a>
	</div>
{/if}

{#if mode === 'demo'}
	<details class="json-toggle" style="margin-top:16px">
		<summary
			style="font-family:var(--font-mono);font-size:11.5px;letter-spacing:0.08em;text-transform:uppercase;color:var(--fg-3);cursor:pointer"
			>Response body (JSON)</summary
		>
		<div class="code-block" style="margin-top:10px">
			<div class="code-body"><pre>{@html highlightJSON(body)}</pre></div>
		</div>
	</details>
{/if}
