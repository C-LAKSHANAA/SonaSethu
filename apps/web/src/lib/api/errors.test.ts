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

describe("parseErrorResponse: A's FastAPI {detail} bodies (until the ledger uses the contract's error body)", () => {
  const res = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

  it.each([
    [401, "UNAUTHENTICATED"],
    [403, "FORBIDDEN"],
    [404, "NOT_FOUND"],
    [409, "CONFLICT"],
    [422, "VALIDATION_ERROR"],
    [500, "SERVER_ERROR"],
  ])("detail string with HTTP %i reads as %s, keeping the server's words", async (status, code) => {
    const e = await parseErrorResponse(res(status, { detail: "Invalid OTP" }));
    expect([e.status, e.code, e.message]).toEqual([status, code, "Invalid OTP"]);
  });

  it("a FastAPI validation list becomes one message and a field list", async () => {
    const e = await parseErrorResponse(
      res(422, {
        detail: [
          { loc: ["body", "code"], msg: "Code must be 6 digits", type: "value_error" },
          { loc: ["body", "phone_number"], msg: "field required", type: "missing" },
        ],
      }),
    );
    expect(e.code).toBe("VALIDATION_ERROR");
    expect(e.message).toBe("Code must be 6 digits; field required");
    expect(e.details).toEqual({ fields: ["code", "phone_number"] });
  });

  it("the contract's error body still wins when both are present", async () => {
    const e = await parseErrorResponse(res(409, { error: { code: "DISPUTED", message: "Under dispute", details: {} }, detail: "x" }));
    expect(e.code).toBe("DISPUTED");
  });

  it("a very long detail is cut, so a server stack trace never fills the screen", async () => {
    const e = await parseErrorResponse(res(500, { detail: "x".repeat(2000) }));
    expect(e.message.length).toBeLessThanOrEqual(300);
  });

  it("anything else is still an unexpected response", async () => {
    expect((await parseErrorResponse(res(500, { detail: { nested: 1 } }))).code).toBe("UNEXPECTED_RESPONSE");
    expect((await parseErrorResponse(res(502, "<html>"))).code).toBe("UNEXPECTED_RESPONSE");
  });
});

describe("a route the server does not have yet is not the same as 'not found'", () => {
  const res = (status: number, body: unknown) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });
  it("FastAPI's own 404 for an unknown path reads as NOT_ON_SERVER", async () => {
    expect((await parseErrorResponse(res(404, { detail: "Not Found" }))).code).toBe("NOT_ON_SERVER");
  });
  it("405 Method Not Allowed reads as NOT_ON_SERVER", async () => {
    expect((await parseErrorResponse(res(405, { detail: "Method Not Allowed" }))).code).toBe("NOT_ON_SERVER");
  });
  it("a real 'Job not found' stays NOT_FOUND, with the server's words", async () => {
    const e = await parseErrorResponse(res(404, { detail: "Job not found" }));
    expect([e.code, e.message]).toEqual(["NOT_FOUND", "Job not found"]);
  });
  it("the contract's own NOT_FOUND error body is left alone", async () => {
    expect((await parseErrorResponse(res(404, { error: { code: "NOT_FOUND", message: "Not Found" } }))).code).toBe("NOT_FOUND");
  });
});
