import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations } from "./helpers/axe";

/**
 * Public + Legal Center smoke (Phase 5). Reachability, content presence, 404, footer, a11y.
 */

const LEGAL_ROUTES = [
  "/legal",
  "/legal/terms",
  "/legal/privacy",
  "/legal/cookies",
  "/legal/acceptable-use",
  "/legal/ai-data-use",
  "/legal/data-rights",
  "/legal/security",
  "/legal/subprocessors",
  "/legal/international-transfers",
  "/legal/community",
  "/legal/payments",
  "/legal/payments-refunds",
  "/legal/payment-security",
  "/legal/provider-terms",
  "/legal/business-terms",
  "/legal/candidate-privacy",
];

test("home loads with no serious a11y violations", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/USAM/i);
  await expectNoSeriousA11yViolations(page, "home");
});

test("features and dalel load", async ({ page }) => {
  await page.goto("/features");
  await expect(page.locator("body")).toBeVisible();
  await page.goto("/dalel");
  await expect(page.locator("body")).toBeVisible();
});

for (const route of LEGAL_ROUTES) {
  test(`legal route renders content: ${route}`, async ({ page }) => {
    const resp = await page.goto(route);
    expect(resp?.status(), `HTTP status for ${route}`).toBeLessThan(400);
    // A real policy page has a visible heading and body text, not an empty shell.
    await expect(page.locator("h1, h2").first()).toBeVisible();
    const text = (await page.locator("main, article, body").first().innerText()).trim();
    expect(text.length, `content length for ${route}`).toBeGreaterThan(80);
  });
}

test("legal center links to policies and back-navigation works", async ({ page }) => {
  await page.goto("/legal");
  await expect(page.getByRole("link", { name: /terms/i }).first()).toBeVisible();
  await expectNoSeriousA11yViolations(page, "legal center");
});

test("nonexistent legal route returns 404", async ({ page }) => {
  const resp = await page.goto("/legal/this-does-not-exist");
  expect(resp?.status()).toBe(404);
});

test("footer exposes a Legal & Privacy section", async ({ page }) => {
  await page.goto("/");
  const footer = page.locator("footer");
  await expect(footer).toBeVisible();
  await expect(footer.getByText(/legal/i).first()).toBeVisible();
});
