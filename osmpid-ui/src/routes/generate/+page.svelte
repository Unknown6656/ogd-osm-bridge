<script lang="ts">
	import { Plus, X, Copy, Check, Sparkles, ScanSearch, FileWarning } from '@lucide/svelte';
	import Anatomy from '$lib/components/Anatomy.svelte';
	import MiniLegend from '$lib/components/MiniLegend.svelte';
	import type { ElementType, Tag } from '$lib/osmpid';
	import { generateOsmpid, GenerateError, type GenerateResponse } from '$lib/api';

	let type = $state<ElementType>('way');
	let id = $state('2641352539');
	let tags = $state<Tag[]>([{ k: 'amenity', v: '' }]);

	let result = $state<GenerateResponse | null>(null);
	let loading = $state(false);
	let errorMsg = $state<string | null>(null);
	let errorKind = $state<'not_found' | 'invalid' | 'network' | null>(null);
	let copied = $state(false);

	const types: ElementType[] = ['node', 'way', 'relation'];

	let encoded = $derived(result ? encodeURIComponent(result.persistent_id) : '');

	function sanitiseId(v: string) {
		id = v.replace(/[^0-9]/g, '');
	}

	function addTag() {
		tags = [...tags, { k: '', v: '' }];
	}
	function removeTag(i: number) {
		tags = tags.filter((_, idx) => idx !== i);
	}

	async function generate() {
		const numId = id.trim();
		if (!numId) {
			errorKind = 'invalid';
			errorMsg = 'element_id is required.';
			result = null;
			return;
		}
		loading = true;
		errorMsg = null;
		errorKind = null;
		try {
			result = await generateOsmpid(type, numId, tags);
		} catch (e) {
			result = null;
			if (e instanceof GenerateError) {
				errorKind = e.httpStatus === 404 ? 'not_found' : 'invalid';
				errorMsg = e.message;
			} else {
				errorKind = 'network';
				errorMsg = e instanceof Error ? e.message : String(e);
			}
		} finally {
			loading = false;
		}
	}

	async function copyId() {
		if (!result) return;
		try {
			await navigator.clipboard?.writeText(result.persistent_id);
		} catch {
			/* ignore */
		}
		copied = true;
		setTimeout(() => (copied = false), 1400);
	}
</script>

<svelte:head>
	<title>Generate · OSMPID</title>
</svelte:head>

<section class="tool-hero">
	<div class="wrap-wide">
		<span class="eyebrow"><span class="es">/</span> Capability · Generate</span>
		<h1>Generate an OSMPID</h1>
		<p class="lead">
			Assemble a persistent ID from an element type and id, with optional tags. The service resolves the
			current version and the latest child timestamp from live OSM, then returns a string built to
			grammar — ready to store or validate.
		</p>
	</div>
</section>

<div class="wrap-wide">
	<div class="tool-grid" style="grid-template-columns:1fr 460px">
		<!-- LEFT / form -->
		<div>
			<div class="panel">
				<div class="panel-head">
					<span class="pt">Element</span><span class="pe">GET / generate</span>
				</div>
				<div class="panel-body">
					<div class="field">
						<span class="label">element_type<span class="req">*</span></span>
						<div class="seg">
							{#each types as t}
								<button class:on={type === t} onclick={() => (type = t)}>{t}</button>
							{/each}
						</div>
						<span class="hint">Determines recursion depth. Nodes have no children, so they carry no timestamp.</span>
					</div>

					<div class="field">
						<span class="label">element_id<span class="req">*</span></span>
						<input
							class="tin"
							value={id}
							placeholder="2641352539"
							oninput={(e) => sanitiseId((e.currentTarget as HTMLInputElement).value)}
							onkeydown={(e) => e.key === 'Enter' && generate()}
						/>
						<span class="hint">The OSM source-local numeric id. Resolved against current OSM state.</span>
					</div>

					<div class="field" style="margin-bottom:18px">
						<span class="label">tags <span class="opt">optional</span></span>
						<span class="hint" style="margin-bottom:2px">
							url-encoded key, with or without a value. Pins the object's semantic meaning.
						</span>
						<div class="tag-editor">
							{#each tags as tag, i}
								<div class="tag-row">
									<input placeholder="key" bind:value={tags[i].k} />
									<input placeholder="value (optional)" bind:value={tags[i].v} />
									<button class="rm" onclick={() => removeTag(i)} aria-label="Remove tag"><X size={14} /></button>
								</div>
							{/each}
						</div>
						<button class="add-tag" style="margin-top:8px" onclick={addTag}>
							<Plus size={12} style="vertical-align:-2px" /> Add tag
						</button>
					</div>

					<button class="btn btn-primary btn-lg" style="width:100%;justify-content:center" onclick={generate} disabled={loading}>
						<Sparkles class="i" />{loading ? 'Generating…' : 'Generate OSMPID'}
					</button>
				</div>
			</div>
		</div>

		<!-- RIGHT / live preview -->
		<div>
			<div class="gen-preview">
				<div class="gen-out">
					<div class="gl">Generated OSMPID</div>
					{#if result}
						<div class="gid">
							<Anatomy value={result.persistent_id} inv fontSize="clamp(16px,1.9vw,22px)" />
						</div>
						<div class="grow"><span class="gk">version</span><span class="gv">@{result.version}</span></div>
						<div class="grow">
							<span class="gk">child_ts</span>
							<span class="gv">{result.latest_child_timestamp ?? '— (none)'}</span>
						</div>
						<div class="grow"><span class="gk">url-encoded</span><span class="gv">{encoded}</span></div>
						<div class="grow"><span class="gk">validate</span><span class="gv">GET /validate?id={encoded}</span></div>
						<div style="display:flex;gap:10px;margin-top:20px">
							<button class="btn btn-inv" style="flex:1;justify-content:center" onclick={copyId}>
								{#if copied}<Check class="i" />Copied{:else}<Copy class="i" />Copy ID{/if}
							</button>
							<a class="btn btn-inv-ghost" style="justify-content:center" href="/validate?id={encoded}">
								<ScanSearch class="i" />Validate
							</a>
						</div>
					{:else if errorMsg}
						<div class="gen-error">
							<FileWarning size={22} />
							<div class="et">{errorKind === 'not_found' ? 'Object not found' : errorKind === 'invalid' ? 'Invalid input' : 'Service unreachable'}</div>
							<div class="em">{errorMsg}</div>
						</div>
					{:else}
						<div class="gen-empty">
							<Sparkles size={22} />
							<p>Set an element type and id, then generate to resolve the current version and timestamp from OSM.</p>
						</div>
					{/if}
				</div>

				<div class="panel" style="margin-top:20px">
					<div class="panel-head"><span class="pt" style="font-size:13px">Components</span></div>
					<div class="panel-body"><MiniLegend /></div>
				</div>
			</div>
		</div>
	</div>
</div>

<style>
	.gen-preview {
		position: sticky;
		top: 84px;
	}
	.gen-out {
		background: var(--surface-inv);
		border: 1px solid var(--border-inv);
		border-radius: var(--r-lg);
		padding: 22px;
		box-shadow: var(--shadow-2);
	}
	.gen-out .gl {
		font-family: var(--font-mono);
		font-size: 10px;
		letter-spacing: 0.14em;
		text-transform: uppercase;
		color: rgba(250, 250, 247, 0.45);
		margin-bottom: 16px;
	}
	.gen-out .gid {
		line-height: 1.4;
		min-height: 28px;
	}
	.gen-out .grow {
		display: flex;
		align-items: center;
		gap: 10px;
		margin-top: 18px;
		padding-top: 16px;
		border-top: 1px solid var(--border-inv);
	}
	.gen-out .grow .gk {
		font-family: var(--font-mono);
		font-size: 10px;
		letter-spacing: 0.1em;
		text-transform: uppercase;
		color: rgba(250, 250, 247, 0.4);
		width: 88px;
		flex: 0 0 88px;
	}
	.gen-out .grow .gv {
		font-family: var(--font-mono);
		font-size: 12px;
		color: #c9d1e4;
		word-break: break-all;
		flex: 1;
	}
	.gen-empty,
	.gen-error {
		text-align: center;
		padding: 24px 8px 8px;
		color: rgba(250, 250, 247, 0.5);
	}
	.gen-empty :global(svg),
	.gen-error :global(svg) {
		color: rgba(250, 250, 247, 0.4);
		stroke-width: 1.5;
	}
	.gen-empty p {
		font-size: 13px;
		color: rgba(250, 250, 247, 0.55);
		margin: 10px 0 0;
		line-height: 1.5;
	}
	.gen-error .et {
		font-size: 14px;
		font-weight: 600;
		color: #f0935a;
		margin-top: 10px;
	}
	.gen-error .em {
		font-family: var(--font-mono);
		font-size: 12px;
		color: rgba(250, 250, 247, 0.55);
		margin-top: 8px;
		line-height: 1.5;
		word-break: break-word;
	}
</style>
