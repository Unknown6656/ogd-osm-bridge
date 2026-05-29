<script lang="ts">
	import { Copy, Check } from '@lucide/svelte';

	interface Props {
		text: string;
		label?: string;
		/** Apply the design's `copy-btn` chrome. */
		class?: string;
	}

	let { text, label = 'Copy', class: cls = '' }: Props = $props();

	let done = $state(false);
	let timer: ReturnType<typeof setTimeout> | undefined;

	async function copy() {
		try {
			await navigator.clipboard?.writeText(text);
		} catch {
			/* clipboard unavailable (e.g. insecure context) — ignore */
		}
		done = true;
		clearTimeout(timer);
		timer = setTimeout(() => (done = false), 1400);
	}
</script>

<button type="button" class="copy-btn {cls}" class:done onclick={copy}>
	{#if done}
		<Check size={12} /> Copied
	{:else}
		<Copy size={12} /> {label}
	{/if}
</button>
