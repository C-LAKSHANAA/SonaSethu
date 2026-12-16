import { test, expect } from "@playwright/test";
import { expectAccessible, expectNoHorizontalScroll, IDS, login, PHONES } from "./helpers";

const LANGS = ["en-IN", "hi-IN", "kn-IN"] as const;

/**
 * Each screen in all three languages. On a phone-width screen the language buttons live in Settings
 * (the header hides them below md), so the sweep sets the saved language and reloads, as a person's
 * choice in Settings would.
 */
async function sweep(page: import("@playwright/test").Page, path: string, ready: RegExp | string) {
  for (const lang of LANGS) {
    if (page.url().startsWith("http")) await page.evaluate((l) => localStorage.setItem("sonasetu.lang", l), lang);
    else await page.addInitScript((l) => localStorage.setItem("sonasetu.lang", l), lang); // nothing loaded yet
    await page.goto(path);
    // the ready text is English; other languages wait for the page to settle instead
    if (lang === "en-IN") await expect(page.getByText(ready).filter({ visible: true }).first()).toBeVisible();
    else await page.waitForLoadState("networkidle");
    await expectNoHorizontalScroll(page);
    await expectAccessible(page, `${path} [${lang}]`);
  }
  // back to English for whatever the test does next
  await page.evaluate(() => localStorage.setItem("sonasetu.lang", "en-IN"));
  await page.goto(path);
  await expect(page.getByText(ready).filter({ visible: true }).first()).toBeVisible();
}

test.describe("accessibility at 360 px in three languages", () => {
  test("public pages", async ({ page }) => {
    await sweep(page, "/login", "SonaSetu");
    await sweep(page, `/track/${IDS.TRACK1042}`, "AB12CD");
    await sweep(page, `/lot/${IDS.LOT07}`, "412.350 g");
    await sweep(page, `/verify/${IDS.ENTRY1042}`, IDS.ENTRY1042);
    await sweep(page, `/verify/${IDS.TAMPERED}`, IDS.TAMPERED);
    await sweep(page, "/offline", /offline|ऑफ़लाइन|ಆಫ್‌ಲೈನ್/);
    await sweep(page, "/no-such-page", /does not exist|मौजूद नहीं|ಅಸ್ತಿತ್ವದಲ್ಲಿಲ್ಲ/);
  });

  test("counter staff screens", async ({ page }) => {
    await login(page, PHONES.counter);
    await sweep(page, "/jobs", "J-1043");
    await sweep(page, "/jobs/new", /karigar|कारीगर|ಕಾರಿಗರ್/i);
    await sweep(page, `/jobs/${IDS.J1043}`, "J-1043");
    await sweep(page, `/jobs/${IDS.J1042}`, "J-1042");
    await sweep(page, "/scale-check", "Counter scale A (1 mg)");
    await sweep(page, "/settlements", "J-1042");
    await sweep(page, `/jobs/${IDS.J1044}`, /Prepare the settlement|हिसाब तैयार करें|ಲೆಕ್ಕ ತಯಾರಿಸಿ/);
    await sweep(page, "/water-test", /Paani|पानी|ಪಾನಿ/);
    await sweep(page, `/settlements/${IDS.S1042}`, "91.600 g");
    // the review step of signing is its own state
    await page.getByText("Deduct ₹3,643.75", { exact: false }).click();
    await page.getByRole("button", { name: "Review and sign" }).click();
    await expectAccessible(page, "settlement review");
  });

  test("owner screens", async ({ page }) => {
    await login(page, PHONES.owner);
    await sweep(page, "/karigars", "Manjunath K.");
    await sweep(page, "/passport", "Ravi Jewellers");
  });

  test("agent screen", async ({ page }) => {
    await login(page, PHONES.agent);
    await sweep(page, "/agent", /Agent · read-only|एजेंट · केवल देखने के लिए|ಏಜೆಂಟ್ · ನೋಡಲು ಮಾತ್ರ/);
  });

  test("karigar screens", async ({ page }) => {
    await login(page, PHONES.karigar);
    await sweep(page, "/khata", "Ravi Jewellers");
    await sweep(page, "/approvals", /J-1042/);
    await sweep(page, "/load", "72% chance of being late");
    await sweep(page, "/passport", "Manjunath K.");
    await sweep(page, `/khata/settlements/${IDS.S1042}`, "91.600 g");
  });
});

test("login works with the keyboard alone, with a visible focus ring", async ({ page }) => {
  await page.goto("/login");
  await page.keyboard.press("Tab"); // language buttons come first
  for (let i = 0; i < 6 && !(await page.evaluate(() => document.activeElement?.id === "phone")); i++) await page.keyboard.press("Tab");
  expect(await page.evaluate(() => document.activeElement?.id)).toBe("phone");
  const outline = await page.evaluate(() => getComputedStyle(document.activeElement!).outlineStyle);
  expect(outline).not.toBe("none");
  await page.keyboard.type("9000000003");
  await page.keyboard.press("Enter");
  await expect(page.locator("#code")).toBeFocused();
  await page.keyboard.type("123456");
  await page.keyboard.press("Enter");
  await page.waitForURL("**/khata");
});
