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

const MAX_MESSAGE = 300;
const CODE_BY_STATUS: Record<number, string> = {
  401: "UNAUTHENTICATED",
  403: "FORBIDDEN",
  404: "NOT_FOUND",
  409: "CONFLICT",
  422: "VALIDATION_ERROR",
};

const clip = (m: string) => (m.length > MAX_MESSAGE ? `${m.slice(0, MAX_MESSAGE - 1)}…` : m);

/**
 * INTERIM: A's ledger still answers with FastAPI's {"detail": ...} instead of the contract's error
 * body (reported to A). Read it into the same ApiError so screens show the server's words. Remove
 * once every ledger error uses section 3.4's shape.
 */
function fromFastApiDetail(status: number, detail: unknown): ApiError | null {
  const code = CODE_BY_STATUS[status] ?? (status >= 500 ? "SERVER_ERROR" : "REQUEST_FAILED");
  // FastAPI's own answer for a path or method it does not have: the feature is not on this server yet
  if (status === 405 || (status === 404 && detail === "Not Found")) return new ApiError(status, "NOT_ON_SERVER", String(detail));
  if (typeof detail === "string") return new ApiError(status, code, clip(detail));
  if (Array.isArray(detail) && detail.length > 0 && detail.every((d) => isRecord(d) && typeof d.msg === "string")) {
    const items = detail as { msg: string; loc?: unknown }[];
    const fields = items
      .map((d) => (Array.isArray(d.loc) ? d.loc.filter((x) => x !== "body").join(".") : ""))
      .filter((f) => f !== "");
    return new ApiError(status, "VALIDATION_ERROR", clip(items.map((d) => d.msg).join("; ")), { fields });
  }
  return null;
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
    const legacy = isRecord(body) && "detail" in body ? fromFastApiDetail(res.status, body.detail) : null;
    return legacy ?? new ApiError(res.status, "UNEXPECTED_RESPONSE", `HTTP ${res.status}`);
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
