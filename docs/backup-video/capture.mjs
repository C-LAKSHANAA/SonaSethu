// Films the real SonaSetu web app (C's fixtures build) through the demo script, as JPEG stills.
import { mkdirSync } from "node:fs";
import { chromium } from "@playwright/test";

const BASE = process.env.WEB ?? "http://localhost:3200";
const OUT = `${process.env.VIDEO_WORK ?? "/tmp/sonasetu-video"}/shots`;
mkdirSync(OUT, { recursive: true });
const PH = { counter: "9000000002", karigar: "9000000003", owner: "9000000001" };
const browser = await chromium.launch();
const ctx = await browser.newContext({ viewport: { width: 360, height: 740 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true });
const page = await ctx.newPage();
const log = [];
async function shot(name, locator) {
  await page.waitForTimeout(350);
  if (locator) await locator.first().evaluate((el) => el.scrollIntoView({ block: "center" })).catch(() => {});
  await page.waitForTimeout(250);
  await page.screenshot({ path: `${OUT}/${name}.jpg`, type: "jpeg", quality: 92 });
  log.push(name);
}
async function login(phone) {
  if (!new URL(page.url(), "http://x").pathname.startsWith("/login")) await page.goto(`${BASE}/login`);
  await page.fill("#phone", phone);
  await page.getByRole("button", { name: /send code|कोड भेजें|ಕೋಡ್ ಕಳುಹಿಸಿ/i }).click();
  await page.fill("#code", "123456");
  await page.locator("button[type=submit]").click();
  await page.waitForURL((u) => !u.pathname.startsWith("/login"));
}
async function logout() {
  await page.getByRole("button", { name: /log out|ಲಾಗ್ ಔಟ್|लॉग आउट/i }).click();
  await page.waitForURL("**/login");
}
const main = () => page.locator("main");

// ---- Do-Kaanta
await page.goto(`${BASE}/login`);
await login(PH.counter);
await shot("01_counter_home");
await page.getByRole("link", { name: "Issue gold" }).first().click();
await page.selectOption("#scale", { label: "Counter scale A (1 mg)" });
await page.fill("#gross", "100.000");
await shot("02_counter_reading", page.locator("#gross"));
await page.getByRole("button", { name: "Send my reading" }).click();
await page.getByText("Waiting for the karigar's own reading…").waitFor();
await shot("03_counter_waiting");
await logout();
await login(PH.karigar);
await shot("04_karigar_home");
await page.locator("li", { hasText: "Send your own reading for J-1043" }).getByRole("link", { name: "Open" }).click();
await page.fill("#gross", "99.960");
await page.getByRole("button", { name: "Send my reading" }).click();
await page.getByText("Readings differ by 0.040 g").waitFor();
await shot("05_karigar_mismatch", page.getByText("Readings differ by 0.040 g"));
await page.fill("#gross", "100.000");
await page.getByRole("button", { name: "Send my reading" }).click();
await logout();
await login(PH.counter);
await page.getByRole("link", { name: "Continue weighing" }).first().click();
await shot("06_counter_mismatch", page.getByText("Readings differ by 0.040 g"));
await page.selectOption("#scale", { label: "Counter scale A (1 mg)" });
await page.fill("#gross", "100.000");
await page.getByRole("button", { name: "Send my reading" }).click();
await page.getByText("Both readings match").waitFor();
await shot("07_counter_match", page.getByText("Both readings match"));
await page.getByRole("button", { name: "Review and sign" }).click();
await shot("08_counter_review", page.getByText("91.600 g").first());
await page.getByRole("button", { name: "Yes, I sign this" }).click();
await logout();
await login(PH.karigar);
await page.locator("li", { hasText: "Check and sign the weight for J-1043" }).getByRole("link", { name: "Open" }).click();
await page.getByRole("button", { name: "Review and sign" }).click();
await page.getByRole("button", { name: "Yes, I sign this" }).click();
await page.getByText("Locked. Both sides signed.").waitFor();
await shot("09_karigar_locked", page.getByText("Locked. Both sides signed."));
await logout();

// ---- water test
await login(PH.counter);
await page.getByRole("link", { name: "View issue entry" }).first().click();
await page.getByRole("link", { name: "Water test" }).click();
async function water(air, w) {
  await page.getByRole("checkbox").check();
  await page.getByRole("button", { name: "Next" }).click();
  await page.fill("#air", air);
  await page.getByRole("button", { name: "Next" }).click();
  await page.getByRole("button", { name: "Done, the scale shows 0.000" }).click();
  await page.fill("#water", w);
  await page.getByRole("button", { name: "Next" }).click();
}
await water("10.000", "0.580");
await shot("10_water_drop", page.getByText(/Possible purity drop/));
await page.getByRole("button", { name: "Start again" }).click();
await water("10.000", "1.173");
await shot("11_water_brass", page.getByText(/Not consistent with gold jewellery/));

// ---- J-1042 settlement
await page.goto(`${BASE}/`);
await page.getByRole("link", { name: "Open settlement" }).first().click();
await page.getByText("Borderline", { exact: true }).waitFor();
await shot("12_settle_top");
await shot("13_settle_fine", page.getByText("91.600 g").first());
await shot("14_settle_loss", page.getByText("3.023 g (3.30%)").first());
await shot("15_settle_band", page.getByText("Borderline", { exact: true }));
await shot("16_settle_money", page.getByText("₹39,196.25").first());
await page.getByText("Deduct ₹3,643.75 from labour at the stated rate").click();
await shot("17_settle_option", page.getByText("Deduct ₹3,643.75 from labour at the stated rate"));
await page.getByRole("button", { name: "Review and sign" }).click();
await page.getByRole("button", { name: "Yes, I sign this" }).click();
await shot("18_settle_signed", page.getByText("You have signed. Waiting for the karigar to sign."));
await logout();
await login(PH.karigar);
await page.locator("li", { hasText: "Settlement ready to sign for J-1042" }).getByRole("link", { name: "Open" }).click();
await shot("19_karigar_settle", page.getByText("3.023 g (3.30%)").first());
await page.getByRole("button", { name: "Review and sign" }).click();
await page.getByRole("button", { name: "Yes, I sign this" }).click();
await shot("20_karigar_signed");

// ---- the karigar's view, in Kannada
await page.goto(`${BASE}/`);
const kn = page.getByRole("button", { name: "ಕನ್ನಡ" });
if (await kn.count()) { await kn.first().click(); } else { log.push("NO KANNADA SWITCH ON HOME"); }
await page.waitForTimeout(500);
await shot("21_karigar_home_kn");
await page.goto(`${BASE}/khata`);
await shot("22_khata_kn");
await page.goto(`${BASE}/load`);
await shot("23_load_kn");
await page.goto(`${BASE}/passport`);
await shot("24_passport_kn");
const en = page.getByRole("button", { name: "English" });
if (await en.count()) await en.first().click();
await logout();

// ---- the jeweller's coarse view
await login(PH.owner);
await page.goto(`${BASE}/karigars`);
await shot("25_jeweller_karigars", page.getByText(/Fully booked/).first());

console.log(log.join("\n"));
await browser.close();
