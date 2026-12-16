import { test, expect } from "@playwright/test";
import { login, logout, PHONES } from "./helpers";


test("login: after entering a demo number, the code 123456 is already filled in", async ({ page }) => {
  await page.goto("/login");
  await page.fill("#phone", PHONES.karigar);
  await page.getByRole("button", { name: "Send code" }).click();
  await expect(page.locator("#code")).toHaveValue("123456");
  await page.getByRole("button", { name: /^Log in$/ }).click();
  await page.waitForURL("**/khata");
});

test("karigar: To sign opens after Mera Khata without crashing, and lists what is waiting", async ({ page }) => {
  await login(page, PHONES.karigar);
  await expect(page.getByText("Ravi Jewellers").first()).toBeVisible();
  await page.locator("nav a:visible", { hasText: "To sign" }).first().click();
  await expect(page.getByText("Settlement ready to sign for J-1042")).toBeVisible();
  await expect(page.getByText("Something went wrong")).toHaveCount(0);
  await page.locator("nav a:visible", { hasText: "Mera Khata" }).first().click();
  await page.locator("nav a:visible", { hasText: "To sign" }).first().click();
  await expect(page.getByText("Settlement ready to sign for J-1042")).toBeVisible();
});

test("scale check: the passing range is shown for the chosen scale", async ({ page }) => {
  await login(page, PHONES.counter);
  await page.locator("nav a:visible", { hasText: "Scale check" }).first().click();
  await expect(page.getByText("Choose a scale to see the passing range.")).toBeVisible();
  await page.getByLabel(/Counter scale A/).check();
  const range = page.getByRole("status", { name: "Passing range" });
  await expect(range).toContainText("49.998 g to 50.002 g (±0.002 g)");
  await page.getByRole("button", { name: "100.000 g" }).click();
  await expect(range).toContainText("99.998 g to 100.002 g");
  await page.getByLabel(/Bench scale B/).check();
  await expect(range).toContainText("99.980 g to 100.020 g (±0.020 g)");
});

test("Karigars tab: graph of the shop's open work with each karigar", async ({ page }) => {
  await login(page, PHONES.owner);
  await page.locator("nav a:visible", { hasText: "Karigars" }).first().click();
  const chart = page.getByRole("list", { name: "Your work with each karigar" });
  await expect(chart.getByRole("listitem")).toHaveCount(2);
  await expect(chart.getByRole("listitem").first()).toContainText("Manjunath K.");
  await expect(chart.getByRole("listitem").first()).toContainText("open job");
  await expect(chart).toContainText("Fully booked until");
});

test("a job the owner assigns shows up straight away in the karigar's Mera Khata", async ({ page }) => {
  await login(page, PHONES.owner);
  await page.locator("nav a:visible", { hasText: "New job" }).first().click();
  await page.fill("#customerName", "Test Customer");
  await page.fill("#design", "Peacock jhumka");
  await page.selectOption("#category", { index: 1 });
  await page.fill("#occasionDate", "2027-03-20");
  await page.selectOption("#karigar", { label: "Manjunath K." });
  await page.fill("#wastage", "3.00");
  await page.fill("#labour", "450.00");
  await page.getByRole("button", { name: /create|save/i }).last().click();
  await page.waitForURL(/\/jobs\/[0-9a-f-]{36}$/); // the new job's own page, not /jobs/new
  await logout(page);
  await login(page, PHONES.karigar); // same page memory: the demo ledger keeps the new job
  const ravi = page.getByRole("article", { name: "Ravi Jewellers" });
  await expect(ravi).toContainText("Peacock jhumka");
  await expect(ravi).toContainText("Open");
});
