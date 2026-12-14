import { test, expect, type Page } from "@playwright/test";
import { demoToken, login, PARTIES, PHONES } from "./helpers";

const nowS = () => Math.floor(Date.now() / 1000);
/** Next.js keeps an empty role=alert route announcer on every page: find ours by its text. */
const alertWith = (page: Page, text: string | RegExp) => page.getByRole("alert").filter({ hasText: text });

test("magic link logs in, wipes the code from the address bar, and lands on the right home", async ({ page }) => {
  await page.goto(`/login/link#phone=${PHONES.karigar}&code=123456`);
  await page.waitForURL("**/khata");
  await expect(page.getByText("Ravi Jewellers").first()).toBeVisible();
  expect(page.url()).not.toContain("123456");
  expect(await page.evaluate(() => window.location.hash)).toBe("");
});

test("a broken magic link sends nothing and offers the normal login", async ({ page }) => {
  await page.goto("/login/link#phone=12&code=1");
  await expect(alertWith(page, "not valid")).toBeVisible();
  await page.getByRole("link", { name: "Log in with a code" }).click();
  await page.waitForURL("**/login");
});

test("expiry warning, then 'log in again now' brings the same person back to the same page", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.evaluate((t) => sessionStorage.setItem("sonasetu.token", t), demoToken("counter_staff", PARTIES.counter, nowS() + 5 * 60));
  await page.goto("/settlements");
  await expect(page.getByRole("status").filter({ hasText: "Your login ends in 5 min" })).toBeVisible();
  await page.getByRole("button", { name: "Log in again now" }).click();
  await page.waitForURL("**/login");
  await expect(alertWith(page, "You will come back to the same page")).toBeVisible();
  await login(page, PHONES.counter);
  await page.waitForURL("**/settlements");
  await expect(page.getByRole("heading", { name: "Settlements" })).toBeVisible();
});

test("when the login ends online: sent to log in, told why, and back to the page afterwards", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.evaluate((t) => sessionStorage.setItem("sonasetu.token", t), demoToken("counter_staff", PARTIES.counter, nowS() + 3));
  await page.goto("/scale-check");
  await page.waitForURL("**/login", { timeout: 10_000 });
  await expect(alertWith(page, "carry on where you were")).toBeVisible();
  await login(page, PHONES.counter);
  await page.waitForURL("**/scale-check");
});

test("someone else logging in after an ended login goes to their own home, not the last person's page", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.evaluate((t) => sessionStorage.setItem("sonasetu.token", t), demoToken("counter_staff", PARTIES.counter, nowS() + 3));
  await page.goto("/scale-check");
  await page.waitForURL("**/login", { timeout: 10_000 });
  await login(page, PHONES.karigar);
  await page.waitForURL("**/khata");
});

test("offline with an ended login: the saved khata still opens, with a plain explanation", async ({ page, context }) => {
  await login(page, PHONES.karigar, { remember: true });
  await expect(page.getByText("They owe you ₹12,345.00")).toBeVisible();
  await page.reload();
  await page.waitForFunction(() => navigator.serviceWorker.controller !== null, null, { timeout: 15_000 });
  await page.evaluate((t) => localStorage.setItem("sonasetu.token", t), demoToken("karigar", PARTIES.karigar, nowS() - 60));
  await context.setOffline(true);
  await page.goto("/khata");
  await expect(page.getByText(/You can still look at what is saved on this phone/)).toBeVisible();
  await expect(page.getByText("They owe you ₹12,345.00")).toBeVisible();
  await context.setOffline(false);
  await page.waitForURL("**/login", { timeout: 10_000 });
  await expect(alertWith(page, "carry on where you were")).toBeVisible();
});
