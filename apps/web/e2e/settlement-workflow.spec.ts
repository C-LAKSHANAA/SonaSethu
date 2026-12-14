import { test, expect } from "@playwright/test";
import { login, PHONES } from "./helpers";

test("the shop drafts J-1044 with a rate and its source, reviews everything it signs, and the timeline follows", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.locator("li", { hasText: "J-1044" }).getByRole("link", { name: /view|issue/i }).click();
  await expect(page.getByRole("heading", { name: "Prepare the settlement" })).toBeVisible();

  await page.getByLabel(/Gold rate/).fill("13250.005");
  await page.getByRole("button", { name: "Work out the settlement" }).click();
  await expect(page.getByText("Enter the rate in rupees, like 13250.00")).toBeVisible();
  await expect(page.getByText("Say where the rate comes from")).toBeVisible();

  await page.getByLabel(/Gold rate/).fill("13000");
  await page.getByLabel(/Rate source/).fill("IBJA 999 PM, 13 Dec");
  await page.getByRole("button", { name: "Work out the settlement" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "Demo data uses ₹13,250.00 per g" })).toBeVisible();

  await page.getByLabel(/Gold rate/).fill("13,250.00");
  await page.getByRole("button", { name: "Work out the settlement" }).click();
  await page.waitForURL("**/settlements/**");
  await expect(page.getByRole("heading", { name: "Settlement for J-1044" })).toBeVisible();
  for (const g of ["91.600 g", "3.023 g (3.30%)", "₹42,840.00", "₹39,196.25", "IBJA 999 PM, 13 Dec"]) await expect(page.locator("main")).toContainText(g);

  const timeline = page.getByRole("list", { name: "Where this stands" });
  await expect(timeline.locator("li").nth(0)).toContainText("Worked out by the ledger");
  await expect(timeline.locator("li").nth(1)).toContainText("Shop signs");
  await expect(timeline.locator("li").nth(1)).toContainText("next");

  await page.getByText("Deduct ₹3,643.75 from labour at the stated rate").click();
  await page.getByRole("button", { name: "Review and sign" }).click();
  const review = page.getByRole("region", { name: /You are about to sign/ });
  for (const g of ["₹39,196.25", "₹13,250.00 per g fine · IBJA 999 PM, 13 Dec", "Ravi Jewellers (the shop)", "final for your side"]) await expect(review).toContainText(g);
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(timeline.locator("li").nth(1)).toContainText("Shop signed");
  await expect(timeline.locator("li").nth(2)).toContainText("Karigar signs");

  // in-app navigation only: a full reload would reset the demo ledger kept in page memory
  await page.locator("nav a:visible", { hasText: "Jobs" }).first().click();
  await page.getByRole("link", { name: "Settlements" }).click();
  const going = page.getByRole("region", { name: /Being signed/ });
  await expect(going).toContainText("J-1044");
  await expect(going).toContainText("J-1042");
});
