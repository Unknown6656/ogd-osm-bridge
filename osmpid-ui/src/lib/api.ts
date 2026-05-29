/**
 * Typed HTTP client over the frozen OpenAPI contract
 * (see `contracts/openapi.yaml`, v0.1.0).
 *
 * Base URL defaults to the Prism mock server (port 4010) so the UI works
 * offline against `contracts/openapi.yaml` until WP-D ships. Override with
 * the `VITE_API_BASE` env var to point at the real service:
 *
 *     VITE_API_BASE=http://localhost:8000 pnpm run dev
 */

import type { components, paths } from "./api.d";

// ---- Re-exported response types --------------------------------------------

export type ValidationStatus = components["schemas"]["ValidationStatus"];
export type ElementType = components["schemas"]["ElementType"];
export type Tag = components["schemas"]["Tag"];
export type ChangedReason = components["schemas"]["ChangedReason"];
export type ValidationResult = components["schemas"]["ValidationResult"];
export type GenerateResponse = components["schemas"]["GenerateResponse"];
export type HealthResponse = components["schemas"]["HealthResponse"];
export type ErrorResponse = components["schemas"]["ErrorResponse"];

// ---- Configuration ---------------------------------------------------------

export const DEFAULT_API_BASE = "http://localhost:4000";

function apiBase(): string {
  // `import.meta.env` is replaced by Vite at build time.
  const fromEnv =
    (typeof import.meta !== "undefined" && import.meta.env?.VITE_API_BASE) ||
    process.env.VITE_API_BASE ||
    "";
  return (fromEnv || DEFAULT_API_BASE).replace(/\/+$/, "");
}

// ---- Error helpers ---------------------------------------------------------

export class ApiError extends Error {
  readonly status: number;
  readonly body: unknown;

  constructor(status: number, message: string, body: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.body = body;
  }
}

async function readJson<T>(res: Response): Promise<T> {
  const text = await res.text();
  if (!text) return {} as T;
  try {
    return JSON.parse(text) as T;
  } catch {
    throw new ApiError(res.status, `Non-JSON response from ${res.url}`, text);
  }
}

// ---- Endpoints -------------------------------------------------------------

/**
 * GET /validate?id=<url-encoded OSMPID>.
 *
 * Returns the parsed `ValidationResult` for any of the five outcomes —
 * including `malformed` (served by the API with HTTP 422). Only 5xx
 * upstream errors and network failures raise.
 */
export async function validate(id: string): Promise<ValidationResult> {
  const url = `${apiBase()}/validate?id=${encodeURIComponent(id)}`;
  const res = await fetch(url, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  // 200 and 422 both carry a ValidationResult body — 422 is the canonical
  // signal for `status: malformed` (see openapi.yaml).
  if (res.status === 200 || res.status === 422) {
    return readJson<ValidationResult>(res);
  }

  const body = await readJson<ErrorResponse>(res).catch(
    () => ({}) as ErrorResponse,
  );
  throw new ApiError(
    res.status,
    body.detail || body.error || `validate failed (HTTP ${res.status})`,
    body,
  );
}

/**
 * GET /generate?type=...&id=...&tags=...
 */
export async function generate(
  type: ElementType,
  id: number,
  tags?: string,
): Promise<GenerateResponse> {
  const params = new URLSearchParams({ type, id: String(id) });
  if (tags && tags.trim()) {
    params.set("tags", tags.trim());
  }
  const url = `${apiBase()}/generate?${params.toString()}`;
  const res = await fetch(url, {
    method: "GET",
    headers: { Accept: "application/json" },
  });

  if (!res.ok) {
    const body = await readJson<ErrorResponse>(res).catch(
      () => ({}) as ErrorResponse,
    );
    throw new ApiError(
      res.status,
      body.detail || body.error || `generate failed (HTTP ${res.status})`,
      body,
    );
  }
  return readJson<GenerateResponse>(res);
}

/** GET /healthz */
export async function health(): Promise<HealthResponse> {
  const res = await fetch(`${apiBase()}/healthz`, {
    method: "GET",
    headers: { Accept: "application/json" },
  });
  if (!res.ok) {
    throw new ApiError(
      res.status,
      `health check failed (HTTP ${res.status})`,
      null,
    );
  }
  return readJson<HealthResponse>(res);
}

// re-export paths for advanced consumers
export type { paths };
