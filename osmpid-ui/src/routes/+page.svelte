<script lang="ts">
	import { ScanSearch, Sparkles } from '@lucide/svelte';
	import Anatomy from '$lib/components/Anatomy.svelte';
	import SpecimenLegend from '$lib/components/SpecimenLegend.svelte';
	import ValidateDemo from '$lib/components/ValidateDemo.svelte';
	import Explanation from '$lib/components/Explanation.svelte';
</script>

<svelte:head>
	<title>OSMPID — Persistent IDs for OpenStreetMap</title>
	<meta
		name="description"
		content="An OSMPID carries an object's version and the timestamp of its newest child, so a single request can say exactly what changed."
	/>
</svelte:head>

<!-- HERO -->
<section class="hero-cob">
	<div class="wrap-wide inner">
		<span class="eyebrow"><span class="es">/</span> OSM Persistent IDs · Spec v0.6-pre</span>
		<h1>Persist the meaning,<br />not just the id.</h1>
		<p class="sub">
			An OSMPID carries an object's version and the timestamp of its newest child. So when the map moves
			underneath your reference, a single request can say exactly what changed.
		</p>

		<div class="cob-id">
			<div class="lab"><span class="es">/</span> Anatomy of a persistent id</div>
			<Anatomy
				value="way/2641352539@7;2026-03-12T10:15:00Z?amenity"
				inv
				fontSize="clamp(20px, 3.4vw, 40px)"
			/>
			<div style="margin-top:30px">
				<SpecimenLegend inv align="flex-start" />
			</div>
		</div>

		<div class="cta">
			<a class="btn btn-inv btn-lg" href="/validate"><ScanSearch class="i" />Validate an ID</a>
			<a class="btn btn-inv-ghost btn-lg" href="/generate"><Sparkles class="i" />Generate one</a>
		</div>
	</div>
</section>

<!-- DEMO -->
<section class="demo-band">
	<div class="wrap">
		<div class="demo-intro">
			<span class="eyebrow" style="justify-content:center"><span class="es">/</span> Live · osmpid-service</span>
			<h2>Validate a reference</h2>
			<p>Paste an OSMPID or pick an example. Checked against current OSM state by the service.</p>
		</div>
		<div class="demo-wrap">
			<ValidateDemo value="relation/445566@3;2026-03-01T14:30:00Z" />
		</div>
	</div>
</section>

<hr class="rule" />

<!-- EXTENSIVE EXPLANATION -->
<Explanation />

<style>
	.hero-cob {
		position: relative;
		background: var(--surface-inv);
		color: var(--fg-inv);
		padding: 0 0 96px;
		overflow: hidden;
	}
	.hero-cob::before {
		content: '';
		position: absolute;
		inset: 0;
		background-image:
			linear-gradient(rgba(255, 255, 255, 0.035) 1px, transparent 1px),
			linear-gradient(90deg, rgba(255, 255, 255, 0.035) 1px, transparent 1px);
		background-size: 64px 64px;
		mask-image: radial-gradient(ellipse 90% 70% at 50% 30%, #000 30%, transparent 80%);
		pointer-events: none;
	}
	.hero-cob :global(.inner) {
		position: relative;
		z-index: 1;
		padding-top: 120px;
	}
	.hero-cob :global(.eyebrow) {
		color: rgba(250, 250, 247, 0.6);
	}
	.hero-cob :global(.eyebrow .es) {
		color: #6e8ff2;
	}
	.hero-cob h1 {
		font-size: clamp(40px, 6.6vw, 92px);
		font-weight: 600;
		letter-spacing: -0.03em;
		line-height: 0.98;
		margin: 26px 0 0;
		max-width: 16ch;
		text-wrap: balance;
		color: #fff;
	}
	.hero-cob .sub {
		font-size: 19px;
		color: rgba(250, 250, 247, 0.7);
		line-height: 1.55;
		max-width: 56ch;
		margin: 26px 0 0;
		text-wrap: pretty;
	}

	.cob-id {
		margin-top: 64px;
		padding: 44px 40px;
		background: rgba(255, 255, 255, 0.03);
		border: 1px solid rgba(255, 255, 255, 0.1);
		border-radius: var(--r-xl);
	}
	.cob-id .lab {
		font-family: var(--font-mono);
		font-size: 11px;
		letter-spacing: 0.14em;
		text-transform: uppercase;
		color: rgba(250, 250, 247, 0.45);
		margin-bottom: 24px;
		display: flex;
		align-items: center;
		gap: 8px;
	}
	.cob-id .lab .es {
		color: #6e8ff2;
		font-weight: 300;
	}

	.cta {
		display: flex;
		gap: 12px;
		margin-top: 44px;
	}

	.demo-band {
		padding: 88px 0;
		background: var(--bg);
	}
	.demo-wrap {
		max-width: 800px;
		margin: 0 auto;
	}
	.demo-intro {
		max-width: 800px;
		margin: 0 auto 24px;
		text-align: center;
	}
	.demo-intro h2 {
		font-size: 28px;
		font-weight: 600;
		letter-spacing: -0.018em;
		margin: 12px 0 0;
	}
	.demo-intro p {
		font-size: 15px;
		color: var(--fg-3);
		margin: 8px 0 0;
	}
</style>
