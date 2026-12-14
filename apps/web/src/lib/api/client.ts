import { ApiError, networkError, parseErrorResponse } from "./errors";

/**
 * Thin fetch wrapper. Will be replaced by (or wrap) openapi-fetch with types generated from
 * contracts/openapi.yaml once A's contract PR merges; the call sites keep the same shape.
 */

export interface ClientOptions {
  baseUrl: string;
  getToken: () => string | null;
  onUnauthorized?: () => void;
}

export interface Client {
  get<T>(path: string): Promise<T>;
  post<T>(path: string, body?: unknown): Promise<T>;
  /** multipart/form-data upload (the browser sets the boundary header) */
  postForm<T>(path: string, form: FormData): Promise<T>;
  /** Binary download such as a PDF export. */
  getBlob(path: string, accept?: string): Promise<Blob>;
}

export function createClient({ baseUrl, getToken, onUnauthorized }: ClientOptions): Client {
  const base = baseUrl.replace(/\/+$/, "");

  async function send(method: "GET" | "POST", path: string, accept: string, body?: unknown, form?: FormData): Promise<Response> {
    if (!path.startsWith("/") || path.startsWith("//")) {
      throw new TypeError(`API path must be relative to the ledger base, got ${path}`);
    }
    const headers = new Headers({ accept });
    const token = getToken();
    if (token) headers.set("authorization", `Bearer ${token}`);
    if (body !== undefined) headers.set("content-type", "application/json");

    let res: Response;
    try {
      res = await fetch(`${base}${path}`, {
        method,
        headers,
        body: form ?? (body === undefined ? undefined : JSON.stringify(body)),
      });
    } catch (cause) {
      throw networkError(cause);
    }

    if (!res.ok) {
      const err = await parseErrorResponse(res);
      if (res.status === 401) onUnauthorized?.();
      throw err;
    }
    return res;
  }

  async function request<T>(method: "GET" | "POST", path: string, body?: unknown, form?: FormData): Promise<T> {
    const res = await send(method, path, "application/json", body, form);
    if (res.status === 204) return undefined as T;
    try {
      return (await res.json()) as T;
    } catch {
      throw new ApiError(res.status, "UNEXPECTED_RESPONSE", "Response was not JSON");
    }
  }

  return {
    get: (path) => request("GET", path),
    post: (path, body) => request("POST", path, body),
    postForm: (path, form) => request("POST", path, undefined, form),
    getBlob: async (path, accept = "application/pdf") => (await send("GET", path, accept)).blob(),
  };
}
