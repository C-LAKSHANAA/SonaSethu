import { test, expect } from "@playwright/test";
import { expectNoHorizontalScroll, login, logout, PHONES } from "./helpers";

test("blind dual capture: mismatch shows only the difference, re-weigh, both sign, locked", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Issue gold" }).first().click();
  await page.selectOption("#scale", { label: "Counter scale A (1 mg)" });
  await page.fill("#gross", "100.000");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await expect(page.getByText("Waiting for the karigar's own reading…")).toBeVisible();
  await logout(page);

  await login(page, PHONES.karigar);
  await page.locator("li", { hasText: "Send your own reading for J-1043" }).getByRole("link", { name: "Open" }).click();
  await expect(page.locator("#scale")).toHaveCount(0); // karigar reads the shop's scale
  await page.fill("#gross", "99.960");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await expect(page.getByText("Readings differ by 0.040 g")).toBeVisible();
  await expect(page.locator("main")).not.toContainText("100.000"); // blind
  await expectNoHorizontalScroll(page);
  await page.fill("#gross", "100.000");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await expect(page.getByText("Waiting for the shop's reading…")).toBeVisible();
  await logout(page);

  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Continue weighing" }).first().click();
  await expect(page.getByText("Readings differ by 0.040 g")).toBeVisible();
  await page.selectOption("#scale", { label: "Counter scale A (1 mg)" });
  await page.fill("#gross", "100.000");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await expect(page.getByText("Both readings match")).toBeVisible();
  await page.getByRole("button", { name: "Review and sign" }).click();
  await expect(page.getByText("91.600 g")).toBeVisible();
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(page.getByText("You have signed. Waiting for the karigar to sign.")).toBeVisible();
  await logout(page);

  await login(page, PHONES.karigar);
  await page.locator("li", { hasText: "Check and sign the weight for J-1043" }).getByRole("link", { name: "Open" }).click();
  await page.getByRole("button", { name: "Review and sign" }).click();
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(page.getByText("Locked. Both sides signed.")).toBeVisible();
});

test("a karigar cannot open jeweller screens", async ({ page }) => {
  await login(page, PHONES.karigar);
  await page.goto("/jobs/new");
  await expect(page.locator("main p[role=alert]")).toBeVisible();
});
