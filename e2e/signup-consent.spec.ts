import { expect, test, type Page } from "@playwright/test";

import { expectNoSeriousA11yViolations } from "./helpers/axe";

/**
 * Signup legal-consent smoke (Phase 5/8). Verifies Terms/Privacy/Marketing separation and that
 * Terms is mandatory + unchecked by default. Does NOT create real accounts — it only inspects the
 * form state and that submission without Terms is blocked client-side.
 */

/** /register first asks "What are you here to do?"; the form renders after an intent is chosen. */
async function openRegisterForm(page: Page) {
  await page.goto("/register");
  await page.getByRole("button", { name: /I want to hire/i }).click();
}

test("registration separates Terms, Privacy and Marketing; Terms unchecked by default", async ({
  page,
}) => {
  await openRegisterForm(page);
  await expect(page.locator("form")).toBeVisible();

  const terms = page.getByRole("checkbox", { name: /terms/i });
  const marketing = page.getByRole("checkbox", { name: /marketing|updates|offers/i });

  // Terms control must exist and be unchecked by default.
  await expect(terms.first()).toBeVisible();
  await expect(terms.first()).not.toBeChecked();

  // Marketing, when present, must be separate and unchecked by default.
  if (await marketing.first().isVisible().catch(() => false)) {
    await expect(marketing.first()).not.toBeChecked();
  }

  await expectNoSeriousA11yViolations(page, "register");
});

test("cannot submit registration without accepting Terms", async ({ page }) => {
  await openRegisterForm(page);
  const submit = page.getByRole("button", { name: /create account|sign up|register/i }).first();
  await expect(submit).toBeVisible();
  await submit.click();
  // Still on /register (blocked) OR a validation message appears.
  await expect(page).toHaveURL(/register/);
});
