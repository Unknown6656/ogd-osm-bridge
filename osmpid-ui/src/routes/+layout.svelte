<script lang="ts">
	import '../app.css';
	import { page } from '$app/state';
	import Nav from '$lib/components/Nav.svelte';
	import Footer from '$lib/components/Footer.svelte';
	import favicon from '$lib/assets/favicon.svg';

	let { children } = $props();

	let path = $derived(page.url.pathname);
	let isHome = $derived(path === '/');
	let active = $derived<'concept' | 'validate' | 'generate'>(
		path === '/validate' ? 'validate' : path === '/generate' ? 'generate' : 'concept'
	);
</script>

<svelte:head>
	<link rel="icon" href={favicon} />
</svelte:head>

<Nav variant={isHome ? 'dark' : 'solid'} {active} />

{@render children()}

<Footer />
