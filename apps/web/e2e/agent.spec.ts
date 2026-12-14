import { test, expect } from "@playwright/test";
import { IDS, login, logout, PHONES } from "./helpers";

test("an agent gets a read-only page: may and never lists, and no sign, lock, attest or pay control", async ({ page }) => {
  await login(page, PHONES.agent);
  await page.waitForURL("**/agent");
  await expect(page.getByRole("note").filter({ hasText: "Agent · read-only" })).toBeVisible();
  const never = page.getByRole("list", { name: "Never allowed" });
  for (const w of ["Sign or attest anything", "Lock an entry or a settlement", "Ask for, make or confirm a payment", "Only people sign"]) await expect(never).toContainText(w);
  for (const name of [/sign/i, /lock/i, /attest/i, /pay/i, /approve/i]) await expect(page.getByRole("button", { name })).toHaveCount(0);
  await expect(page.locator("nav a:visible")).toHaveText(["Agent"]);
});

test("an agent cannot open a settlement page", async ({ page }) => {
  await login(page, PHONES.agent);
  await page.goto(`/settlements/${IDS.S1042}`);
  await expect(page.getByRole("alert").filter({ hasText: /do not have access|not allowed/i })).toBeVisible();
  await expect(page.getByRole("button", { name: /sign/i })).toHaveCount(0);
});

test("an agent drafts J-1044 read-only; the shop then sees 'drafted by an agent' and signs it", async ({ page }) => {
  await login(page, PHONES.agent);
  const drafts = page.getByRole("region", { name: "Drafts this agent can prepare" });
  await expect(drafts).toContainText("J-1044");
  await drafts.getByLabel(/Gold rate/).fill("13250");
  await drafts.getByLabel(/Rate source/).fill("IBJA 999 PM");
  await drafts.getByRole("button", { name: "Work out the settlement" }).click();
  await expect(page.getByText("Draft ready for J-1044")).toBeVisible();
  await expect(page.getByText("₹39,196.25")).toBeVisible();
  await expect(page.getByText(/A person on each side must check and sign it/)).toBeVisible();
  expect(new URL(page.url()).pathname).toBe("/agent");
  await logout(page);

  await login(page, PHONES.counter); // same page memory: the demo ledger keeps the agent's draft
  await page.locator("li", { hasText: "J-1044" }).getByRole("link", { name: "Open settlement" }).click();
  await expect(page.getByRole("note").filter({ hasText: "Drafted by an agent: needs your signature." })).toBeVisible();
  await page.getByText("Deduct ₹3,643.75 from labour at the stated rate").click();
  await page.getByRole("button", { name: "Review and sign" }).click();
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(page.getByRole("list", { name: "Where this stands" })).toContainText("Shop signed");
});
