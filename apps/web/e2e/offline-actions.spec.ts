import { test, expect } from "@playwright/test";
import { login, PHONES } from "./helpers";

test("offline, signing and disputes are replaced by the reason, and come back with the network", async ({ page, context }) => {
  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Open settlement" }).first().click();
  await expect(page.getByText("Borderline", { exact: true })).toBeVisible();
  await expect(page.getByRole("button", { name: "Review and sign" })).toBeVisible();

  await context.setOffline(true);
  await expect(page.getByRole("button", { name: "Review and sign" })).toHaveCount(0);
  await expect(page.getByRole("note").filter({ hasText: "never saved to send later" })).toBeVisible();
  await expect(page.getByRole("note").filter({ hasText: "Raising a dispute needs the network" })).toBeVisible();
  await expect(page.getByText("91.600 g").first()).toBeVisible(); // reading what is on screen still works

  await context.setOffline(false);
  await expect(page.getByRole("button", { name: "Review and sign" })).toBeVisible();
});

test("offline, the draft form explains that the ledger works the settlement out", async ({ page, context }) => {
  await login(page, PHONES.counter);
  await page.locator("li", { hasText: "J-1044" }).getByRole("link", { name: /view|issue/i }).click();
  await expect(page.getByRole("heading", { name: "Prepare the settlement" })).toBeVisible();
  await context.setOffline(true);
  await expect(page.getByRole("note").filter({ hasText: "The ledger works out the settlement" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Work out the settlement" })).toHaveCount(0);
  await context.setOffline(false);
  await expect(page.getByRole("button", { name: "Work out the settlement" })).toBeVisible();
});
