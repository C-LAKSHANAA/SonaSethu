import AxeBuilder from "@axe-core/playwright";
import { expect, type Page } from "@playwright/test";

export const PHONES = { owner: "9000000001", counter: "9000000002", karigar: "9000000003", agent: "9000000006" } as const;
export const PARTIES = {
  counter: "22222222-2222-4222-8222-222222222222",
  karigar: "33333333-3333-4333-8333-333333333333",
} as const;
export const IDS = {
  J1042: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
  J1043: "bbbbbbbb-1043-4bbb-8bbb-bbbbbbbb1043",
  S1042: "5e771e00-0000-4000-8000-000000001042",
  J1044: "bbbbbbbb-1044-4bbb-8bbb-bbbbbbbb1044",
  ENTRY1042: "aaaaaaaa-1042-4aaa-8aaa-aaaaaaaa1042",
  TAMPERED: "deaddead-dead-4ead-8ead-deaddeaddead",
  TRACK1042: "trk_J1042_demo_8f3k2m9q",
  LOT07: "lot_LOT07_demo_k3m9p2v7",
};

/**
 * Log in. If already on /login (e.g. right after logout) it does NOT reload the page, because the
 * built-in fixtures live in page memory and a reload would reset them.
 */
export async function login(page: Page, phone: string, opts: { remember?: boolean } = {}) {
  if (!new URL(page.url(), "http://x").pathname.startsWith("/login")) await page.goto("/login");
  await page.fill("#phone", phone);
  await page.getByRole("button", { name: /send code|कोड भेजें|ಕೋಡ್ ಕಳುಹಿಸಿ/i }).click();
  await page.fill("#code", "123456");
  if (opts.remember) await page.getByLabel(/keep me logged in/i).check();
  await page.locator("button[type=submit]").click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
}

export async function logout(page: Page) {
  await page.getByRole("button", { name: /log out/i }).click();
  await page.waitForURL("**/login");
}

/** Bottom bar on phones, top bar on wide screens: click whichever is visible. */
export async function nav(page: Page, label: string) {
  await page.locator("nav a:visible", { hasText: label }).first().click();
}

export async function expectNoHorizontalScroll(page: Page) {
  const w = await page.evaluate(() => document.documentElement.scrollWidth);
  expect(w, `${new URL(page.url()).pathname} scrolls sideways at 360 px`).toBeLessThanOrEqual(360);
}

/** WCAG 2.1 A/AA checks with axe, plus our own tap-target rule. */
export async function expectAccessible(page: Page, where: string) {
  const results = await new AxeBuilder({ page }).withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"]).analyze();
  const summary = results.violations.map((v) => `${v.id} (${v.impact}): ${v.nodes.map((n) => n.target.join(" ")).slice(0, 3).join(" | ")}`);
  expect(summary, `axe violations on ${where}`).toEqual([]);

  const small = await page.evaluate(() => {
    const out: string[] = [];
    const els = document.querySelectorAll<HTMLElement>("button, select, input:not([type=hidden]), a.btn-primary, a.btn-secondary, nav a");
    els.forEach((el) => {
      const r = el.getBoundingClientRect();
      if ((r.width === 0 || r.height === 0) && !el.matches("input[type=file]")) return; // hidden
      // checkboxes, radios and the hidden camera input are tapped through their <label>
      const box = el.matches("input[type=checkbox], input[type=radio], input[type=file]") ? el.closest("label")?.getBoundingClientRect() ?? r : r;
      if (box.height < 40 || box.width < 40) out.push(`${el.tagName.toLowerCase()} "${(el.textContent || el.getAttribute("aria-label") || "").trim().slice(0, 30)}" ${Math.round(box.width)}x${Math.round(box.height)}`);
    });
    return out;
  });
  expect(small, `tap targets under 40 px on ${where}`).toEqual([]);
}

/**
 * A demo-mode token that ends at a chosen time. Fixtures mode never checks signatures, so this is
 * only for driving the expiry screens; it has no meaning against a real ledger.
 */
export function demoToken(role: string, partyId: string, expSeconds: number): string {
  const b64 = (o: unknown) => Buffer.from(JSON.stringify(o)).toString("base64url");
  return `${b64({ alg: "none" })}.${b64({ party_id: partyId, role, exp: expSeconds })}.fixture`;
}
