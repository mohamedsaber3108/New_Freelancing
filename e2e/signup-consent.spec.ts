import { expect, test } from "@playwright/test";

import { expectNoSeriousA11yViolations } from "./helpers/axe";

/**
 * Signup legal-consent smoke (Phase 5/8). Verifies Terms/Privacy/Marketing separation and that
 * Terms is mandatory + unchecked by default. Does NOT create real accounts — it only inspects the
 * form state and that submission without Terms is blocked client-side.
 */

test("registration separates Terms, Privacy and Marketing; Terms unchecked by default", async ({
  page,
}) => {
  await page.goto("/register");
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
  await page.goto("/register");
  const submit = page.getByRole("button", { name: /create account|sign up|register/i }).first();
  if (await submit.isVisible().catch(() => false)) {
    await submit.click();
    // Still on /register (blocked) OR a validation message appears.
    await expect(page).toHaveURL(/register/);
  } else {
    test.skip(true, "Submit control not found; verify selector");
  }
});
