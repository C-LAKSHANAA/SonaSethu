import { expect, test } from "@playwright/test";
import { login, logout, noSidewaysScroll, PHONES, requireLive } from "./helpers";

// The golden J-1042 numbers (plan 3.6) as the settlement screen shows them
const GOLDEN = ["91.600 g", "87.203 g", "1.374 g", "3.023 g (3.30%)", "2.748 g (3.00%)"];

test("J-1042 settlement: golden numbers and Borderline on both sides", async ({ page }) => {
  await requireLive("A and D-002", "POST /auth/verify", "GET /jobs", "POST /settlements/draft", "GET /analytics/benchmark");
  for (const phone of [PHONES.counter, PHONES.karigar]) {
    await login(page, phone);
    const open = phone === PHONES.counter
      ? page.getByRole("link", { name: "Open settlement" }).first()
      : page.locator("li", { hasText: "Settlement ready to sign for J-1042" }).getByRole("link", { name: "Open" });
    await open.click();
    await expect(page.getByText("Borderline", { exact: true })).toBeVisible();
    for (const g of GOLDEN) await expect(page.locator("main")).toContainText(g);
    await noSidewaysScroll(page);
    await logout(page);
  }
});

test("Do-Kaanta: blind readings differ, re-weigh matches", async ({ page }) => {
  await requireLive("A (D-001 G01)", "POST /auth/verify", "POST /entries", "POST /captures", "GET /entries/{id}");
  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Issue gold" }).first().click();
  await page.selectOption("#scale", { label: "Counter scale A (1 mg)" });
  await page.fill("#gross", "100.000");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await logout(page);

  await login(page, PHONES.karigar);
  await page.locator("li", { hasText: "Send your own reading for J-1043" }).getByRole("link", { name: "Open" }).click();
  await page.fill("#gross", "99.960");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await expect(page.getByText("Readings differ by 0.040 g")).toBeVisible();
  await expect(page.locator("main")).not.toContainText("100.000"); // blind: never the other side's number
  await page.fill("#gross", "100.000");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await logout(page);

  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "Continue weighing" }).first().click();
  await page.selectOption("#scale", { label: "Counter scale A (1 mg)" });
  await page.fill("#gross", "100.000");
  await page.getByRole("button", { name: "Send my reading" }).click();
  await expect(page.getByText("Both readings match")).toBeVisible();
});

test("water test: a purity drop is flagged, brass is told apart", async ({ page }) => {
  await requireLive("A", "POST /auth/verify", "GET /jobs", "GET /entries/{id}");
  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "View issue entry" }).first().click();
  await page.getByRole("link", { name: "Water test" }).click();
  const run = async (air: string, water: string) => {
    await page.getByRole("checkbox").check();
    await page.getByRole("button", { name: "Next" }).click();
    await page.fill("#air", air);
    await page.getByRole("button", { name: "Next" }).click();
    await page.getByRole("button", { name: "Done, the scale shows 0.000" }).click();
    await page.fill("#water", water);
    await page.getByRole("button", { name: "Next" }).click();
  };
  await run("10.000", "0.580");
  await expect(page.getByText(/Possible purity drop/)).toBeVisible();
  await page.getByRole("button", { name: "Start again" }).click();
  await run("10.000", "1.173");
  await expect(page.getByText(/Not consistent with gold jewellery/)).toBeVisible();
});

test("a customer's tracking link shows no gold data", async ({ page }) => {
  await requireLive("A", "GET /public/track/{token}");
  await page.goto("/track/trk_J1042_demo_8f3k2m9q");
  await expect(page.getByText("AB12CD")).toBeVisible();
  for (const leak of ["Manjunath", "100.000", "42,840"]) await expect(page.locator("main")).not.toContainText(leak);
});
