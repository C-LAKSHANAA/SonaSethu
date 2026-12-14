/** Section 3.4: every non-2xx body is { error: { code, message, details } }. */

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    public readonly code: string,
    message: string,
    public readonly details: Record<string, unknown> = {},
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const UPPER_SNAKE = /^[A-Z][A-Z0-9]*(?:_[A-Z0-9]+)*$/;

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

export async function parseErrorResponse(res: Response): Promise<ApiError> {
  let body: unknown;
  try {
    body = await res.json();
  } catch {
    return new ApiError(res.status, "UNEXPECTED_RESPONSE", `HTTP ${res.status}`);
  }
  const e = isRecord(body) ? body.error : undefined;
  if (!isRecord(e) || typeof e.code !== "string" || !UPPER_SNAKE.test(e.code)) {
    return new ApiError(res.status, "UNEXPECTED_RESPONSE", `HTTP ${res.status}`);
  }
  const message = typeof e.message === "string" ? e.message : e.code;
  const details = isRecord(e.details) ? e.details : {};
  return new ApiError(res.status, e.code, message, details);
}

/** Network failure (offline, DNS, CORS) mapped to the same error type the UI handles. */
export function networkError(cause: unknown): ApiError {
  const err = new ApiError(0, "NETWORK_ERROR", "Could not reach the server");
  (err as Error & { cause?: unknown }).cause = cause;
  return err;
}
