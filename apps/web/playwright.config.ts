import { defineConfig, devices } from "@playwright/test";

/**
 * Frontend smoke and accessibility tests for apps/web (owner C). They run against a production
 * build on built-in fixtures (NEXT_PUBLIC_API_BASE empty), so they need no backend.
 * Person D owns tests/e2e (cross-service flows and CI); these can be called from there.
 *
 *   npm run build && npm run e2e
 */
export default defineConfig({
  testDir: "./e2e",
  timeout: 60_000,
  expect: { timeout: 10_000 },
  fullyParallel: true,
  retries: process.env.CI ? 1 : 0,
  reporter: [["list"]],
  use: {
    baseURL: "http://localhost:3100",
    ...devices["Pixel 5"],
    viewport: { width: 360, height: 740 },
    browserName: "chromium",
    trace: "retain-on-failure",
    // The guided tour opens on a first visit and covers the screen; these tests are about the screens
    // behind it, so every test browser starts with the tours marked as seen. (The tour has its own tests.)
    storageState: "e2e/tours-seen.json",
  },
  webServer: {
    command: "npx next start -p 3100",
    url: "http://localhost:3100/login",
    reuseExistingServer: true,
    env: { NEXT_PUBLIC_API_BASE: "", NEXT_TELEMETRY_DISABLED: "1" },
  },
});
