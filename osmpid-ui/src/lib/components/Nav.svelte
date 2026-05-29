<script lang="ts">
	interface Props {
		variant?: 'solid' | 'dark';
		active?: 'concept' | 'validate' | 'generate' | 'api' | null;
	}
	let { variant = 'solid', active = null }: Props = $props();
</script>

<header class="nav" class:solid={variant === 'solid'} class:on-dark={variant === 'dark'}>
	<div class="wrap-wide nav-inner">
		<a class="brand" href="/">
			<span class="mark">OSMPID</span>
			<span class="slash">/</span>
			<span class="tag">OSM Persistent IDs</span>
		</a>
		<nav class="nav-links">
			<a class="nav-link" class:active={active === 'concept'} href="/#concept">Concept</a>
			<a class="nav-link" class:active={active === 'validate'} href="/validate">Validate</a>
			<a class="nav-link" class:active={active === 'generate'} href="/generate">Generate</a>
			<a class="nav-link" class:active={active === 'api'} href="/#api">API</a>
			<a class="nav-cta" href="/validate">Validate an ID</a>
		</nav>
	</div>
</header>
