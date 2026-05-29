<script lang="ts">
	import CopyButton from './CopyButton.svelte';

	interface Props {
		title: string;
		/** Pre-highlighted HTML (e.g. from highlightJSON). Trusted, not user input. */
		html?: string;
		/** Plain text body (escaped by the browser via textContent semantics). */
		text?: string;
		copy?: string;
	}
	let { title, html, text, copy }: Props = $props();
</script>

<div class="code-block">
	<div class="code-head">
		<span class="lights"><i></i><i></i><i></i></span>
		<span class="ct">{title}</span>
		{#if copy}
			<CopyButton text={copy} />
		{/if}
	</div>
	<div class="code-body">
		{#if html != null}
			<pre>{@html html}</pre>
		{:else}
			<pre>{text}</pre>
		{/if}
	</div>
</div>
