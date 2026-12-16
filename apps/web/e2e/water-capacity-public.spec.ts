import { test, expect, type Page } from "@playwright/test";
import { IDS, login, nav, PHONES } from "./helpers";

async function waterTest(page: Page, air: string, water: string) {
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Next" }).click();
  await page.fill("#air", air);
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("button", { name: "Done, the scale shows 0.000" }).click();
  await page.fill("#water", water);
  await page.getByRole("button", { name: "Next" }).click();
}

test("water test flags a purity drop on J-1042 and saves it", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.getByRole("link", { name: "View issue entry" }).first().click();
  await page.getByRole("link", { name: "Water test" }).click();
  await waterTest(page, "10.000", "0.580");
  await expect(page.getByText(/Possible purity drop/)).toBeVisible();
  await page.getByRole("button", { name: "Save to job J-1042" }).click();
  await expect(page.getByText("Saved to job J-1042.")).toBeVisible();
  await page.getByRole("button", { name: "Start again" }).click();
  await waterTest(page, "10.000", "1.173"); // brass
  await expect(page.getByText(/Not consistent with gold jewellery/)).toBeVisible();
});

test("a jeweller sees only the coarse capacity signal", async ({ page }) => {
  await login(page, PHONES.owner);
  await nav(page, "Karigars");
  // shown in the list and in the "your work with each karigar" graph
  await expect(page.getByText("Fully booked until 27 Dec 2026").first()).toBeVisible();
  await expect(page.getByText("72% chance of being late")).toBeVisible();
  for (const leak of ["Sri Lakshmi", "Kaveri", "J-2210", "117%"]) await expect(page.locator("main")).not.toContainText(leak);
});

test("the karigar sees his whole load", async ({ page }) => {
  await login(page, PHONES.karigar);
  await nav(page, "My work load");
  await expect(page.getByText("56 of 48 h (117%)", { exact: false })).toBeVisible();
  await expect(page.getByText("35% chance of being late")).toBeVisible();
});

test("public pages: no gold data for customers, loud red verify failure, refiner assay", async ({ page }) => {
  await page.goto(`/track/${IDS.TRACK1042}`);
  await expect(page.getByText("AB12CD")).toBeVisible();
  for (const leak of ["Manjunath", "100.000", "42,840"]) await expect(page.locator("main")).not.toContainText(leak);
  expect(await page.locator('meta[name="robots"]').getAttribute("content")).toMatch(/^noindex/);

  await page.goto(`/verify/${IDS.TAMPERED}`);
  await expect(page.locator("main [role=alert]")).toContainText("Verification FAILED");

  await page.goto(`/lot/${IDS.LOT07}`);
  await page.fill("#recovered", "3.120");
  await page.fill("#charges", "1500");
  await page.fill("#assayRef", "AR-2291");
  await page.getByRole("button", { name: "Review and sign" }).click();
  await page.getByRole("button", { name: "Yes, I sign this" }).click();
  await expect(page.getByText(/Assay recorded/)).toBeVisible();
});
