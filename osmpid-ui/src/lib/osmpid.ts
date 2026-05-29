/* ============================================================
   OSMPID — client-side presentation helpers.

   This module deliberately contains NO validation or generation
   logic — those live in the osmpid-service API (see api.ts). The
   only logic here is the parsing/formatting needed to *render* an
   OSMPID string as the coloured "anatomy" motif, plus the static
   metadata (part docs, examples) the design surfaces.
   ============================================================ */

export type ElementType = 'node' | 'way' | 'relation';

export interface Tag {
	k: string;
	/** `null` → bare key (no `=value`). */
	v: string | null;
}

export interface ParsedId {
	raw: string;
	valid: boolean;
	error: string | null;
	type?: ElementType;
	id?: string;
	version?: number;
	timestamp?: string | null;
	tags?: Tag[];
}

/** Metadata for the five parts of an OSMPID — drives the anatomy colours. */
export const PARTS = {
	type: { cls: 't-type', color: 'var(--cat-type)', label: 'element_type', short: 'type' },
	id: { cls: 't-id', color: 'var(--cat-id)', label: 'element_id', short: 'id' },
	version: { cls: 't-version', color: 'var(--cat-version)', label: 'version', short: 'version' },
	ts: { cls: 't-ts', color: 'var(--cat-ts)', label: 'latest_child_timestamp', short: 'child_ts' },
	tags: { cls: 't-tags', color: 'var(--cat-tags)', label: 'tags', short: 'tags' }
} as const;

export type PartKey = keyof typeof PARTS;

/** Inverse (on-dark) swatch colours, keyed like PARTS. */
export const PART_COLORS_INV: Record<PartKey, string> = {
	type: '#6E8FF2',
	id: '#FAFAF7',
	version: '#F0935A',
	ts: '#7FD0A6',
	tags: '#BBA6EC'
};

export interface PartDoc {
	key: PartKey;
	color: string;
	name: string;
	req: 'required' | 'optional' | 'conditional';
	desc: string;
}

export const PART_DOCS: PartDoc[] = [
	{
		key: 'type',
		color: 'var(--cat-type)',
		name: 'element_type',
		req: 'required',
		desc: 'The OSM element class — node, way, or relation. Determines how deep the recursive child check must go.'
	},
	{
		key: 'id',
		color: 'var(--cat-id)',
		name: 'element_id',
		req: 'required',
		desc: "The OSM object's source-local numeric ID. Together with the type it locates the object in the OSM database."
	},
	{
		key: 'version',
		color: 'var(--cat-version)',
		name: 'version',
		req: 'required',
		desc: 'The object version at the time of recording, written @N. A differing current version is the first signal of change.'
	},
	{
		key: 'ts',
		color: 'var(--cat-ts)',
		name: 'latest_child_timestamp',
		req: 'conditional',
		desc: 'ISO-8601 UTC timestamp of the most recent child element, found by recursing the dependency tree. Omitted for nodes, which have no children.'
	},
	{
		key: 'tags',
		color: 'var(--cat-tags)',
		name: 'tags',
		req: 'optional',
		desc: "url-encoded key[=value] pairs that pin the semantic meaning. If an expected key disappears, the object is considered semantically changed."
	}
];

/** Curated example IDs surfaced in the demo / tools. Each maps to a
 *  distinct validate outcome against live OSM so the picker showcases
 *  the full range of statuses (unchanged / changed / deleted / malformed). */
export const EXAMPLES: string[] = [
	'relation/17175264@2;2024-03-03T22:28:57Z',
	'relation/17175264@1',
	'relation/7175162@2',
	'way/105031896@1?name',
	'node/1156859279@1;2011-02-16T22:08:09Z',
	'way/0@x'
];

// PERSISTENT_ID := TYPE "/" id "@" version [";" ISO] ["?" TAGS]
const RE =
	/^(node|way|relation)\/(\d+)@(\d+)(?:;([0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z))?(?:\?(.*))?$/;

function safeDecode(x: string): string {
	try {
		return decodeURIComponent(x);
	} catch {
		return x;
	}
}

function safeEncode(x: string): string {
	return encodeURIComponent(x);
}

/** Parse an OSMPID string for *display* (colourised anatomy). */
export function parse(raw: string): ParsedId {
	const s = (raw || '').trim();
	const out: ParsedId = { raw: s, valid: false, error: null };
	if (!s) {
		out.error = 'empty';
		return out;
	}
	const m = s.match(RE);
	if (!m) {
		out.error = 'syntax';
		return out;
	}
	out.valid = true;
	out.type = m[1] as ElementType;
	out.id = m[2];
	out.version = parseInt(m[3], 10);
	out.timestamp = m[4] || null;
	out.tags = [];
	if (m[5] != null && m[5] !== '') {
		for (const p of m[5].split('&')) {
			if (p === '') continue;
			const eq = p.indexOf('=');
			if (eq === -1) {
				out.tags.push({ k: safeDecode(p), v: null });
			} else {
				out.tags.push({ k: safeDecode(p.slice(0, eq)), v: safeDecode(p.slice(eq + 1)) });
			}
		}
	}
	return out;
}

/** Build an OSMPID string from parts (used for the live generate preview). */
export function build(p: {
	type: ElementType;
	id: string;
	version: string | number;
	timestamp?: string | null;
	tags?: Tag[];
}): string {
	let s = `${p.type}/${p.id}@${p.version}`;
	if (p.timestamp) s += `;${p.timestamp}`;
	const tags = (p.tags || []).filter((t) => t && t.k);
	if (tags.length) {
		s +=
			'?' +
			tags
				.map((t) => (t.v == null || t.v === '' ? safeEncode(t.k) : `${safeEncode(t.k)}=${safeEncode(t.v)}`))
				.join('&');
	}
	return s;
}

export interface AnatomyToken {
	kind: 'tok' | 'punc';
	cls?: string;
	label?: string;
	text: string;
	slash?: boolean;
}

/** Break a parsed id into the ordered token stream the Anatomy renders. */
export function anatomyTokens(p: ParsedId): AnatomyToken[] {
	if (!p || !p.valid) return [];
	const tok = (cls: string, text: string, label: string): AnatomyToken => ({
		kind: 'tok',
		cls,
		text,
		label
	});
	const punc = (text: string, slash = false): AnatomyToken => ({ kind: 'punc', text, slash });

	const out: AnatomyToken[] = [];
	out.push(tok(PARTS.type.cls, p.type!, PARTS.type.label));
	out.push(punc('/', true));
	out.push(tok(PARTS.id.cls, p.id!, PARTS.id.label));
	out.push(punc('@'));
	out.push(tok(PARTS.version.cls, String(p.version), PARTS.version.label));
	if (p.timestamp) {
		out.push(punc(';'));
		out.push(tok(PARTS.ts.cls, p.timestamp, PARTS.ts.label));
	}
	if (p.tags && p.tags.length) {
		out.push(punc('?'));
		p.tags.forEach((t, i) => {
			if (i > 0) out.push(punc('&'));
			out.push(tok(PARTS.tags.cls, t.k, 'tag key'));
			if (t.v != null) {
				out.push(punc('='));
				out.push(tok(PARTS.tags.cls, t.v, 'tag value'));
			}
		});
	}
	return out;
}

/** Render a JSON value to HTML with the design's syntax-colour classes. */
export function highlightJSON(obj: unknown): string {
	const json = JSON.stringify(obj, null, 2)
		.replace(/&/g, '&amp;')
		.replace(/</g, '&lt;')
		.replace(/>/g, '&gt;');
	return json.replace(
		/("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+(?:\.\d*)?(?:[eE][+-]?\d+)?)/g,
		(match) => {
			let cls = 'c-num';
			if (/^"/.test(match)) {
				cls = /:$/.test(match) ? 'c-key' : 'c-str';
			} else if (/true|false/.test(match)) {
				cls = 'c-bool';
			} else if (/null/.test(match)) {
				cls = 'c-com';
			}
			return `<span class="${cls}">${match}</span>`;
		}
	);
}
