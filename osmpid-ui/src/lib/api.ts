/* ============================================================
   OSMPID service client.

   Thin fetch wrappers around the osmpid-service HTTP API. All
   validation/generation logic lives behind these endpoints — the
   UI never re-implements it.

   Calls go to the same-origin `/api` proxy (see
   src/routes/api/[...path]/+server.ts), which forwards to the
   service at the runtime `OSMPID_API_BASE`. This avoids baking the
   API URL into the client bundle and removes any CORS reliance.
   ============================================================ */

import type { ElementType, Tag } from './osmpid';

/** Same-origin proxy mount point. */
export const API_BASE = '/api';

export type ValidationStatus = 'unchanged' | 'changed' | 'deleted' | 'unknown' | 'malformed';

export interface ChangedReason {
	version_changed: boolean;
	child_changed: boolean;
	tag_changed: boolean;
}

/** Mirrors osmpid-service `ValidationResult` (only `status` is guaranteed). */
export interface ValidationResult {
	status: ValidationStatus;
	persistent_id?: string;
	element_type?: ElementType;
	element_id?: number;
	version?: number;
	latest_child_timestamp?: string | null;
	changed_reason?: ChangedReason;
}

export interface ValidateResponse {
	/** Parsed JSON body. */
	body: ValidationResult;
	/** HTTP status code, e.g. 200 or 422. */
	httpStatus: number;
	/** "200 OK" / "422 Unprocessable Entity" — for the design's status line. */
	httpText: string;
	/** `Last-Modified` response header, if present. */
	lastModified: string | null;
}

/** Mirrors osmpid-service `GenerateResponse`. */
export interface GenerateResponse {
	persistent_id: string;
	element_type: ElementType;
	element_id: number;
	version: number;
	latest_child_timestamp?: string | null;
	tags?: { key: string; value: string | null }[];
}

export interface ApiError {
	error: string;
	detail?: string;
}

const STATUS_TEXT: Record<number, string> = {
	200: '200 OK',
	404: '404 Not Found',
	422: '422 Unprocessable Entity'
};

function statusText(status: number, fallback: string): string {
	return STATUS_TEXT[status] ?? `${status} ${fallback}`.trim();
}

/** `GET /validate?id=…` — never throws on a 422 (malformed is a valid outcome). */
export async function validateOsmpid(id: string): Promise<ValidateResponse> {
	const url = `${API_BASE}/validate?id=${encodeURIComponent(id)}`;
	const res = await fetch(url, { headers: { Accept: 'application/json' } });
	const body = (await res.json()) as ValidationResult;
	return {
		body,
		httpStatus: res.status,
		httpText: statusText(res.status, res.statusText),
		lastModified: res.headers.get('Last-Modified')
	};
}

export class GenerateError extends Error {
	httpStatus: number;
	payload: ApiError;
	constructor(httpStatus: number, payload: ApiError) {
		super(payload.detail || payload.error || `Request failed (${httpStatus})`);
		this.name = 'GenerateError';
		this.httpStatus = httpStatus;
		this.payload = payload;
	}
}

/** `GET /generate?type=…&id=…&tags=…`. Throws `GenerateError` on 404/422. */
export async function generateOsmpid(
	type: ElementType,
	id: string,
	tags: Tag[]
): Promise<GenerateResponse> {
	const params = new URLSearchParams({ type, id });
	const tagParam = tags
		.filter((t) => t.k.trim())
		.map((t) => (t.v && t.v.trim() ? `${t.k.trim()}=${t.v.trim()}` : t.k.trim()))
		.join(',');
	if (tagParam) params.set('tags', tagParam);

	const res = await fetch(`${API_BASE}/generate?${params.toString()}`, {
		headers: { Accept: 'application/json' }
	});
	if (!res.ok) {
		let payload: ApiError = { error: 'request_failed' };
		try {
			payload = (await res.json()) as ApiError;
		} catch {
			/* non-JSON error body */
		}
		throw new GenerateError(res.status, payload);
	}
	return (await res.json()) as GenerateResponse;
}
