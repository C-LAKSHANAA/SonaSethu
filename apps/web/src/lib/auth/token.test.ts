import { describe, expect, it } from "vitest";
import { parseToken } from "./token";

const b64url = (o: unknown) =>
  btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(o)))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
const jwt = (payload: unknown) => `${b64url({ alg: "HS256", typ: "JWT" })}.${b64url(payload)}.sig`;

const PARTY = "3f2b8c1e-4d5a-4b6c-8d7e-9f0a1b2c3d4e";
const NOW = 1_800_000_000; // seconds

describe("parseToken (reads claims for UI only; the server verifies the signature)", () => {
  it("reads party_id and role", () => {
    expect(parseToken(jwt({ party_id: PARTY, role: "karigar", exp: NOW + 60 }), NOW)).toEqual({
      ok: true,
      claims: { party_id: PARTY, role: "karigar", exp: NOW + 60 },
    });
  });

  it("handles base64url characters and unicode payloads", () => {
    const t = jwt({ party_id: PARTY, role: "jeweller_owner", name: "रवि ज्वैलर्स ??>" });
    const r = parseToken(t, NOW);
    expect(r.ok && r.claims.role).toBe("jeweller_owner");
  });

  it("reads an agent login (it gets a read-only view; the ledger refuses it any signature)", () => {
    expect(parseToken(jwt({ party_id: PARTY, role: "agent" }), NOW)).toEqual({ ok: true, claims: { party_id: PARTY, role: "agent" } });
  });

  it("refuses unknown roles", () => {
    expect(parseToken(jwt({ party_id: PARTY, role: "admin" }), NOW)).toEqual({
      ok: false,
      reason: "BAD_CLAIMS",
    });
  });

  it("refuses a party_id that is not a UUID v4", () => {
    expect(parseToken(jwt({ party_id: "123", role: "karigar" }), NOW).ok).toBe(false);
  });

  it("refuses expired tokens", () => {
    expect(parseToken(jwt({ party_id: PARTY, role: "karigar", exp: NOW - 1 }), NOW)).toEqual({
      ok: false,
      reason: "EXPIRED",
      claims: { party_id: PARTY, role: "karigar", exp: NOW - 1 }, // whose it was: offline they may still read their saved copy
    });
  });

  it("an expired agent token is expired like any other", () => {
    expect(parseToken(jwt({ party_id: PARTY, role: "agent", exp: NOW - 1 }), NOW)).toMatchObject({ ok: false, reason: "EXPIRED" });
  });

  it.each(["", "abc", "a.b", "a.%%%.c", `${b64url({})}.${btoa("not json")}.x`])(
    "refuses malformed token %j",
    (t) => {
      expect(parseToken(t, NOW)).toEqual({ ok: false, reason: "MALFORMED" });
    },
  );
});
