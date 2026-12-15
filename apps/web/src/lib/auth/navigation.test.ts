import { describe, expect, it } from "vitest";
import { ROLES } from "@/lib/api/types";
import { canAccess, navFor, homeFor } from "./navigation";

describe("role-aware navigation", () => {
  it("karigar gets his own account, approvals and load, and nothing jeweller-only", () => {
    const hrefs = navFor("karigar").map((i) => i.href);
    expect(hrefs).toEqual(["/khata", "/approvals", "/load", "/passport"]);
    expect(canAccess("karigar", "/jobs/new")).toBe(false);
    expect(canAccess("karigar", "/scale-check")).toBe(false);
    expect(canAccess("karigar", "/karigars")).toBe(false);
  });

  it("jeweller owner sees jobs, capture, approvals, karigar availability", () => {
    const hrefs = navFor("jeweller_owner").map((i) => i.href);
    expect(hrefs).toEqual(["/jobs", "/jobs/new", "/approvals", "/scale-check", "/karigars"]);
    expect(canAccess("jeweller_owner", "/khata")).toBe(false);
  });

  it("counter staff can capture and do the scale check but not see availability", () => {
    expect(navFor("counter_staff").map((i) => i.href)).toEqual([
      "/jobs",
      "/jobs/new",
      "/approvals",
      "/scale-check",
    ]);
    expect(canAccess("counter_staff", "/karigars")).toBe(false);
  });

  it("karigar helper records readings from his karigar's khata (the karigar still signs)", () => {
    expect(navFor("karigar_helper").map((i) => i.href)).toEqual(["/khata"]);
    expect(canAccess("karigar_helper", "/approvals")).toBe(false);
  });

  it("an agent gets one read-only page and nothing else", () => {
    expect(navFor("agent").map((i) => i.href)).toEqual(["/agent"]);
    expect(homeFor("agent")).toBe("/agent");
    for (const p of ["/settlements/x", "/approvals", "/jobs", "/khata", "/capture"]) expect(canAccess("agent", p)).toBe(false);
  });

  it("refiner and customer get no logged-in navigation (public links only)", () => {
    for (const r of ["refiner", "customer"] as const) {
      expect(navFor(r)).toEqual([]);
      expect(homeFor(r)).toBeNull();
    }
  });

  it("matches nested paths by prefix but not by accidental string overlap", () => {
    expect(canAccess("jeweller_owner", "/jobs/abc-123")).toBe(true);
    expect(canAccess("jeweller_owner", "/jobsx")).toBe(false);
  });

  it("denies unknown paths by default", () => {
    for (const r of ROLES) expect(canAccess(r, "/admin")).toBe(false);
  });

  it("every human role with a nav has a home inside its own nav", () => {
    for (const r of ROLES) {
      const home = homeFor(r);
      if (home) expect(canAccess(r, home)).toBe(true);
    }
  });

  it("settlement pages are reachable but not in the menu, per side", () => {
    expect(canAccess("jeweller_owner", "/settlements/abc")).toBe(true);
    expect(canAccess("counter_staff", "/settlements/abc")).toBe(true);
    expect(canAccess("karigar", "/settlements/abc")).toBe(false);
    expect(canAccess("karigar", "/khata/settlements/abc")).toBe(true);
    expect(canAccess("jeweller_owner", "/khata/settlements/abc")).toBe(false);
    expect(navFor("jeweller_owner").some((i) => i.href.startsWith("/settlements"))).toBe(false);
    expect(canAccess("counter_staff", "/water-test")).toBe(true);
    expect(canAccess("karigar", "/water-test")).toBe(false);
    expect(canAccess("jeweller_owner", "/passport")).toBe(true);
    expect(canAccess("counter_staff", "/passport")).toBe(false); // staff have no profile of their own
  });
});

