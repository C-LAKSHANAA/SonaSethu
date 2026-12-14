import { test, expect, type Page } from "@playwright/test";
import { PHONES } from "./helpers";

/**
 * Emulated low-end Android: CPU 6x slower and "slow 3G" (400 ms RTT, ~50 KB/s down).
 * Not a substitute for a real phone, but it catches regressions. Budgets are generous on purpose.
 */
async function throttle(page: Page) {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send("Emulation.setCPUThrottlingRate", { rate: 6 });
  await cdp.send("Network.enable");
  await cdp.send("Network.emulateNetworkConditions", { offline: false, latency: 400, downloadThroughput: 50 * 1024, uploadThroughput: 20 * 1024 });
}

async function timeUntil(page: Page, fn: () => Promise<void>): Promise<number> {
  const t0 = Date.now();
  await fn();
  return Date.now() - t0;
}

test("low-end phone: first visit and repeat visit stay usable", async ({ page }) => {
  test.setTimeout(180_000);
  await throttle(page);
  const firstLogin = await timeUntil(page, async () => {
    await page.goto("/login");
    await expect(page.getByRole("button", { name: "Send code" })).toBeEnabled({ timeout: 60_000 });
  });
  await page.fill("#phone", PHONES.karigar);
  await page.getByRole("button", { name: "Send code" }).click();
  await page.fill("#code", "123456");
  const toKhata = await timeUntil(page, async () => {
    await page.locator("button[type=submit]").click();
    await expect(page.getByText("They owe you ₹12,345.00")).toBeVisible({ timeout: 60_000 });
  });
  await page.evaluate(() => navigator.serviceWorker.ready.then(() => true));
  const repeatKhata = await timeUntil(page, async () => {
    await page.reload();
    await expect(page.getByText("They owe you ₹12,345.00")).toBeVisible({ timeout: 60_000 });
  });
  const transfer = await page.evaluate(() =>
    performance.getEntriesByType("resource").reduce((sum, e) => sum + ((e as PerformanceResourceTiming).transferSize || 0), 0),
  );
  console.log(`LOWEND firstLogin=${firstLogin}ms loginToKhata=${toKhata}ms repeatKhata=${repeatKhata}ms repeatTransferBytes=${transfer}`);
  expect(firstLogin).toBeLessThan(20_000);
  expect(toKhata).toBeLessThan(15_000);
  expect(repeatKhata).toBeLessThan(8_000);
});
