import { test, expect } from "@playwright/test";
import { login, logout, PHONES } from "./helpers";

const GOLDEN = ["91.600 g", "87.203 g", "1.374 g", "0.000 g", "3.023 g (3.30%)", "2.748 g (3.00%)", "0.275 g fine", "−0.275 g fine", "₹42,840.00", "₹39,196.25"];

test("J-1042 reproduces the golden numbers on both sides, then dual sign, UPI and receipt", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Open settlement" }).first().click();
  await expect(page.getByText("Borderline", { exact: true })).toBeVisible();
  for (const g of GOLDEN) await expect(page.locator("main")).toContainText(g);
  await expect(page.getByRole("button", { name: "Review and sign" })).toBeDisabled();
  await page.getByText("Deduct ₹3,643.75 from labour at the stated rate").click();
  await page.getByRole("button", { name: "Review and sign" }).click();
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(page.getByText("You have signed. Waiting for the karigar to sign.")).toBeVisible();
  await logout(page);

  await login(page, PHONES.karigar);
  await page.locator("li", { hasText: "Settlement ready to sign for J-1042" }).getByRole("link", { name: "Open" }).click();
  for (const g of GOLDEN) await expect(page.locator("main")).toContainText(g);
  await expect(page.getByText("Chosen by the other side. Sign it, or raise a dispute.")).toBeVisible();
  await page.getByRole("button", { name: "Review and sign" }).click();
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(page.getByText("Signed by both").first()).toBeVisible(); // wait for the ledger, as a person would
  await logout(page);

  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Open settlement" }).first().click();
  await page.getByRole("button", { name: "Create UPI payment request" }).click();
  await expect(page.getByText("Pays Manjunath K. (manjunath-demo@upi)")).toBeVisible();
  const href = await page.getByRole("link", { name: "Open in UPI app" }).getAttribute("href");
  expect(href).toMatch(/^upi:\/\/pay\?pa=manjunath-demo@upi&.*am=39196\.25&cu=INR/);
  await logout(page);

  await login(page, PHONES.karigar);
  await page.locator("li", { hasText: "Confirm payment received for J-1042" }).getByRole("link", { name: "Open" }).click();
  await page.getByRole("button", { name: "Review and sign" }).click();
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(page.getByText("Settled and paid. Closed.")).toBeVisible();
});
