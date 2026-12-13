import { describe, expect, it } from "vitest";
import { ApiError, parseErrorResponse } from "./errors";

const json = (body: unknown, status: number) =>
  new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

describe("parseErrorResponse (section 3.4 shape)", () => {
  it("reads code, message and details", async () => {
    const err = await parseErrorResponse(
      json(
        { error: { code: "READINGS_MISMATCH", message: "Readings differ", details: { difference_mg: 40 } } },
        409,
      ),
    );
    expect(err).toBeInstanceOf(ApiError);
    expect(err.status).toBe(409);
    expect(err.code).toBe("READINGS_MISMATCH");
    expect(err.message).toBe("Readings differ");
    expect(err.details).toEqual({ difference_mg: 40 });
  });

  it("defaults details to {} when missing", async () => {
    const err = await parseErrorResponse(json({ error: { code: "NOT_FOUND", message: "x" } }, 404));
    expect(err.details).toEqual({});
  });

  it("falls back to UNEXPECTED_RESPONSE for non-contract bodies", async () => {
    const err = await parseErrorResponse(new Response("<html>bad gateway</html>", { status: 502 }));
    expect(err.code).toBe("UNEXPECTED_RESPONSE");
    expect(err.status).toBe(502);
  });

  it("rejects a code that is not UPPER_SNAKE", async () => {
    const err = await parseErrorResponse(json({ error: { code: "oops", message: "x", details: {} } }, 400));
    expect(err.code).toBe("UNEXPECTED_RESPONSE");
  });

  it("does not trust a message that is not a string", async () => {
    const err = await parseErrorResponse(
      json({ error: { code: "VALIDATION_ERROR", message: { evil: true }, details: {} } }, 422),
    );
    expect(err.code).toBe("VALIDATION_ERROR");
    expect(typeof err.message).toBe("string");
  });
});
