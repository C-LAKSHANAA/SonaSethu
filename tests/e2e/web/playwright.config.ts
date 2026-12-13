import { defineConfig, devices } from "@playwright/test";

/**
 * D's browser journeys (tests/e2e/web) against a RUNNING web app; nothing is started here.
 *   E2E_WEB_URL     default http://localhost:3000 (the compose web service, or a Vercel URL)
 *   E2E_WEB_MODE    "fixtures": the app was built with C's built-in demo data (infra/up.ps1 -Fixtures)
 *                   "live":     the app calls the ledger; journeys wait (PENDING) until its routes exist
 *   E2E_LEDGER_URL  default http://localhost:8000 (live mode reads its /openapi.json)
 */
export default defineConfig({
  testDir: "./specs",
  timeout: 90_000,
  expect: { timeout: 15_000 },
  fullyParallel: false,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"], ["json", { outputFile: "results/web.json" }]],
  outputDir: "results/artifacts",
  use: {
    baseURL: process.env.E2E_WEB_URL ?? "http://localhost:3000",
    ...devices["Pixel 5"],
    viewport: { width: 360, height: 740 },
    browserName: "chromium",
    trace: "retain-on-failure",
  },
});
