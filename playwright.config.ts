import { defineConfig, devices } from "@playwright/test";

/**
 * Playwright E2E configuration (Phase 5).
 *
 * Targets the LIVE production site by default so these are production smoke tests. Override with
 * E2E_BASE_URL for local/staging. Browser execution requires a Chromium runtime (installed via
 * `npx playwright install chromium`); it is NOT run inside the Kiro agent environment — run it in
 * CI or locally. Failures capture screenshots + traces; no results are fabricated.
 */
const LOCAL = process.env.E2E_LOCAL === "1";
const BASE_URL =
  process.env.E2E_BASE_URL ??
  (LOCAL ? "http://localhost:5199" : "https://freelancing-platform.usamif.com");

export default defineConfig({
  testDir: "./e2e",
  timeout: 30_000,
  expect: { timeout: 10_000 },
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 2 : undefined,
  webServer: LOCAL
    ? {
        command: "npx vite dev --port 5199 --strictPort",
        url: "http://localhost:5199",
        reuseExistingServer: true,
        timeout: 120_000,
      }
    : undefined,
  reporter: [["list"], ["html", { open: "never", outputFolder: "e2e-report" }]],
  use: {
    baseURL: BASE_URL,
    // Optional: use an already installed Chromium when the bundled revision is missing.
    launchOptions: process.env.E2E_CHROMIUM_PATH
      ? { executablePath: process.env.E2E_CHROMIUM_PATH }
      : undefined,
    trace: "retain-on-failure",
    screenshot: "only-on-failure",
    video: process.env.E2E_CHROMIUM_PATH ? "off" : "retain-on-failure",
  },
  projects: [
    { name: "desktop-chromium", use: { ...devices["Desktop Chrome"] } },
    { name: "mobile-chromium", use: { ...devices["Pixel 7"] } },
  ],
});
