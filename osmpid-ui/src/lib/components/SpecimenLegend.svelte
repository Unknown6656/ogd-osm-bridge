<script lang="ts">
	import { PARTS, PART_COLORS_INV, type PartKey } from '$lib/osmpid';

	interface Props {
		inv?: boolean;
		align?: string;
	}
	let { inv = false, align }: Props = $props();

	const keys = Object.keys(PARTS) as PartKey[];
</script>

<div class="specimen-legend" class:inv style={align ? `justify-content:${align}` : undefined}>
	{#each keys as k}
		<span class="legend-item">
			<span class="sw" style="background:{inv ? PART_COLORS_INV[k] : PARTS[k].color}"></span>
			<span class="lk">{PARTS[k].label}</span>
		</span>
	{/each}
</div>
