import { expect, test, type Page } from "@playwright/test";

export const MODE = (process.env.E2E_WEB_MODE ?? "fixtures") as "fixtures" | "live";
const LEDGER = (process.env.E2E_LEDGER_URL ?? "http://localhost:8000").replace(/\/$/, "");
export const PHONES = { owner: "9000000001", counter: "9000000002", karigar: "9000000003" } as const;

const norm = (p: string) => p.replace(/\{[^}]+\}/g, "{}");
let routes: Set<string> | null = null;

/** In live mode, skip as PENDING until the ledger serves every route this journey needs. */
export async function requireLive(owner: string, ...needed: string[]) {
  if (MODE !== "live") return;
  if (!routes) {
    const spec = (await (await fetch(`${LEDGER}/openapi.json`)).json()) as { paths: Record<string, Record<string, unknown>> };
    routes = new Set(Object.entries(spec.paths).flatMap(([p, ops]) => Object.keys(ops).map((m) => `${m.toUpperCase()} ${norm(p)}`)));
  }
  const gone = needed.filter((n) => {
    const [m, p] = n.split(" ");
    return !routes!.has(`${m} ${norm(p)}`);
  });
  test.skip(gone.length > 0, `PENDING (${owner}): not served yet: ${gone.join(", ")}`);
}

/** Log in. Fixtures accept any 6-digit code; live mode needs the dev login (D-001 G11). */
export async function login(page: Page, phone: string) {
  if (!new URL(page.url(), "http://x").pathname.startsWith("/login")) await page.goto("/login");
  await page.fill("#phone", phone);
  await page.getByRole("button", { name: /send code|कोड भेजें|ಕೋಡ್ ಕಳುಹಿಸಿ/i }).click();
  await page.fill("#code", process.env.E2E_LOGIN_CODE ?? "123456");
  await page.locator("button[type=submit]").click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
}

export async function logout(page: Page) {
  await page.getByRole("button", { name: /log out/i }).click();
  await page.waitForURL("**/login");
}

export async function noSidewaysScroll(page: Page) {
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(360);
}
