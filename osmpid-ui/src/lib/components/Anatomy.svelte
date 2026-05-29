<script lang="ts">
	import { parse, anatomyTokens, type ParsedId } from '$lib/osmpid';

	interface Props {
		/** Either a raw OSMPID string or an already-parsed object. */
		value: string | ParsedId;
		tabs?: boolean;
		interactive?: boolean;
		inv?: boolean;
		fontSize?: string;
	}

	let { value, tabs = true, interactive = true, inv = false, fontSize }: Props = $props();

	let parsed = $derived(typeof value === 'string' ? parse(value) : value);
	let tokens = $derived(anatomyTokens(parsed));
</script>

<span
	class="anatomy"
	class:tabs
	class:interactive
	class:inv
	style={fontSize ? `font-size:${fontSize}` : undefined}
>
	{#each tokens as t}
		{#if t.kind === 'punc'}
			<span class="tok punc" class:slash={t.slash}>{t.text}</span>
		{:else}
			<span class="tok named {t.cls}" data-label={t.label}>{t.text}</span>
		{/if}
	{/each}
</span>
