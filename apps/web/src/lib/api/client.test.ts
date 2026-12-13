import { afterEach, describe, expect, it, vi } from "vitest";
import { createClient } from "./client";
import { ApiError } from "./errors";

afterEach(() => vi.restoreAllMocks());

describe("createClient (real API mode)", () => {
  it("sends JSON with the bearer token to base + path", async () => {
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValue(new Response(JSON.stringify({ ok: 1 }), { status: 200 }));
    const api = createClient({ baseUrl: "http://ledger.test/", getToken: () => "TKN" });
    await expect(api.post("/auth/verify", { phone: "+919876543210", code: "123456" })).resolves.toEqual({ ok: 1 });

    const [url, init] = fetchMock.mock.calls[0]!;
    expect(url).toBe("http://ledger.test/auth/verify");
    expect(init?.method).toBe("POST");
    expect(new Headers(init?.headers).get("authorization")).toBe("Bearer TKN");
    expect(new Headers(init?.headers).get("content-type")).toBe("application/json");
    expect(init?.body).toBe('{"phone":"+919876543210","code":"123456"}');
  });

  it("omits Authorization when there is no token", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 200 }));
    await createClient({ baseUrl: "http://x", getToken: () => null }).get("/jobs");
    expect(new Headers(fetchMock.mock.calls[0]![1]?.headers).has("authorization")).toBe(false);
  });

  it("throws ApiError with the contract code on non-2xx", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ error: { code: "FORBIDDEN_ROLE", message: "no", details: {} } }), {
        status: 403,
      }),
    );
    const err = (await createClient({ baseUrl: "http://x", getToken: () => "t" }).get("/jobs").catch((e: ApiError) => e)) as ApiError;
    expect(err).toBeInstanceOf(ApiError);
    expect(err.code).toBe("FORBIDDEN_ROLE");
  });

  it("calls onUnauthorized for 401 so the app can log out", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(JSON.stringify({ error: { code: "UNAUTHORIZED", message: "x", details: {} } }), { status: 401 }),
    );
    const onUnauthorized = vi.fn();
    await createClient({ baseUrl: "http://x", getToken: () => "t", onUnauthorized }).get("/me/account").catch(() => {});
    expect(onUnauthorized).toHaveBeenCalledOnce();
  });

  it("maps a network failure to NETWORK_ERROR", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValue(new TypeError("Failed to fetch"));
    const err = (await createClient({ baseUrl: "http://x", getToken: () => null }).get("/jobs").catch((e: ApiError) => e)) as ApiError;
    expect(err.code).toBe("NETWORK_ERROR");
  });

  it("rejects absolute URLs so a token is never sent to another host", async () => {
    const api = createClient({ baseUrl: "http://x", getToken: () => "t" });
    await expect(api.get("https://evil.example/jobs")).rejects.toThrow(/relative/);
    await expect(api.get("//evil.example/jobs")).rejects.toThrow(/relative/);
  });

  it("uploads multipart without forcing a JSON content type", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(new Response("{}", { status: 200 }));
    const form = new FormData();
    form.set("kind", "SCALE_PHOTO");
    await createClient({ baseUrl: "http://x", getToken: () => "t" }).postForm("/evidence", form);
    const init = fetchMock.mock.calls[0]![1]!;
    expect(init.body).toBe(form);
    expect(new Headers(init.headers).has("content-type")).toBe(false);
  });

  it("downloads binary (PDF) with auth and maps errors the same way", async () => {
    const pdf = new Uint8Array([0x25, 0x50, 0x44, 0x46]); // %PDF
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(new Response(pdf, { status: 200, headers: { "content-type": "application/pdf" } }))
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ error: { code: "NOT_FOUND", message: "x", details: {} } }), { status: 404 }),
      );
    const api = createClient({ baseUrl: "http://x", getToken: () => "t" });
    const blob = await api.getBlob("/me/export");
    expect(new Uint8Array(await blob.arrayBuffer())).toEqual(pdf);
    expect(new Headers(fetchMock.mock.calls[0]![1]?.headers).get("accept")).toBe("application/pdf");
    const err = (await api.getBlob("/me/export").catch((e: ApiError) => e)) as ApiError;
    expect(err.code).toBe("NOT_FOUND");
  });
});

