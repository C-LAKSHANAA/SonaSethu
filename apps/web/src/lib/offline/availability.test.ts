import { describe, expect, it } from "vitest";
import { availability } from "./availability";

const on = { online: true, expired: false };
const off = { online: false, expired: false };

describe("availability (what a button may do right now)", () => {
  it("online and signed in: allowed", () => expect(availability("sign", "karigar", on)).toEqual({ kind: "ok" }));

  it("a role that may never do it is told why, online or not", () => {
    expect(availability("sign", "agent", on)).toEqual({ kind: "forbidden", reason: "perm.agentNeverSigns" });
    expect(availability("pay", "agent", off)).toEqual({ kind: "forbidden", reason: "perm.agentNeverPays" });
  });

  it("offline, a reading is queued and sent later", () => expect(availability("capture", "counter_staff", off)).toEqual({ kind: "queued" }));

  it.each(["sign", "lock"] as const)("offline, %s waits for the network: never saved to send later", (a) =>
    expect(availability(a, "karigar", off)).toEqual({ kind: "needs_network", reason: "offline.signNeedsNetwork" }),
  );
  it("offline, a payment waits for the network", () =>
    expect(availability("pay", "karigar", off)).toEqual({ kind: "needs_network", reason: "offline.payNeedsNetwork" }));
  it("offline, a draft waits: the ledger works it out", () =>
    expect(availability("draft", "jeweller_owner", off)).toEqual({ kind: "needs_network", reason: "offline.draftNeedsNetwork" }));
  it("offline, a dispute waits", () =>
    expect(availability("dispute", "karigar", off)).toEqual({ kind: "needs_network", reason: "offline.disputeNeedsNetwork" }));
  it("offline, reading the saved copy is fine", () => expect(availability("read", "karigar", off)).toEqual({ kind: "ok" }));

  it("after the login ended, anything but reading needs a fresh login", () => {
    expect(availability("sign", "karigar", { online: false, expired: true })).toEqual({ kind: "login_needed" });
    expect(availability("read", "karigar", { online: false, expired: true })).toEqual({ kind: "ok" });
  });
  it("after the login ended, a reading is still kept to send after logging in", () =>
    expect(availability("capture", "karigar", { online: false, expired: true })).toEqual({ kind: "queued" }));
});
