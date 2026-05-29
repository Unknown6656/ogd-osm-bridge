/* ============================================================
   Same-origin proxy to the osmpid-service.

   The browser calls `/api/validate` and `/api/generate` on the UI
   origin; this handler forwards them to OSMPID_API_BASE, read at
   *runtime* (no rebuild needed to retarget). This keeps a single
   image promotable across environments and removes any CORS or
   public-API-URL requirement — the service URL stays internal.
   ============================================================ */

import { env } from '$env/dynamic/private';
import { error } from '@sveltejs/kit';
import type { RequestHandler } from './$types';

function apiBase(): string {
	return (env.OSMPID_API_BASE ?? 'http://localhost:8000').replace(/\/$/, '');
}

export const GET: RequestHandler = async ({ params, url, fetch }) => {
	const target = `${apiBase()}/${params.path}${url.search}`;

	let upstream: Response;
	try {
		upstream = await fetch(target, { headers: { Accept: 'application/json' } });
	} catch (e) {
		// Upstream unreachable — surface a 502 the client can show.
		throw error(502, `osmpid-service unreachable: ${e instanceof Error ? e.message : String(e)}`);
	}

	const body = await upstream.text();
	const headers = new Headers();
	const contentType = upstream.headers.get('content-type');
	if (contentType) headers.set('content-type', contentType);
	// Forward the computed timestamp header the validate UI surfaces.
	const lastModified = upstream.headers.get('last-modified');
	if (lastModified) headers.set('Last-Modified', lastModified);

	return new Response(body, { status: upstream.status, headers });
};
