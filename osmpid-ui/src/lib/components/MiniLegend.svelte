<script lang="ts">
	import { PART_DOCS } from '$lib/osmpid';

	function reqColor(req: string): string {
		return req === 'required' ? 'var(--accent)' : req === 'optional' ? 'var(--fg-4)' : 'var(--warning)';
	}
</script>

<div class="mini-legend">
	{#each PART_DOCS as d}
		<div class="li">
			<span class="sw" style="background:{d.color}"></span>
			<span class="nm">{d.name}</span>
			<span class="de" style="color:{reqColor(d.req)}">{d.req}</span>
		</div>
	{/each}
</div>
