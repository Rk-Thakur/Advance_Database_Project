/**
 * Production: same origin (Uvicorn serves the SPA).
 * Development: call FastAPI directly on :8000 (CORS enabled in api/main.py).
 * Override with VITE_API_URL in frontend/.env.development if needed.
 */
export function apiOrigin(): string {
  if (import.meta.env.PROD) return "";
  const fromEnv = import.meta.env.VITE_API_URL?.replace(/\/$/, "");
  if (fromEnv) return fromEnv;
  return "http://127.0.0.1:8000";
}

export async function apiRequest(path: string, init?: RequestInit): Promise<unknown> {
  const url = `${apiOrigin()}${path}`;
  const res = await fetch(url, {
    headers: { Accept: "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  const text = await res.text();
  let body: unknown;
  try {
    body = text ? JSON.parse(text) : null;
  } catch {
    body = text;
  }
  if (!res.ok) {
    const msg = typeof body === "string" ? body : JSON.stringify(body, null, 2);
    throw new Error(`${res.status} ${res.statusText}\n${msg}`);
  }
  return body;
}

export function docsUrl(): string {
  return import.meta.env.DEV ? `${apiOrigin()}/docs` : "/docs";
}
