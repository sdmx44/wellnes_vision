const configuredBaseUrl =
  process.env.NEXT_PUBLIC_API_BASE_URL?.trim() ||
  process.env.NEXT_PUBLIC_API_URL?.trim() ||
  "http://localhost:8000";

/** FastAPI origin, without a trailing slash (defaults to the local server). */
export const API_BASE_URL = configuredBaseUrl.replace(/\/+$/, "");

/** Version prefix used by every functional FastAPI route. */
export const API_PREFIX = "/api/v1";

/** Absolute origin + version prefix. */
export const API_ROOT = `${API_BASE_URL}${API_PREFIX}`;

function normalizePath(path: string): string {
  return path.startsWith("/") ? path : `/${path}`;
}

/** Build an absolute URL on the API origin (docs, downloads, health, ...). */
export function buildApiUrl(path: string): string {
  return `${API_BASE_URL}${normalizePath(path)}`;
}

/** Build a versioned path such as `/api/v1/analysis/image/upload`. */
export function buildApiEndpoint(path: string): string {
  return `${API_PREFIX}${normalizePath(path)}`;
}
