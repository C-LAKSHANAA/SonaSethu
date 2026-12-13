import { test, expect } from "@playwright/test";
import { login, logout, PHONES } from "./helpers";

test("a reading taken offline is queued and sent when the network returns", async ({ page, context }) => {
  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Issue gold" }).first().click();
  await page.selectOption("#scale", { label: "Counter scale A (1 mg)" });
  await page.fill("#gross", "100.000");
  await context.setOffline(true);
  await page.getByRole("button", { name: "Send my reading" }).click();
  await expect(page.getByText(/Saved on this phone/)).toBeVisible();
  await expect(page.getByText("Readings waiting to send: 1")).toBeVisible();
  await page.getByRole("button", { name: /log out/i }).click();
  await expect(page.getByText(/Readings not sent yet: 1/)).toBeVisible();
  await page.getByRole("button", { name: "Cancel" }).click();
  await context.setOffline(false);
  await expect(page.getByText("Waiting for the karigar's own reading…")).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText(/Readings waiting to send/)).toHaveCount(0);
});

test("Mera Khata opens from the saved copy after a full reload with no network, and logout wipes it", async ({ page, context }) => {
  await login(page, PHONES.karigar, { remember: true });
  await expect(page.getByText("They owe you ₹12,345.00")).toBeVisible();
  await page.reload();
  await page.waitForFunction(() => navigator.serviceWorker.controller !== null, null, { timeout: 15_000 });
  await context.setOffline(true);
  await page.goto("/khata");
  await expect(page.getByText(/Offline: showing your account as of/)).toBeVisible();
  await expect(page.getByText("They owe you ₹12,345.00")).toBeVisible();
  await context.setOffline(false);
  await page.goto("/khata");
  await logout(page);
  const left = await page.evaluate(() => Object.keys(localStorage).filter((k) => k.startsWith("sonasetu.offline") || k === "sonasetu.token"));
  expect(left).toEqual([]);
});
