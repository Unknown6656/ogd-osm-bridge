<script lang="ts">
	import { GitCommitVertical, GitFork, Tags, ScanSearch, Sparkles } from '@lucide/svelte';
	import Anatomy from './Anatomy.svelte';
	import SpecimenLegend from './SpecimenLegend.svelte';
	import CodeBlock from './CodeBlock.svelte';
	import { PART_DOCS, highlightJSON } from '$lib/osmpid';

	function reqColor(req: string): string {
		return req === 'required' ? 'var(--accent)' : req === 'optional' ? 'var(--fg-4)' : 'var(--warning)';
	}

	const curlHtml =
		'<span class="c-method">GET</span> /validate?id=way%2F2641352539%407%3B2026-03-12T10%3A15%3A00Z%3Famenity\n' +
		'<span class="c-com"># decoded → way/2641352539@7;2026-03-12T10:15:00Z?amenity</span>';

	const jsonChanged = highlightJSON({
		status: 'changed',
		permanent_id: 'way/2641352539@8;2026-03-28T14:22:00Z?amenity',
		element_type: 'way',
		element_id: 2641352539,
		version: 8,
		latest_child_timestamp: '2026-03-28T14:22:00Z',
		changed_reason: { version_changed: true, child_changed: true, tag_changed: false }
	});
</script>

<style>
	/* Desktop: text + table side by side. Mobile: stack into a single column. */
	.outcomes-col {
		grid-template-columns: 0.8fr 1.2fr;
	}
	@media (max-width: 980px) {
		.outcomes-col {
			grid-template-columns: 1fr;
			gap: 32px;
		}
	}

	/* Desktop: request + response code blocks side by side. Mobile: stack. */
	.api-col {
		grid-template-columns: 1fr 1fr;
	}
	@media (max-width: 980px) {
		.api-col {
			grid-template-columns: 1fr;
			gap: 32px;
		}
	}
</style>

<!-- CONCEPT -->
<section id="concept" class="section-pad">
	<div class="wrap">
		<div class="two-col">
			<div>
				<span class="eyebrow"><span class="es">/</span> The problem</span>
				<h2 style="font-size:36px;font-weight:600;letter-spacing:-0.02em;margin:14px 0 0;line-height:1.1">
					A stable handle for a moving target
				</h2>
				<div class="prose" style="margin-top:18px">
					<p>
						OSM identifiers like <code>node/2641352539</code> are <strong>source-local</strong> — they
						name a record inside one system. They say nothing about whether the thing they point at still
						means what it meant when you stored it.
					</p>
					<p>
						An <strong>OSM Persistent ID</strong> closes that gap. It combines the source-local reference
						with version and timestamp semantics, so a service can decide — using only current OSM data —
						whether the referenced object has meaningfully changed since you recorded it.
					</p>
					<p>No historical snapshots, no diff history, no attic data. The check relies only on what OSM serves today.</p>
				</div>
			</div>
			<div>
				<span class="eyebrow"><span class="es">/</span> Anatomy · 3.1</span>
				<div style="margin-top:18px;border-top:1px solid var(--border-2)">
					{#each PART_DOCS as d}
						<div
							class="li"
							style="display:grid;grid-template-columns:12px 1fr;gap:14px;padding:16px 0;border-bottom:1px solid var(--border-1)"
						>
							<span style="width:10px;height:10px;border-radius:2px;background:{d.color};margin-top:6px"></span>
							<div>
								<div style="display:flex;align-items:baseline;gap:10px;flex-wrap:wrap">
									<span style="font-family:var(--font-mono);font-size:14px;font-weight:600;color:var(--fg-1)">{d.name}</span>
									<span
										style="font-family:var(--font-mono);font-size:10px;letter-spacing:0.1em;text-transform:uppercase;color:{reqColor(d.req)}"
										>{d.req}</span
									>
								</div>
								<p style="font-size:13.5px;color:var(--fg-2);line-height:1.55;margin:6px 0 0">{d.desc}</p>
							</div>
						</div>
					{/each}
				</div>
			</div>
		</div>
	</div>
</section>

<hr class="rule" />

<!-- HOW IT WORKS -->
<section class="section-pad alt">
	<div class="wrap">
		<div class="section-head" style="margin:0 auto 40px;text-align:center;max-width:680px">
			<span class="eyebrow" style="justify-content:center"><span class="es">/</span> Handling · 4</span>
			<h2 style="font-size:36px;font-weight:600;letter-spacing:-0.02em;margin:14px 0 0;line-height:1.1">
				Three signals decide if an ID has changed
			</h2>
			<p class="lead" style="margin-top:14px">
				Resolve the object by type and id, then walk three checks in order. Any one of them flips the
				reference to <em>changed</em>.
			</p>
		</div>
		<div class="grid-3">
			<div class="cell">
				<GitCommitVertical class="ic" />
				<div class="num">01</div>
				<h3>Version</h3>
				<p>
					Fetch the current object and compare its <code style="font-family:var(--font-mono);font-size:0.9em">version</code>
					with the stored one. A higher version is the first and cheapest signal of change.
				</p>
			</div>
			<div class="cell">
				<GitFork class="ic" />
				<div class="num">02</div>
				<h3>Recursive child check</h3>
				<p>
					A way recurses into its member nodes; a relation into all members, ways and relations alike. If
					any child's timestamp is newer than
					<code style="font-family:var(--font-mono);font-size:0.9em">latest_child_timestamp</code>, the
					object changed. Cycles are guarded by tracking visited elements.
				</p>
			</div>
			<div class="cell">
				<Tags class="ic" />
				<div class="num">03</div>
				<h3>Tag presence</h3>
				<p>
					If the OSMPID pins tag keys or values, those must still be present. A vanished
					<code style="font-family:var(--font-mono);font-size:0.9em">amenity</code> key means the object
					changed semantically — even at the same version.
				</p>
			</div>
		</div>
	</div>
</section>

<hr class="rule" />

<!-- ANATOMY DEEP DIVE -->
<section id="anatomy" class="section-pad">
	<div class="wrap">
		<div class="section-head" style="margin-bottom:44px">
			<span class="eyebrow"><span class="es">/</span> The motif</span>
			<h2 style="font-size:36px;font-weight:600;letter-spacing:-0.02em;margin:14px 0 0;line-height:1.1">
				Read an OSMPID at a glance
			</h2>
			<p class="lead" style="margin-top:14px">
				Every part carries meaning. Main parts are separated by a semicolon; the version is appended to
				the id with <code>@</code>; tags follow a <code>?</code>, url-encoded and joined by <code>&amp;</code>.
			</p>
		</div>
		<div
			style="background:var(--surface);border:1px solid var(--border-1);border-radius:var(--r-lg);box-shadow:var(--shadow-1);padding:56px 32px"
		>
			<div class="specimen" style="display:flex;flex-direction:column;align-items:center">
				<Anatomy
					value="way/2641352539@7;2026-03-12T10:15:00Z?amenity"
					interactive={false}
					fontSize="clamp(20px, 3.2vw, 38px)"
				/>
				<SpecimenLegend />
			</div>
		</div>
	</div>
</section>

<hr class="rule" />

<!-- OUTCOMES -->
<section id="outcomes" class="section-pad alt">
	<div class="wrap">
		<div class="two-col outcomes-col">
			<div class="section-head">
				<span class="eyebrow"><span class="es">/</span> Outcomes · 6</span>
				<h2 style="font-size:36px;font-weight:600;letter-spacing:-0.02em;margin:14px 0 0;line-height:1.1">
					Five answers, one request
				</h2>
				<p class="lead" style="margin-top:14px">
					The validate endpoint always returns a definite verdict. Only an unparseable string is an error;
					every real-world object state resolves with <code>200 OK</code>.
				</p>
			</div>
			<div style="background:var(--surface);border:1px solid var(--border-1);border-radius:var(--r-lg);padding:8px 16px">
				<table class="otable">
					<thead><tr><th>Result</th><th>Status</th><th>Reason</th></tr></thead>
					<tbody>
						<tr>
							<td class="st"><span class="status-badge unchanged" style="font-size:10px;padding:3px 9px"><span class="d"></span>Unchanged</span></td>
							<td><span class="http">200 OK</span></td>
							<td>Version, children and tags all match.</td>
						</tr>
						<tr>
							<td class="st"><span class="status-badge changed" style="font-size:10px;padding:3px 9px"><span class="d"></span>Changed</span></td>
							<td><span class="http">200 OK</span></td>
							<td>Version, a child element or a tag changed. A new OSMPID is returned.</td>
						</tr>
						<tr>
							<td class="st"><span class="status-badge deleted" style="font-size:10px;padding:3px 9px"><span class="d"></span>Deleted</span></td>
							<td><span class="http">200 OK</span></td>
							<td>The object is no longer visible.</td>
						</tr>
						<tr>
							<td class="st"><span class="status-badge unknown" style="font-size:10px;padding:3px 9px"><span class="d"></span>Unknown</span></td>
							<td><span class="http">200 OK</span></td>
							<td>This type + id never existed.</td>
						</tr>
						<tr>
							<td class="st"><span class="status-badge malformed" style="font-size:10px;padding:3px 9px"><span class="d"></span>Malformed</span></td>
							<td><span class="http">422</span></td>
							<td>The string failed to parse.</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>
	</div>
</section>

<hr class="rule" />

<!-- API -->
<section id="api" class="section-pad">
	<div class="wrap">
		<div class="section-head" style="margin-bottom:36px">
			<span class="eyebrow"><span class="es">/</span> API · 6</span>
			<h2 style="font-size:36px;font-weight:600;letter-spacing:-0.02em;margin:14px 0 0;line-height:1.1">
				A lightweight HTTP endpoint
			</h2>
			<p class="lead" style="margin-top:14px">
				One <code>GET</code>, one url-encoded id. The response carries a <code>Last-Modified</code> header
				with the computed latest timestamp — ready to become the next <code>latest_child_timestamp</code>.
			</p>
		</div>
		<div class="two-col api-col" style="align-items:stretch">
			<CodeBlock title="request · curl" html={curlHtml} />
			<CodeBlock title="200 OK · application/json" html={jsonChanged} />
		</div>
	</div>
</section>

<!-- CTA -->
<section class="section-pad-sm" style="border-top:1px solid var(--border-1)">
	<div class="wrap" style="display:flex;align-items:center;justify-content:space-between;gap:24px;flex-wrap:wrap">
		<div>
			<h2 style="font-size:28px;font-weight:600;letter-spacing:-0.018em;margin:0">Try it on your own references</h2>
			<p style="font-size:15px;color:var(--fg-2);margin:8px 0 0">
				Validate a stored ID, or generate a fresh OSMPID for any element.
			</p>
		</div>
		<div style="display:flex;gap:12px">
			<a class="btn btn-primary btn-lg" href="/validate"><ScanSearch class="i" />Validate</a>
			<a class="btn btn-secondary btn-lg" href="/generate"><Sparkles class="i" />Generate</a>
		</div>
	</div>
</section>
